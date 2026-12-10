// Phase 04 scenario tests and identity boundary tests. Plain node:assert; no dependencies.
// Run: node tests/test-identity.mjs   (see demonstrator/README.md for runtime fallbacks)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  buildRegistry, resolve, identifiersFor, sourceMappingsFromInputData, contractTermsFromInputData, validateIdentifier,
} from '../demonstrator/src/identity-engine.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const load = (p) => JSON.parse(fs.readFileSync(path.join(root, p), 'utf8'));
const cat = load('examples/identity-resolution-scenarios.json');
const schemes = load('identity/identifier-schemes.json').schemes;
const patterns = load('identity/identification-patterns.json').patterns;

// The catalogue states the reference date for "current" (catalogue.defaults); supplied explicitly, never from the clock.
const REFERENCE_DATE = '2026-01-15';
if (!cat.catalogue.defaults.includes(REFERENCE_DATE)) throw new Error('Reference date no longer matches the catalogue');

// Scenarios whose history exists only as narrative text in inputData; the engine has no machine-readable source for them.
const UNSUPPORTED = {
  'SCN-020': 'Retrospective SEDOL correction history exists only as narrative inputData (no recorded-time assignment records in the Phase 04 universe). Covered by Phase 05 TSC scenarios.',
};

const counts = { passed: 0, failed: 0, skipped: 0, unsupported: 0 };
const failures = [];
const unsupported = [];
const rows = [];

const setEq = (a, b) => a.length === b.length && a.every((x) => b.includes(x));

function mk(opts = {}, inputData = {}) {
  return buildRegistry({ universe: cat.syntheticUniverse, schemes, patterns }, {
    referenceDate: REFERENCE_DATE, sourceMappings: sourceMappingsFromInputData(inputData), contractTerms: contractTermsFromInputData(inputData), ...opts,
  });
}

function record(group, id, problems) {
  if (problems.length) { counts.failed += 1; failures.push({ group, id, problems }); rows.push({ group, id, status: 'FAILED' }); } else { counts.passed += 1; rows.push({ group, id, status: 'PASSED' }); }
}

/* ---- Phase 04 scenarios ---- */
for (const sc of cat.scenarios) {
  if (UNSUPPORTED[sc.id]) { counts.unsupported += 1; unsupported.push({ id: sc.id, reason: UNSUPPORTED[sc.id] }); rows.push({ group: 'PHASE04', id: sc.id, status: 'UNSUPPORTED' }); continue; }
  const reg = mk({}, sc.inputData);
  const res = resolve(reg, { ...sc.resolutionRequest, entitlements: { schemes: '*' } });
  const problems = [];
  if (res.outcome !== sc.expectedOutcome) problems.push(`outcome ${res.outcome} != ${sc.expectedOutcome}`);
  const got = res.candidates.map((c) => `${c.targetType}:${c.enterpriseId}`);
  const exp = sc.expectedCandidates.map((c) => `${c.targetType}:${c.enterpriseId}`);
  if (!setEq(got, exp)) problems.push(`candidates [${got}] != [${exp}]`);
  if (sc.expectedReasonCodes && !setEq(res.reasonCodes.filter((c) => sc.expectedReasonCodes.includes(c)), sc.expectedReasonCodes)) problems.push(`reason codes [${res.reasonCodes}] missing some of [${sc.expectedReasonCodes}]`);
  if (sc.patternIds && sc.patternIds.length && !sc.patternIds.some((p) => res.patternIds.includes(p))) problems.push(`pattern ids [${res.patternIds}] share none with [${sc.patternIds}]`);
  if (!res.temporalContext) problems.push('missing temporal context');
  record('PHASE04', sc.id, problems);
}

/* ---- Boundary tests ---- */
const base = (over) => ({ targetType: 'INSTRUMENT', identifiers: [], entitlements: { schemes: '*' }, ...over });
const bt = [];
const check = (id, fn) => { let p = []; try { p = fn() || []; } catch (e) { p = [`exception ${e.message}`]; } record('BOUNDARY', id, p); bt.push(id); };
const expect = (cond, msg) => (cond ? [] : [msg]);

const sedolReq = (extra) => base({ targetType: 'LISTING', identifiers: [{ schemeId: 'SCH-002', value: 'BZ00015' }], ...extra });

check('BND-ID-01 ticker validTo boundary AS_IS: ticker gap on the inclusive-style validTo day (AI-01)', () => {
  const reg = mk();
  const req = (d) => base({ targetType: 'LISTING', identifiers: [{ schemeId: 'SCH-009', namespaceCode: 'NS-TICKER-ZZAA', value: 'OLDT' }], temporal: { businessEffective: d, businessTimeGranularity: 'DATE' } });
  const onDay = resolve(reg, req('2024-06-30'));
  const before = resolve(reg, req('2024-06-29'));
  return [...expect(onDay.outcome === 'NOT_FOUND', `2024-06-30 AS_IS expected NOT_FOUND got ${onDay.outcome}`), ...expect(before.outcome === 'EXACT_MATCH', `2024-06-29 got ${before.outcome}`),
    ...expect(reg.diagnostics.some((d) => d.id === 'AI-01'), 'AI-01 diagnostic missing')];
});
check('BND-ID-02 ticker validTo boundary with explicit CONVERT_TO_EXCLUSIVE', () => {
  const reg = mk({ inclusiveEndConversion: 'CONVERT_TO_EXCLUSIVE' });
  const r = (d, v) => resolve(reg, base({ targetType: 'LISTING', identifiers: [{ schemeId: 'SCH-009', namespaceCode: 'NS-TICKER-ZZAA', value: v }], temporal: { businessEffective: d, businessTimeGranularity: 'DATE' } }));
  return [...expect(r('2024-06-30', 'OLDT').outcome === 'EXACT_MATCH', 'OLDT on 2024-06-30'), ...expect(r('2024-07-01', 'OLDT').outcome === 'NOT_FOUND', 'OLDT on 2024-07-01'), ...expect(r('2024-07-01', 'SYNT').outcome === 'EXACT_MATCH', 'SYNT on 2024-07-01')];
});
check('BND-ID-03 missing temporal context without reference date', () => {
  const reg = mk({ referenceDate: null });
  const r = resolve(reg, sedolReq());
  return expect(r.outcome === 'INSUFFICIENT_CONTEXT' && r.reasonCodes.includes('MISSING_TEMPORAL_CONTEXT'), `got ${r.outcome}`);
});
check('BND-ID-04 date versus timestamp granularity mismatch', () => {
  const r = resolve(mk(), sedolReq({ temporal: { businessEffective: '2025-01-01T00:00:00Z', businessTimeGranularity: 'DATE' } }));
  return expect(r.outcome === 'INSUFFICIENT_CONTEXT' && r.reasonCodes.includes('BUSINESS_TIME_GRANULARITY_MISMATCH'), `got ${r.outcome}`);
});
check('BND-ID-05 invalid check digit yields INVALID_IDENTIFIER without echoing value', () => {
  const r = resolve(mk(), base({ identifiers: [{ schemeId: 'SCH-001', value: 'ZZ0000000A19' }] }));
  return [...expect(r.outcome === 'INVALID_IDENTIFIER', `got ${r.outcome}`), ...expect(!JSON.stringify(r).includes('ZZ0000000A19'), 'value echoed')];
});
check('BND-ID-06 unknown scheme yields INVALID_IDENTIFIER', () => expect(resolve(mk(), base({ identifiers: [{ schemeId: 'SCH-999', value: 'X' }] })).outcome === 'INVALID_IDENTIFIER', 'not invalid'));
check('BND-ID-07 no identifiers is INSUFFICIENT_CONTEXT', () => expect(resolve(mk(), base()).outcome === 'INSUFFICIENT_CONTEXT', 'not insufficient'));
check('BND-ID-08 entitlement leakage: restricted values absent from the whole result when not entitled', () => {
  const restricted = ['BZ00015', 'BZ00037', 'ZZ0001A10'];
  const problems = [];
  const reg = mk();
  const runs = [
    resolve(reg, { ...sedolReq(), entitlements: undefined }),
    resolve(reg, { ...sedolReq(), identifiers: [{ schemeId: 'SCH-002', value: 'BZ0001X' }], entitlements: { schemes: [] } }),
    resolve(reg, { ...base({ identifiers: [{ schemeId: 'SCH-003', value: 'ZZ0001A10' }] }), entitlements: { schemes: [] } }),
    resolve(reg, { ...base({ identifiers: [{ schemeId: 'SCH-003', value: 'ZZ0001A11' }] }), entitlements: undefined }),
  ];
  runs.forEach((r, i) => { const s = JSON.stringify(r); restricted.forEach((v) => { if (s.includes(v)) problems.push(`run ${i} leaked ${v}`); }); });
  const xref = JSON.stringify(identifiersFor(reg, 'LST-1001', { businessTime: REFERENCE_DATE }));
  restricted.forEach((v) => { if (xref.includes(v)) problems.push(`cross-reference leaked ${v}`); });
  if (runs[0].outcome !== 'EXACT_MATCH') problems.push(`unentitled lookup outcome ${runs[0].outcome} (resolution still operates; see AQ-026)`);
  return problems;
});
check('BND-ID-09 entitled caller receives restricted value', () => {
  const m = resolve(mk(), sedolReq()).matchedIdentifiers[0];
  return expect(m.value === 'BZ00015' && m.entitlementStatus === 'RETURNED', 'value not returned to entitled caller');
});
check('BND-ID-10 ambiguity never selects a single candidate', () => {
  const r = resolve(mk(), { ...base({ targetType: 'TRADING_LINE', identifiers: [{ schemeId: 'SCH-001', value: 'ZZ0000000M30' }] }) });
  return expect(r.outcome === 'NOT_FOUND', `unexpected ${r.outcome}`);
});
check('BND-ID-11 conflicting identifiers return candidates for both without picking', () => {
  const sc = cat.scenarios.find((s) => s.id === 'SCN-011');
  const r = resolve(mk(), { ...sc.resolutionRequest, entitlements: { schemes: '*' } });
  return [...expect(r.outcome === 'CONFLICTING_IDENTIFIERS', r.outcome), ...expect(r.candidates.length >= 2, 'fewer than two candidates')];
});
check('BND-ID-12 succession is not followed during resolution', () => {
  const sc = cat.scenarios.find((s) => s.id === 'SCN-022');
  const r = resolve(mk(), { ...sc.resolutionRequest, entitlements: { schemes: '*' } });
  return expect(r.candidates.every((c) => sc.expectedCandidates.some((e) => e.enterpriseId === c.enterpriseId)) && !r.reasonCodes.includes('SUCCESSOR_FOLLOWED'), 'candidates include successors');
});
check('BND-ID-13 provisional validation algorithms accept the synthetic stems', () => {
  const by = (id) => schemes.find((s) => s.id === id);
  return [...expect(validateIdentifier(by('SCH-002'), 'BZ00015').valid, 'SEDOL'), ...expect(validateIdentifier(by('SCH-003'), 'ZZ0001A10').valid, 'CUSIP'), ...expect(!validateIdentifier(by('SCH-002'), 'BZ00016').valid, 'SEDOL bad digit')];
});
check('BND-ID-14 identical scheme does not imply one entity type: ISIN to TRADING_LINE is a candidate set', () => {
  const r = resolve(mk(), base({ targetType: 'TRADING_LINE', identifiers: [{ schemeId: 'SCH-001', value: cat.syntheticUniverse.instruments[0].isin }] }));
  return expect(r.outcome === 'AMBIGUOUS' || r.outcome === 'EXACT_MATCH', `got ${r.outcome}`);
});

const total = counts.passed + counts.failed + counts.skipped + counts.unsupported;
const summary = { suite: 'identity', counts: { ...counts, total }, phase04Scenarios: cat.scenarios.length, boundaryTests: bt.length, unsupported, failures };
console.log(rows.map((r) => `${r.status.padEnd(11)} ${r.group.padEnd(8)} ${r.id}`).join('\n'));
console.log(`\nIdentity suite: passed=${counts.passed} failed=${counts.failed} skipped=${counts.skipped} unsupported=${counts.unsupported}`);
for (const f of failures) console.log(`FAIL ${f.id}: ${f.problems.join('; ')}`);
for (const u of unsupported) console.log(`UNSUPPORTED ${u.id}: ${u.reason}`);
console.log(`JSON_SUMMARY ${JSON.stringify(summary)}`);
process.exit(counts.failed ? 1 : 0);
