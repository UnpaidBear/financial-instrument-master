// Temporal reference engine (Phase 06). Proposed behaviour only; it implements the Phase 05 rules
// in temporal/temporal-rules.json against caller-supplied times. It never reads the system clock.
// Browser-compatible ES module: no Node-specific imports.

export const OUTCOMES = Object.freeze({
  resolution: ['EXACT_MATCH', 'AMBIGUOUS', 'NOT_FOUND', 'INVALID_IDENTIFIER', 'CONFLICTING_IDENTIFIERS', 'INSUFFICIENT_CONTEXT', 'PROVISIONAL_MATCH'],
  query: ['VALUE', 'NO_VALUE', 'MULTIPLE_VALUES', 'CONFLICTING_VALUES', 'INSUFFICIENT_CONTEXT'],
});

// Outcomes used by this engine that are NOT in the architecture vocabulary (reported, not invented silently).
export const OUT_OF_VOCABULARY = Object.freeze({
  INTEGRITY_ERROR: 'Merge cycle: no architecture outcome exists for an integrity failure (AI-03 in demonstrator/README.md).',
  UNSUPPORTED: 'Query type or fixture feature not implemented by the engine.',
});

const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;
const TS_RE = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/; // whole-second UTC instants only (TMP-004, provisional)

/** Returns 'DATE', 'TIMESTAMP' or null. No conversion between the two is ever performed (TMP-004). */
export function timeForm(v) {
  if (typeof v !== 'string') return null;
  if (DATE_RE.test(v)) return 'DATE';
  if (TS_RE.test(v)) return 'TIMESTAMP';
  return null;
}

const isAbsent = (v) => v === undefined || v === null;

/** TMP-003: validFrom < validTo when both are present and of the same form. */
export function isWellFormedInterval(from, to) {
  if (isAbsent(from) || isAbsent(to)) return true;
  if (timeForm(from) === null || timeForm(from) !== timeForm(to)) return false;
  return from < to;
}

/** TMP-001/TMP-002: half-open [from, to); an absent end is open. t and bounds must share a form. */
export function inHalfOpen(from, to, t) {
  if (!isAbsent(from) && from > t) return false;
  if (!isAbsent(to) && t >= to) return false;
  return true;
}

export const isEffectiveAt = (rec, businessTime) => inHalfOpen(rec.validFrom, rec.validTo, businessTime);
export const isKnownAt = (rec, knownAt) => inHalfOpen(rec.recordedFrom, rec.recordedTo, knownAt);

/**
 * Builds a validated evaluation context (TMP-004, TMP-005, TMP-006, TMP-022).
 * businessTime === null is an explicit ALL_HISTORY request (convention of the Phase 05 fixtures);
 * an absent key is missing context and yields INSUFFICIENT_CONTEXT.
 */
export function makeContext(query) {
  const reasons = [];
  const hasBT = Object.prototype.hasOwnProperty.call(query, 'businessTime') && query.businessTime !== undefined;
  if (!hasBT) reasons.push('MISSING_BUSINESS_TIME');
  if (isAbsent(query.knownAt) || timeForm(query.knownAt) !== 'TIMESTAMP') reasons.push('MISSING_OR_INVALID_KNOWLEDGE_TIME');
  const gran = query.businessTimeGranularity;
  if (gran !== 'DATE' && gran !== 'TIMESTAMP') reasons.push('MISSING_BUSINESS_TIME_GRANULARITY');
  if (hasBT && query.businessTime !== null && gran && timeForm(query.businessTime) !== gran) reasons.push('BUSINESS_TIME_FORM_DISAGREES_WITH_GRANULARITY');
  if (reasons.length) return { error: reasons };
  return { businessTime: query.businessTime, allHistory: query.businessTime === null, granularity: gran, knownAt: query.knownAt };
}

export function temporalContextOf(ctx) {
  return { businessTime: ctx.businessTime, businessTimeGranularity: ctx.granularity, knownAt: ctx.knownAt, allHistory: ctx.allHistory };
}

/** A record is visible at (T, K) when effective at T and known at K (TMP-005, TMP-006). */
export function visibleAt(rec, ctx) {
  const effective = ctx.allHistory ? true : isEffectiveAt(rec, ctx.businessTime);
  // latestKnowledge: the caller did not supply a knowledge time, so only records still current in recorded time are visible.
  const known = ctx.latestKnowledge ? isAbsent(rec.recordedTo) : isKnownAt(rec, ctx.knownAt);
  return effective && known;
}

const recordGranularity = (fixture, rec) => rec.granularity || fixture.defaultGranularity;

/** TMP-004: true when the record's declared granularity differs from the query's. */
export function granularityMismatch(fixture, rec, ctx) {
  return !ctx.allHistory && recordGranularity(fixture, rec) !== ctx.granularity;
}

/** Matches visible identifier assignments (TMP-008). Does not apply patterns or contextual filters. */
export function matchAssignments(records, key, ctx, fixture = { defaultGranularity: ctx.granularity }) {
  const candidates = records.filter((r) => r.type === 'ASSIGNMENT'
    && r.schemeId === key.schemeId && r.value === key.value
    && (!key.namespace || r.namespace === key.namespace)
    && (!key.targetType || r.targetType === key.targetType));
  if (candidates.some((r) => granularityMismatch(fixture, r, ctx))) return { mismatch: true, visible: [] };
  return { mismatch: false, visible: candidates.filter((r) => visibleAt(r, ctx)) };
}

/**
 * Classifies a multi-target result (TMP-013, TMP-015, GAP-T6).
 * Namespace exclusivity is not in the canonical models, so it is supplied by the caller as a policy.
 * Without a policy the classification is EXCLUSIVITY_UNSPECIFIED; the engine never assumes exclusivity.
 */
export function classifyMultiTarget(visible, policies = {}) {
  const targets = [...new Set(visible.map((r) => r.target))];
  if (targets.length < 2) return null;
  const ns = [...new Set(visible.map((r) => r.namespace))];
  const pol = ns.map((n) => policies[n] && policies[n].exclusive);
  if (pol.every((p) => p === true)) return 'EXCLUSIVE_NAMESPACE_CONFLICT';
  if (pol.every((p) => p === false)) return 'LEGITIMATE_NON_EXCLUSIVE_AMBIGUITY';
  return 'EXCLUSIVITY_UNSPECIFIED';
}

/**
 * Detects mastered conflicts at (T, K) (TMP-015). ATTRIBUTE records are single-valued: several distinct
 * visible values conflict. ASSIGNMENT conflicts depend on the namespace policy: in an exclusive namespace a
 * value may name only one target and a target may hold one value per scheme; non-exclusive and unspecified
 * namespaces are never reported as conflicts (GAP-T6). Source ASSERTION records never conflict (TMP-014).
 */
export function detectMasteredConflicts(records, ctx, policies = {}) {
  const out = [];
  const vis = records.filter((r) => visibleAt(r, ctx));
  const attr = new Map();
  for (const r of vis.filter((x) => x.type === 'ATTRIBUTE')) {
    const k = `${r.subject}|${r.attribute}`;
    if (!attr.has(k)) attr.set(k, new Set());
    attr.get(k).add(r.value);
  }
  for (const [k, vals] of attr) if (vals.size > 1) out.push({ ruleId: 'TMP-015', kind: 'ATTRIBUTE_CONFLICT', key: k, values: [...vals].sort() });
  const byValue = new Map();
  const byTarget = new Map();
  for (const r of vis.filter((x) => x.type === 'ASSIGNMENT' && policies[x.namespace] && policies[x.namespace].exclusive === true)) {
    const kv = `${r.namespace}|${r.value}`;
    const kt = `${r.namespace}|${r.schemeId}|${r.target}`;
    if (!byValue.has(kv)) byValue.set(kv, new Set());
    byValue.get(kv).add(r.target);
    if (!byTarget.has(kt)) byTarget.set(kt, new Set());
    byTarget.get(kt).add(r.value);
  }
  for (const [k, s] of byValue) if (s.size > 1) out.push({ ruleId: 'TMP-015', kind: 'VALUE_NAMES_MULTIPLE_TARGETS', key: k, targets: [...s].sort() });
  for (const [k, s] of byTarget) if (s.size > 1) out.push({ ruleId: 'TMP-015', kind: 'TARGET_HOLDS_MULTIPLE_VALUES', key: k, values: [...s].sort() });
  return out;
}

/**
 * Merge following (TMP-017, TMP-018). Builds source -> survivors from visible MERGE records.
 * An unmerge is modelled by closing the MERGE record in recorded time (fixture convention); UNMERGE records are informational.
 * Returns the final identity per input id, or a conflict (several survivors) or a cycle. Never picks the first mapping.
 */
export function followMerges(records, ctx, ids) {
  const edges = new Map();
  for (const m of records.filter((r) => r.type === 'MERGE' && visibleAt(r, ctx))) {
    for (const s of m.sources || []) {
      if (!edges.has(s)) edges.set(s, new Set());
      edges.get(s).add(m.survivor);
    }
  }
  const resolved = [];
  const conflicts = [];
  const cycles = [];
  for (const start of ids) {
    const path = [start];
    let cur = start;
    for (;;) {
      const next = edges.get(cur);
      if (!next) { resolved.push({ from: start, to: cur, path }); break; }
      if (next.size > 1) { conflicts.push({ from: start, at: cur, survivors: [...next].sort() }); break; }
      const n = [...next][0];
      if (path.includes(n)) { cycles.push({ from: start, cycle: [...path.slice(path.indexOf(n)), n] }); break; }
      path.push(n);
      cur = n;
    }
  }
  return { resolved, conflicts, cycles };
}

/** Lifecycle transition validation (TMP-021). `from` may be a string or an array. */
export function isPermittedTransition(model, from, to) {
  return (model.transitions || []).some((t) => (Array.isArray(t.from) ? t.from : [t.from]).includes(from) && t.to === to);
}

/** Validates consecutive states only; the first state may be any state of the model (histories may start mid-life). */
export function validateStateSequence(model, states) {
  const known = (s) => (model.states || []).some((x) => x === s || (x && x.id === s));
  const unknownStates = states.filter((s) => !known(s));
  const invalidTransitions = [];
  for (let i = 1; i < states.length; i += 1) {
    if (!isPermittedTransition(model, states[i - 1], states[i])) invalidTransitions.push({ from: states[i - 1], to: states[i], index: i });
  }
  return { valid: unknownStates.length === 0 && invalidTransitions.length === 0, unknownStates, invalidTransitions };
}

const LIFECYCLE_MODEL_BY_ENTITY = { INSTRUMENT: 'LCM-INS', LISTING: 'LCM-LST', TRADING_LINE: 'LCM-TL' };

/** Checks the lifecycle history of every subject in a fixture against the lifecycle models (recorded-current records only). */
export function checkFixtureLifecycles(fixture, lifecycleModels) {
  const findings = [];
  const types = new Map((fixture.entities || []).map((e) => [e.id, e.type]));
  const subjects = [...new Set(fixture.records.filter((r) => r.type === 'LIFECYCLE').map((r) => r.subject))];
  for (const sub of subjects) {
    const modelId = LIFECYCLE_MODEL_BY_ENTITY[types.get(sub)];
    const model = lifecycleModels.find((m) => m.id === modelId);
    if (!model) { findings.push({ subject: sub, issue: 'NO_LIFECYCLE_MODEL_FOR_ENTITY_TYPE', entityType: types.get(sub) || null }); continue; }
    const hist = fixture.records.filter((r) => r.type === 'LIFECYCLE' && r.subject === sub && isAbsent(r.recordedTo))
      .sort((a, b) => String(a.validFrom).localeCompare(String(b.validFrom)));
    const res = validateStateSequence(model, hist.map((h) => h.state));
    if (!res.valid) findings.push({ subject: sub, modelId, ...res });
  }
  return findings;
}

const outcomeFor = (n) => (n === 0 ? 'NO_VALUE' : n === 1 ? 'VALUE' : 'MULTIPLE_VALUES');

function insufficient(query, reasons) {
  return { queryType: query.queryType, outcome: 'INSUFFICIENT_CONTEXT', identities: [], values: [], recordIds: [], reasonCodes: reasons, diagnostics: [], integrityViolations: [], temporalContext: null };
}

/**
 * Evaluates one fixture query. The result is computed only from the fixture records and the query;
 * expected results are never consulted. options.namespacePolicies supplies namespace exclusivity (GAP-T6).
 */
export function evaluateQuery(fixture, query, options = {}) {
  const ctx = makeContext(query);
  if (ctx.error) return insufficient(query, ctx.error);
  const recs = fixture.records || [];
  const p = query.parameters || {};
  const res = {
    queryType: query.queryType, outcome: null, identities: [], values: [], recordIds: [], reasonCodes: [],
    diagnostics: [], integrityViolations: [], temporalContext: temporalContextOf(ctx),
  };
  const V = (r) => visibleAt(r, ctx);
  const mismatchOf = (list) => list.some((r) => granularityMismatch(fixture, r, ctx));
  const finishList = (vis) => { res.outcome = outcomeFor(vis.length); res.recordIds = vis.map((r) => r.id); };

  switch (query.queryType) {
    case 'RESOLVE_IDENTIFIER': {
      const m = matchAssignments(recs, { schemeId: p.schemeId, value: p.value, namespace: p.namespace, targetType: p.targetType }, ctx, fixture);
      if (m.mismatch) return insufficient(query, ['BUSINESS_TIME_GRANULARITY_MISMATCH']);
      res.recordIds = m.visible.map((r) => r.id);
      let targets = m.visible.map((r) => r.target);
      if (p.followMerge) {
        const f = followMerges(recs, ctx, [...new Set(targets)]);
        if (f.cycles.length) {
          res.outcome = 'INTEGRITY_ERROR';
          res.reasonCodes.push('MERGE_CYCLE');
          res.diagnostics.push(...f.cycles.map((c) => ({ code: 'MERGE_CYCLE', cycle: c.cycle })));
          res.integrityViolations.push('TMP-017');
          return res;
        }
        targets = [...f.resolved.map((r) => r.to), ...f.conflicts.flatMap((c) => c.survivors)];
        if (f.conflicts.length) {
          res.reasonCodes.push('CONFLICTING_MERGE_SURVIVORS');
          res.diagnostics.push(...f.conflicts.map((c) => ({ code: 'CONFLICTING_MERGE_SURVIVORS', at: c.at, survivors: c.survivors })));
          res.integrityViolations.push('TMP-017');
        }
        res.resolvedVia = f.resolved.filter((r) => r.path.length > 1).map((r) => ({ from: r.from, to: r.to }));
      }
      res.identities = [...new Set(targets)].sort();
      if (res.identities.length === 0) res.outcome = 'NOT_FOUND';
      else if (res.identities.length === 1) res.outcome = m.visible.every((r) => r.status === 'SUSPECT') ? 'PROVISIONAL_MATCH' : 'EXACT_MATCH';
      else {
        res.outcome = 'AMBIGUOUS';
        res.reasonCodes.push('MULTIPLE_CANDIDATES');
        const kind = classifyMultiTarget(m.visible, options.namespacePolicies);
        if (kind) {
          res.diagnostics.push({ code: kind });
          if (kind === 'EXCLUSIVE_NAMESPACE_CONFLICT') res.integrityViolations.push('TMP-015');
        }
      }
      return res;
    }
    case 'GET_ATTRIBUTE': {
      const c = recs.filter((r) => r.type === 'ATTRIBUTE' && r.subject === p.subject && r.attribute === p.attribute);
      if (mismatchOf(c)) return insufficient(query, ['BUSINESS_TIME_GRANULARITY_MISMATCH']);
      const vis = c.filter(V);
      res.recordIds = vis.map((r) => r.id);
      res.values = [...new Set(vis.map((r) => r.value))].sort();
      res.outcome = res.values.length === 0 ? 'NO_VALUE' : res.values.length === 1 ? 'VALUE' : 'CONFLICTING_VALUES';
      if (res.outcome === 'CONFLICTING_VALUES') res.integrityViolations.push('TMP-015');
      return res;
    }
    case 'GET_ASSERTIONS': {
      const vis = recs.filter((r) => r.type === 'ASSERTION' && r.subject === p.subject && r.attribute === p.attribute && V(r));
      res.values = vis.map((r) => r.value).sort();
      finishList(vis);
      return res;
    }
    case 'GET_LIFECYCLE': {
      const c = recs.filter((r) => r.type === 'LIFECYCLE' && r.subject === p.subject);
      if (mismatchOf(c)) return insufficient(query, ['BUSINESS_TIME_GRANULARITY_MISMATCH']);
      const vis = c.filter(V);
      res.values = vis.map((r) => r.state).sort();
      finishList(vis);
      return res;
    }
    case 'GET_SUCCESSORS':
    case 'GET_PREDECESSORS': {
      const succ = query.queryType === 'GET_SUCCESSORS';
      const vis = recs.filter((r) => r.type === 'RELATIONSHIP' && (succ ? r.from : r.to) === p.subject && V(r));
      res.identities = vis.map((r) => (succ ? r.to : r.from)).sort();
      finishList(vis);
      return res;
    }
    case 'GET_ACTIVE_TRADING_LINES': {
      const lines = (fixture.entities || []).filter((e) => e.type === 'TRADING_LINE' && e.instrument === p.instrument);
      const ids = lines.filter((l) => recs.some((r) => r.type === 'LIFECYCLE' && r.subject === l.id && r.state === 'ACTIVE' && V(r))).map((l) => l.id);
      res.identities = ids.sort();
      res.outcome = outcomeFor(ids.length);
      return res;
    }
    case 'LIST_MERGES': {
      const vis = recs.filter((r) => r.type === 'MERGE' && V(r) && ((r.sources || []).includes(p.identity) || r.survivor === p.identity));
      res.identities = vis.map((r) => r.id).sort();
      finishList(vis);
      return res;
    }
    default:
      res.outcome = 'UNSUPPORTED';
      res.reasonCodes.push('UNSUPPORTED_QUERY_TYPE');
      return res;
  }
}
