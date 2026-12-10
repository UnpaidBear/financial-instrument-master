// Identity resolution reference engine (Phase 06). Proposed behaviour implementing the Phase 04 patterns
// (identity/identification-patterns.json) and rules RUL-001..009 over a registry built from the synthetic
// universe. Browser-compatible ES module. Never reads the system clock or expected scenario results.

import { visibleAt, matchAssignments, timeForm } from './temporal-engine.mjs';

export const LEVELS = ['INSTRUMENT', 'LISTING', 'TRADING_LINE'];
const MARKET_LEVELS = ['LISTING', 'TRADING_LINE'];

/* ------------------------------------------------------------------ validation (RUL-001) */

const ALNUM_VALUE = (c) => (c >= '0' && c <= '9' ? c.charCodeAt(0) - 48 : c.charCodeAt(0) - 55); // A=10..Z=35

/** Provisional, unverified check-digit algorithms named in identifier-schemes.json (REQUIRES_VERIFICATION). */
export const CHECK_DIGITS = {
  CHECK_DIGIT_LUHN_EXPANDED(v) {
    const digits = [...v].map((c) => String(ALNUM_VALUE(c))).join('');
    let sum = 0;
    for (let i = 0; i < digits.length; i += 1) {
      let d = digits.charCodeAt(digits.length - 1 - i) - 48;
      if (i % 2 === 1) { d *= 2; if (d > 9) d -= 9; }
      sum += d;
    }
    return sum % 10 === 0;
  },
  CHECK_DIGIT_WEIGHTED_1_3_1_7_3_9(v) {
    const w = [1, 3, 1, 7, 3, 9];
    let sum = 0;
    for (let i = 0; i < 6; i += 1) sum += ALNUM_VALUE(v[i]) * w[i];
    return (10 - (sum % 10)) % 10 === ALNUM_VALUE(v[6]);
  },
  CHECK_DIGIT_CUSIP_DOUBLE_ALTERNATE(v) {
    let sum = 0;
    for (let i = 0; i < 8; i += 1) {
      let x = ALNUM_VALUE(v[i]);
      if (i % 2 === 1) x *= 2;
      sum += Math.floor(x / 10) + (x % 10);
    }
    return (10 - (sum % 10)) % 10 === ALNUM_VALUE(v[8]);
  },
};

/** Normalises per scheme: trim always; uppercase only where the scheme defines a fixed alphanumeric format. */
export function normaliseIdentifier(scheme, value) {
  const t = typeof value === 'string' ? value.trim() : '';
  const rules = (scheme.format && scheme.format.provisionalValidation) || '';
  return /ALNUM|LENGTH_/.test(rules) ? t.toUpperCase() : t;
}

/** Returns { valid, reasonCodes }. Reason codes never contain the identifier value. */
export function validateIdentifier(scheme, normalised) {
  const rules = ((scheme.format && scheme.format.provisionalValidation) || 'NON_EMPTY').split(';').map((s) => s.trim());
  const fail = (code) => ({ valid: false, reasonCodes: [code] });
  if (!normalised) return fail('EMPTY_IDENTIFIER');
  for (const r of rules) {
    let m;
    if ((m = /^LENGTH_(\d+)$/.exec(r)) && normalised.length !== Number(m[1])) return fail('FORMAT_INVALID');
    if (r === 'ALNUM' && !/^[A-Z0-9]+$/.test(normalised)) return fail('FORMAT_INVALID');
    if (r === 'DIGITS_ONLY' && !/^\d+$/.test(normalised)) return fail('FORMAT_INVALID');
    if (r === 'PREFIX_ALPHA_2' && !/^[A-Z]{2}/.test(normalised)) return fail('FORMAT_INVALID');
    if (r === 'FIRST_ALPHA' && !/^[A-Z]/.test(normalised)) return fail('FORMAT_INVALID');
    if (r === 'BODY_ALNUM_9' && !/^[A-Z0-9]{9}$/.test(normalised.slice(2, 11))) return fail('FORMAT_INVALID');
  }
  for (const r of rules) {
    if (CHECK_DIGITS[r] && !CHECK_DIGITS[r](normalised)) return fail('CHECK_DIGIT_FAILED');
  }
  return { valid: true, reasonCodes: [] };
}

export const isRestricted = (scheme) => ['RESTRICTED', 'REDISTRIBUTION_PROHIBITED'].includes(scheme.licensing && scheme.licensing.usageRestrictionCode);

/** Entitlement: caller supplies { schemes: ['SCH-..'] } or { schemes: '*' }. Absent means no restricted scheme is entitled (RUL-009). */
export function isEntitled(scheme, entitlements) {
  if (!isRestricted(scheme)) return true;
  const s = entitlements && entitlements.schemes;
  return s === '*' || (Array.isArray(s) && s.includes(scheme.id));
}

/* ------------------------------------------------------------------ registry */

const nextDay = (d) => {
  const t = new Date(`${d}T00:00:00Z`);
  t.setUTCDate(t.getUTCDate() + 1);
  return t.toISOString().slice(0, 10);
};

/**
 * Builds an in-memory registry from the Phase 04 synthetic universe.
 * opts.inclusiveEndConversion: 'AS_IS' (default) keeps the fixture's validTo as a half-open end; 'CONVERT_TO_EXCLUSIVE'
 * applies an explicit, recorded +1 day conversion (TMP-001). The discrepancy is always reported in registry.diagnostics (AI-01).
 */
export function buildRegistry({ universe, schemes, patterns }, opts = {}) {
  const reg = {
    schemes: new Map(schemes.map((s) => [s.id, s])), patterns,
    instruments: new Map(universe.instruments.map((x) => [x.id, x])),
    listings: new Map(universe.listings.map((x) => [x.id, x])),
    tradingLines: new Map(universe.tradingLines.map((x) => [x.id, x])),
    derivativeProducts: new Map(universe.derivativeProducts.map((x) => [x.id, x])),
    venues: universe.venues,
    assignments: [], contractTerms: { ...(opts.contractTerms || {}) },
    referenceDate: opts.referenceDate || null, diagnostics: [],
  };
  let seq = 0;
  const add = (a) => {
    const scheme = reg.schemes.get(a.schemeId);
    seq += 1;
    reg.assignments.push({ type: 'ASSIGNMENT', id: `ASG-${String(seq).padStart(4, '0')}`, status: 'ACTIVE', namespace: scheme.namespace.code, validFrom: undefined, validTo: undefined, ...a });
  };
  const typeOf = (id) => (reg.instruments.has(id) ? 'INSTRUMENT' : reg.listings.has(id) ? 'LISTING' : reg.tradingLines.has(id) ? 'TRADING_LINE' : reg.derivativeProducts.has(id) ? 'DERIVATIVE_PRODUCT' : null);

  for (const i of universe.instruments) {
    if (i.isin) add({ schemeId: 'SCH-001', value: i.isin, target: i.id, targetType: 'INSTRUMENT' });
    if (i.cusip) add({ schemeId: 'SCH-003', value: i.cusip, target: i.id, targetType: 'INSTRUMENT' });
  }
  for (const l of universe.listings) {
    if (l.sedol) add({ schemeId: 'SCH-002', value: l.sedol, target: l.id, targetType: 'LISTING' });
    const ns = `NS-TICKER-${l.operatingMic}`;
    if (l.ticker) add({ schemeId: 'SCH-009', namespace: ns, value: l.ticker, target: l.id, targetType: 'LISTING' });
    const hist = l.tickerHistory || [];
    hist.forEach((h, k) => {
      let validTo = h.validTo;
      const succ = hist[k + 1];
      if (h.validTo && succ && succ.validFrom && nextDay(h.validTo) === succ.validFrom) {
        reg.diagnostics.push({ id: 'AI-01', code: 'INCLUSIVE_STYLE_VALIDTO', listing: l.id, validTo: h.validTo, nextValidFrom: succ.validFrom, conversion: opts.inclusiveEndConversion || 'AS_IS' });
        if (opts.inclusiveEndConversion === 'CONVERT_TO_EXCLUSIVE') validTo = nextDay(h.validTo);
      }
      add({ schemeId: 'SCH-009', namespace: ns, value: h.ticker, target: l.id, targetType: 'LISTING', validFrom: h.validFrom, validTo });
    });
  }
  for (const t of universe.tradingLines) if (t.figi) add({ schemeId: 'SCH-005', value: t.figi, target: t.id, targetType: 'TRADING_LINE' });
  for (const d of universe.derivativeProducts) if (d.upi) add({ schemeId: 'SCH-012', value: d.upi, target: d.id, targetType: 'DERIVATIVE_PRODUCT' });
  for (const p of universe.placeholderIdentifiers || []) {
    const provisional = /provisional/i.test(p.note || '');
    add({ schemeId: p.schemeId, value: p.value, target: p.targets, targetType: typeOf(p.targets), status: provisional ? 'PROVISIONAL' : 'ACTIVE', reasonCode: provisional ? 'TARGET_LEVEL_NOT_SUPPORTED' : undefined });
  }
  for (const m of opts.sourceMappings || []) {
    add({ schemeId: 'SCH-018', namespace: `NS-SRC-${m.sourceSystem}`, value: m.sourceId, target: m.target, targetType: typeOf(m.target), status: m.status || 'ACTIVE' });
  }
  return reg;
}

/** Adapter: structured source mapping fixture fields in a Phase 04 scenario inputData block. */
export function sourceMappingsFromInputData(inputData) {
  if (!inputData || !inputData.sourceSystem || !inputData.sourceId) return [];
  const target = inputData.mappedTo || inputData.instrument;
  return target ? [{ sourceSystem: inputData.sourceSystem, sourceId: inputData.sourceId, target, status: inputData.assignmentStatus }] : [];
}

/** Adapter: economic terms of a single known contract declared in a scenario inputData block (limitation AI-05). */
export function contractTermsFromInputData(inputData) {
  return inputData && inputData.terms && inputData.matchesOnTerms ? { [inputData.matchesOnTerms]: inputData.terms } : {};
}

/* ------------------------------------------------------------------ market context helpers */

const venueOfMic = (reg, code) => reg.venues.find((v) => v.operatingMic === code || (v.segments || []).includes(code)) || null;
const operatingOf = (reg, code) => { const v = venueOfMic(reg, code); return v ? v.operatingMic : null; };

function lifecycleStateAt(reg, id, t) {
  const tl = reg.tradingLines.get(id);
  if (tl && tl.lifecycleStatus === 'TERMINATED') return !tl.terminatedOn || t >= tl.terminatedOn ? 'TERMINATED' : 'ACTIVE'; // AI-02: boundary day treated as terminated
  return 'UNKNOWN';
}

function relatives(reg, id, type) {
  if (type === 'INSTRUMENT') { const i = reg.instruments.get(id); return { instrumentId: id, listingIds: [...(i.listings || [])], tradingLineIds: [...(i.tradingLines || [])] }; }
  if (type === 'LISTING') { const l = reg.listings.get(id); return { instrumentId: l.instrument, listingId: id, tradingLineIds: [...reg.tradingLines.values()].filter((t) => t.listing === id).map((t) => t.id) }; }
  if (type === 'TRADING_LINE') { const t = reg.tradingLines.get(id); return { instrumentId: t.instrument, listingId: t.listing || null, tradingLineId: id }; }
  return {};
}

/** Traversal from a matched entity to the requested level (RUL-005). Upward is functional; downward yields sets. */
function traverse(reg, entityId, from, to) {
  if (from === to) return { ids: [entityId], downward: false };
  if (from === 'DERIVATIVE_PRODUCT' && to === 'INSTRUMENT') return { ids: [...(reg.derivativeProducts.get(entityId).contracts || [])], downward: true, contractLevel: true };
  const fi = LEVELS.indexOf(from);
  const ti = LEVELS.indexOf(to);
  if (fi < 0 || ti < 0) return { ids: [], downward: false, unreachable: true };
  if (fi > ti) { // upward
    const r = relatives(reg, entityId, from);
    const id = to === 'INSTRUMENT' ? r.instrumentId : r.listingId;
    return id ? { ids: [id], downward: false } : { ids: [], downward: false, unreachable: true };
  }
  const r = relatives(reg, entityId, from);
  return { ids: to === 'LISTING' ? r.listingIds : (from === 'LISTING' ? r.tradingLineIds : r.tradingLineIds), downward: true };
}

function passesContext(reg, id, type, ctxReq) {
  if (!MARKET_LEVELS.includes(type)) return true;
  const mic = ctxReq.mic;
  const tl = type === 'TRADING_LINE' ? reg.tradingLines.get(id) : null;
  const lst = type === 'LISTING' ? reg.listings.get(id) : null;
  const lines = lst ? [...reg.tradingLines.values()].filter((t) => t.listing === id) : [];
  if (mic && mic.code) {
    const kind = mic.kind || (reg.venues.some((v) => v.operatingMic === mic.code) ? 'OPERATING' : 'SEGMENT');
    const ok = (code) => (kind === 'OPERATING' ? operatingOf(reg, code) === mic.code : code === mic.code);
    if (tl && !ok(tl.mic)) return false;
    if (lst && !(kind === 'OPERATING' ? lst.operatingMic === mic.code : lines.some((t) => ok(t.mic)))) return false;
  }
  if (ctxReq.marketCountry) {
    const country = (code) => { const v = venueOfMic(reg, code); return v ? v.marketCountry : null; };
    if (tl && country(tl.mic) !== ctxReq.marketCountry) return false;
    if (lst && country(lst.operatingMic) !== ctxReq.marketCountry) return false;
  }
  if (ctxReq.tradingCurrency) {
    if (tl && tl.currency !== ctxReq.tradingCurrency) return false;
    if (lst && !lines.some((t) => t.currency === ctxReq.tradingCurrency)) return false;
  }
  return true;
}

/* ------------------------------------------------------------------ pattern selection */

/**
 * Selects the most specific identifier pattern whose mandatory components are supplied and whose target is
 * supported (intended or alternative). Returns { pattern, missing } where pattern is null if none is satisfied.
 */
export function selectPattern(patterns, schemeId, supplied, target) {
  const forScheme = patterns.filter((p) => p.patternClass !== 'ECONOMIC_TERMS' && p.schemeIds[0] === schemeId);
  const have = (role) => {
    switch (role) {
      case 'identifier': case 'ticker': case 'sourceIdentifier': return true;
      case 'sourceSystem': return !!supplied.sourceSystem;
      case 'marketCountry': return !!supplied.marketCountry;
      case 'operatingMic': return supplied.micKind === 'OPERATING';
      case 'segmentMic': return supplied.micKind === 'SEGMENT';
      case 'mic': return !!supplied.mic;
      case 'tradingCurrency': return !!supplied.tradingCurrency;
      default: return false;
    }
  };
  const supports = (p) => p.intendedTarget === target || (p.alternativeTargets || []).includes(target);
  const ok = forScheme.filter((p) => supports(p) && p.components.filter((c) => c.mandatory).every((c) => have(c.role)));
  ok.sort((a, b) => b.components.length - a.components.length || a.id.localeCompare(b.id));
  if (ok.length) return { pattern: ok[0], missing: [] };
  const attempted = forScheme.filter(supports).sort((a, b) => a.components.length - b.components.length || a.id.localeCompare(b.id))[0] || null;
  return { pattern: null, attempted, missing: attempted ? attempted.components.filter((c) => c.mandatory && !have(c.role)).map((c) => c.role) : [] };
}

/* ------------------------------------------------------------------ resolution */

function result(outcome, base, extra = {}) {
  return { outcome, targetType: base.targetType || null, candidates: [], reasonCodes: [], patternIds: base.patternIds || [], matchedIdentifiers: base.matchedIdentifiers || [], diagnostics: [], temporalContext: base.temporalContext || null, explanation: '', ...extra };
}

const EXPLAIN = {
  EXACT_MATCH: 'One candidate remains after matching and contextual filtering.',
  AMBIGUOUS: 'More than one valid candidate remains; none was selected (RUL-006).',
  NOT_FOUND: 'No candidate was found for the supplied identifiers and context.',
  INVALID_IDENTIFIER: 'A supplied identifier failed validation for its scheme.',
  CONFLICTING_IDENTIFIERS: 'The supplied identifiers resolve to disjoint candidate sets (RUL-007).',
  INSUFFICIENT_CONTEXT: 'Required context for the applicable pattern was not supplied.',
  PROVISIONAL_MATCH: 'A single candidate was found, but only through a suspect, provisional or economic-term basis (RUL-008).',
};

/**
 * Resolves a Phase 04 style request against a registry.
 * request: { targetType, identifiers[{schemeId,value,namespaceCode?,sourceSystem?}], context{mic{code,kind},marketCountry,tradingCurrency},
 *            temporal{businessEffective,businessTimeGranularity,systemKnowledgeTimestamp}, lifecyclePolicy, economicTerms, entitlements }
 */
export function resolve(reg, request) {
  const target = request.targetType;
  const ctxReq = request.context || {};
  const temporal = request.temporal || {};
  const bt = temporal.businessEffective || reg.referenceDate;
  const base = { targetType: target || null };
  if (!target) return finish(result('INSUFFICIENT_CONTEXT', base, { reasonCodes: ['MISSING_CONTEXT', 'MISSING_TARGET_TYPE'] }));
  if (!bt) return finish(result('INSUFFICIENT_CONTEXT', base, { reasonCodes: ['MISSING_CONTEXT', 'MISSING_TEMPORAL_CONTEXT'] }));
  const granularity = temporal.businessTimeGranularity || timeForm(bt);
  if (timeForm(bt) !== granularity || granularity !== 'DATE') {
    return finish(result('INSUFFICIENT_CONTEXT', base, { reasonCodes: ['BUSINESS_TIME_GRANULARITY_MISMATCH'], diagnostics: [{ code: 'REGISTRY_GRANULARITY_IS_DATE' }] }));
  }
  const ks = temporal.systemKnowledgeTimestamp;
  const tctx = { businessTime: bt, allHistory: false, granularity, knownAt: ks || null, latestKnowledge: !ks };
  base.temporalContext = { businessTime: bt, businessTimeGranularity: granularity, knownAt: ks || 'LATEST', referenceDateApplied: !temporal.businessEffective };
  const policy = request.lifecyclePolicy || 'ACTIVE_ONLY';

  if (request.economicTerms) return finish(resolveTerms(reg, request, base));
  const idents = request.identifiers || [];
  if (!idents.length) return finish(result('INSUFFICIENT_CONTEXT', base, { reasonCodes: ['MISSING_CONTEXT', 'NO_IDENTIFIER_SUPPLIED'] }));

  const contextual = !!(ctxReq.mic || ctxReq.marketCountry || ctxReq.tradingCurrency);
  const per = [];
  const matchedIdentifiers = [];
  const patternIds = [];
  for (const ident of idents) {
    const scheme = reg.schemes.get(ident.schemeId);
    if (!scheme) { per.push({ status: 'INVALID', codes: ['UNKNOWN_SCHEME'] }); continue; }
    const norm = normaliseIdentifier(scheme, ident.value);
    const entitled = isEntitled(scheme, request.entitlements);
    matchedIdentifiers.push({ schemeId: scheme.id, namespace: null, value: entitled ? norm : null, entitlementStatus: entitled ? 'RETURNED' : 'VALUE_WITHHELD', matched: false });
    const slot = matchedIdentifiers[matchedIdentifiers.length - 1];
    const v = validateIdentifier(scheme, norm);
    if (!v.valid) {
      const pre = selectPattern(reg.patterns, scheme.id, { mic: ctxReq.mic && ctxReq.mic.code, micKind: ctxReq.mic && ctxReq.mic.kind, marketCountry: ctxReq.marketCountry, tradingCurrency: ctxReq.tradingCurrency, sourceSystem: ident.sourceSystem }, target);
      const pp = pre.pattern || pre.attempted;
      if (pp) patternIds.push(pp.id);
      slot.value = null; slot.entitlementStatus = 'NOT_RETURNED_INVALID'; per.push({ status: 'INVALID', codes: v.reasonCodes, scheme }); continue; }

    const tickerNs = /^NS-TICKER-(.+)$/.exec(ident.namespaceCode || '');
    const mic = ctxReq.mic && ctxReq.mic.code;
    const supplied = {
      sourceSystem: ident.sourceSystem, marketCountry: ctxReq.marketCountry, tradingCurrency: ctxReq.tradingCurrency,
      mic: mic || (scheme.id === 'SCH-009' && tickerNs ? tickerNs[1] : null), micKind: ctxReq.mic && ctxReq.mic.kind,
    };
    const sel = selectPattern(reg.patterns, scheme.id, supplied, target);
    if (!sel.pattern) {
      const codes = sel.attempted ? ['MISSING_CONTEXT', 'NO_MATCHING_PATTERN'] : ['NO_MATCHING_PATTERN', 'TARGET_TYPE_NOT_SUPPORTED_BY_PATTERN'];
      if (sel.attempted) patternIds.push(sel.attempted.id);
      per.push({ status: 'INSUFFICIENT', codes, scheme, missing: sel.missing });
      continue;
    }
    patternIds.push(sel.pattern.id);

    let ns = ident.namespaceCode || scheme.namespace.code;
    if (scheme.id === 'SCH-009' && !ident.namespaceCode) ns = `NS-TICKER-${mic}`;
    if (scheme.id === 'SCH-018') ns = ident.namespaceCode || `NS-SRC-${ident.sourceSystem}`;
    slot.namespace = ns;
    const m = matchAssignments(reg.assignments, { schemeId: scheme.id, value: norm, namespace: ns }, tctx);
    if (m.visible.length === 0) { per.push({ status: 'OK', candidates: new Map(), reason: 'UNKNOWN_IDENTIFIER', scheme }); continue; }
    slot.matched = true;

    const cand = new Map();
    let unreachable = false;
    let droppedByContext = false;
    let droppedByLifecycle = false;
    for (const a of m.visible) {
      const tr = traverse(reg, a.target, a.targetType, target);
      if (tr.unreachable) unreachable = true;
      for (const id of tr.ids) {
        if (!passesContext(reg, id, target, ctxReq)) { droppedByContext = true; continue; }
        if (policy === 'ACTIVE_ONLY' && MARKET_LEVELS.includes(target) && lifecycleStateAt(reg, id, bt) === 'TERMINATED') { droppedByLifecycle = true; continue; }
        const e = cand.get(id) || { id, viaAssignments: [], downward: false, contractLevel: false, basis: new Set() };
        e.viaAssignments.push(a.id);
        e.downward = e.downward || tr.downward;
        e.contractLevel = e.contractLevel || !!tr.contractLevel;
        e.basis.add(a.status === 'SUSPECT' ? 'SUSPECT_ASSIGNMENT' : a.status === 'PROVISIONAL' ? (a.reasonCode || 'PROVISIONAL_ASSIGNMENT') : 'FIRM');
        cand.set(id, e);
      }
    }
    per.push({ status: 'OK', candidates: cand, reason: cand.size ? null : droppedByLifecycle ? 'NO_ACTIVE_CANDIDATE' : droppedByContext ? 'NO_CANDIDATE_AFTER_FILTER' : unreachable ? 'TARGET_NOT_REACHABLE' : 'NO_CANDIDATE', scheme });
  }

  base.matchedIdentifiers = matchedIdentifiers;
  base.patternIds = [...new Set(patternIds)];
  const invalid = per.filter((p) => p.status === 'INVALID');
  if (invalid.length) return finish(result('INVALID_IDENTIFIER', base, { reasonCodes: [...new Set(invalid.flatMap((p) => p.codes))] }));
  const insuff = per.filter((p) => p.status === 'INSUFFICIENT');
  if (insuff.length) return finish(result('INSUFFICIENT_CONTEXT', base, { reasonCodes: [...new Set(insuff.flatMap((p) => p.codes))], diagnostics: insuff.map((p) => ({ code: 'MISSING_COMPONENTS', schemeId: p.scheme.id, roles: p.missing || [] })) }));

  const withSets = per.filter((p) => p.candidates.size > 0);
  const reasons = [];
  if (withSets.length < per.length) reasons.push(...per.filter((p) => p.candidates.size === 0 && p.reason).map((p) => (per.length > 1 ? 'PARTIAL_UNMATCHED_IDENTIFIER' : p.reason)));
  if (withSets.length === 0) return finish(result('NOT_FOUND', base, { reasonCodes: [...new Set(reasons)] }));

  let ids = [...withSets[0].candidates.keys()];
  let conflicting = false;
  if (withSets.length > 1) {
    ids = ids.filter((id) => withSets.every((p) => p.candidates.has(id)));
    if (ids.length === 0) { conflicting = true; ids = [...new Set(withSets.flatMap((p) => [...p.candidates.keys()]))].sort(); reasons.push('IDENTIFIERS_DISJOINT'); }
  }
  const merged = (id) => {
    const parts = withSets.map((p) => p.candidates.get(id)).filter(Boolean);
    return { downward: parts.some((x) => x.downward), contractLevel: parts.some((x) => x.contractLevel), firm: parts.some((x) => x.basis.has('FIRM')), basis: [...new Set(parts.flatMap((x) => [...x.basis]))].filter((b) => b !== 'FIRM'), via: parts.flatMap((x) => x.viaAssignments) };
  };
  const candidates = ids.sort().map((id) => {
    const info = merged(id);
    return { targetType: target, enterpriseId: id, related: relatives(reg, id, target), evidence: { viaAssignmentIds: info.via, traversal: info.downward ? 'DOWNWARD_FROM_MATCHED_LEVEL' : 'DIRECT_OR_UPWARD', basis: info.firm ? 'FIRM' : info.basis }, _info: info };
  });
  const strip = (cs) => cs.map(({ _info, ...rest }) => rest);
  if (conflicting) return finish(result('CONFLICTING_IDENTIFIERS', base, { candidates: strip(candidates), reasonCodes: [...new Set(reasons)] }));
  if (candidates.length > 1) {
    reasons.push('MULTIPLE_CANDIDATES');
    // Market context can disambiguate market representations; contract-level ambiguity needs economic terms, not market context.
    if (!contextual && MARKET_LEVELS.includes(target)) reasons.push('MISSING_CONTEXT');
    return finish(result('AMBIGUOUS', base, { candidates: strip(candidates), reasonCodes: [...new Set(reasons)] }));
  }
  const only = candidates[0];
  if (!only._info.firm) {
    return finish(result('PROVISIONAL_MATCH', base, { candidates: strip(candidates), reasonCodes: [...new Set([...reasons, ...only._info.basis])] }));
  }
  return finish(result('EXACT_MATCH', base, { candidates: strip(candidates), reasonCodes: [...new Set(reasons)] }));
}

/** IDP-021: candidates from economic terms; never better than PROVISIONAL_MATCH (RUL-008). */
function resolveTerms(reg, request, base) {
  const t = request.economicTerms;
  base.patternIds = ['IDP-021'];
  const missing = [];
  if (!t.derivativeProductId) missing.push('derivativeProduct');
  if (!t.underlyingInstrumentId) missing.push('underlying');
  if (missing.length) return result('INSUFFICIENT_CONTEXT', base, { reasonCodes: ['MISSING_CONTEXT', 'NO_MATCHING_PATTERN'], diagnostics: [{ code: 'MISSING_COMPONENTS', roles: missing }] });
  const product = reg.derivativeProducts.get(t.derivativeProductId);
  if (!product) return result('NOT_FOUND', base, { reasonCodes: ['UNKNOWN_DERIVATIVE_PRODUCT'] });
  const keys = ['derivativeProductId', 'underlyingInstrumentId', 'expiryDate', 'strike', 'optionRight', 'notionalOrSettlementCurrency'].filter((k) => t[k] !== undefined);
  const known = (product.contracts || []).filter((c) => reg.contractTerms[c]);
  const hits = known.filter((c) => keys.every((k) => reg.contractTerms[c][k] === t[k]));
  const unknownCount = (product.contracts || []).length - known.length;
  const candidates = hits.sort().map((id) => ({ targetType: 'INSTRUMENT', enterpriseId: id, related: relatives(reg, id, 'INSTRUMENT'), evidence: { matchedTerms: keys, basis: 'ECONOMIC_TERMS' } }));
  const diagnostics = unknownCount ? [{ code: 'CONTRACTS_WITHOUT_RECORDED_TERMS', count: unknownCount }] : [];
  if (!candidates.length) return result('NOT_FOUND', base, { reasonCodes: ['NO_CONTRACT_WITH_MATCHING_TERMS'], diagnostics });
  if (candidates.length > 1) return result('AMBIGUOUS', base, { candidates, reasonCodes: ['MULTIPLE_CANDIDATES', 'ECONOMIC_TERMS_ONLY'], diagnostics });
  return result('PROVISIONAL_MATCH', base, { candidates, reasonCodes: ['ECONOMIC_TERMS_ONLY'], diagnostics });
}

function finish(r) {
  r.explanation = EXPLAIN[r.outcome] + (r.reasonCodes.length ? ` Reason codes: ${r.reasonCodes.join(', ')}.` : '');
  return r;
}

/** Entitled identifiers held for an enterprise identity (cross-reference). Restricted values are withheld unless entitled. */
export function identifiersFor(reg, enterpriseId, { businessTime, entitlements } = {}) {
  const bt = businessTime || reg.referenceDate;
  const ctx = { businessTime: bt, allHistory: false, granularity: 'DATE', knownAt: null, latestKnowledge: true };
  return reg.assignments.filter((a) => a.target === enterpriseId && visibleAt(a, ctx)).map((a) => {
    const scheme = reg.schemes.get(a.schemeId);
    const ok = isEntitled(scheme, entitlements);
    return { assignmentId: a.id, schemeId: a.schemeId, namespace: a.namespace, value: ok ? a.value : null, entitlementStatus: ok ? 'RETURNED' : 'VALUE_WITHHELD', status: a.status, validFrom: a.validFrom || null, validTo: a.validTo || null };
  });
}
