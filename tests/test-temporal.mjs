// Phase 05 query tests and temporal boundary tests. Plain node:assert; no dependencies.
// Run: node tests/test-temporal.mjs   (see demonstrator/README.md for runtime fallbacks)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  evaluateQuery, inHalfOpen, isWellFormedInterval, followMerges, detectMasteredConflicts, classifyMultiTarget, makeContext,
  validateStateSequence, isPermittedTransition, checkFixtureLifecycles,
} from '../demonstrator/src/temporal-engine.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const load = (p) => JSON.parse(fs.readFileSync(path.join(root, p), 'utf8'));
const doc = load('examples/temporal-resolution-scenarios.json');
const lifecycleModels = load('lifecycle/corporate-action-impact.json').lifecycleModels;

const counts = { passed: 0, failed: 0, skipped: 0, unsupported: 0 };
const failures = [];
const unsupported = [];
const rows = [];
const record = (group, id, problems) => {
  if (problems.length) { counts.failed += 1; failures.push({ group, id, problems }); rows.push({ group, id, status: 'FAILED' }); } else { counts.passed += 1; rows.push({ group, id, status: 'PASSED' }); }
};
const sameSet = (a, b) => JSON.stringify([...a].sort()) === JSON.stringify([...b].sort());

/* ---- Phase 05 queries ---- */
const SUPPORTED = new Set(['RESOLVE_IDENTIFIER', 'GET_ATTRIBUTE', 'GET_ASSERTIONS', 'GET_LIFECYCLE', 'GET_SUCCESSORS', 'GET_PREDECESSORS', 'GET_ACTIVE_TRADING_LINES', 'LIST_MERGES']);
let queryTotal = 0;
for (const sc of doc.scenarios) {
  for (const q of sc.queries) {
    queryTotal += 1;
    const id = `${sc.id}/${q.id}`;
    if (!SUPPORTED.has(q.queryType)) { counts.unsupported += 1; unsupported.push({ id, reason: `query type ${q.queryType}` }); rows.push({ group: 'PHASE05', id, status: 'UNSUPPORTED' }); continue; }
    const r = evaluateQuery(sc.fixture, q);
    const e = q.expected;
    const p = [];
    if (r.outcome !== e.outcome) p.push(`outcome ${r.outcome} != ${e.outcome}`);
    if (e.identities && !sameSet(r.identities, e.identities)) p.push(`identities [${r.identities}] != [${e.identities}]`);
    if (e.values && !sameSet(r.values, e.values)) p.push(`values [${r.values}] != [${e.values}]`);
    if (e.recordIds && !sameSet(r.recordIds, e.recordIds)) p.push(`recordIds [${r.recordIds}] != [${e.recordIds}]`);
    if (e.resolvedVia && !sameSet((r.resolvedVia || []).map((x) => x.from), e.resolvedVia)) p.push(`resolvedVia ${JSON.stringify(r.resolvedVia)} != ${JSON.stringify(e.resolvedVia)}`);
    if (r.temporalContext && !r.temporalContext.knownAt) p.push('temporal context lacks knownAt');
    record('PHASE05', id, p);
  }
  if (sc.expectedIntegrityViolations) {
    const got = new Set(sc.queries.flatMap((q) => evaluateQuery(sc.fixture, q).integrityViolations));
    record('PHASE05', `${sc.id}/integrityViolations`, sameSet([...got], sc.expectedIntegrityViolations) ? [] : [`got [${[...got]}] expected [${sc.expectedIntegrityViolations}]`]);
  }
}

/* ---- Lifecycle models applied to fixture histories ---- */
const lifecycleFindings = doc.scenarios.flatMap((sc) => checkFixtureLifecycles(sc.fixture, lifecycleModels).map((f) => ({ scenario: sc.id, ...f })));
for (const sc of doc.scenarios) {
  if (!sc.fixture.records.some((r) => r.type === 'LIFECYCLE')) continue;
  record('LIFECYCLE', `${sc.id}/fixture-lifecycle-sequence`, lifecycleFindings.filter((f) => f.scenario === sc.id).map((f) => JSON.stringify(f)));
}

/* ---- Boundary tests ---- */
let boundary = 0;
const check = (id, fn) => { let p = []; try { p = fn() || []; } catch (e) { p = [`exception ${e.message}`]; } boundary += 1; record('BOUNDARY', id, p); };
const need = (c, m) => (c ? [] : [m]);

check('BND-T-01 validFrom is inclusive, validTo is exclusive (date)', () => [
  ...need(inHalfOpen('2024-07-01', '2024-08-01', '2024-07-01'), 'validFrom excluded'), ...need(!inHalfOpen('2024-07-01', '2024-08-01', '2024-08-01'), 'validTo included'),
  ...need(inHalfOpen('2024-07-01', '2024-08-01', '2024-07-31'), 'last day excluded'), ...need(!inHalfOpen('2024-07-01', '2024-08-01', '2024-06-30'), 'before from included')]);
check('BND-T-02 open-ended validity', () => [...need(inHalfOpen('2024-07-01', null, '2999-12-31'), 'open end'), ...need(inHalfOpen(undefined, '2024-07-01', '1900-01-01'), 'open start')]);
check('BND-T-03 recordedFrom inclusive and recordedTo exclusive (timestamp) via evaluateQuery', () => {
  const fx = { defaultGranularity: 'DATE', entities: [], records: [{ id: 'R1', type: 'ATTRIBUTE', subject: 'X', attribute: 'a', value: 'v', validFrom: '2024-01-01', validTo: null, recordedFrom: '2024-02-01T00:00:00Z', recordedTo: '2024-03-01T00:00:00Z' }] };
  const q = (k) => evaluateQuery(fx, { queryType: 'GET_ATTRIBUTE', parameters: { subject: 'X', attribute: 'a' }, businessTime: '2024-06-01', businessTimeGranularity: 'DATE', knownAt: k }).outcome;
  return [...need(q('2024-01-31T23:59:59Z') === 'NO_VALUE', 'before recordedFrom'), ...need(q('2024-02-01T00:00:00Z') === 'VALUE', 'at recordedFrom'), ...need(q('2024-02-29T23:59:59Z') === 'VALUE', 'just before recordedTo'), ...need(q('2024-03-01T00:00:00Z') === 'NO_VALUE', 'at recordedTo')];
});
check('BND-T-04 validity interval well-formedness (TMP-003)', () => [...need(!isWellFormedInterval('2024-02-01', '2024-01-01'), 'reversed accepted'), ...need(!isWellFormedInterval('2024-02-01', '2024-02-01'), 'empty interval accepted'), ...need(!isWellFormedInterval('2024-02-01', '2024-03-01T00:00:00Z'), 'mixed forms accepted'), ...need(isWellFormedInterval('2024-02-01', null), 'open end rejected')]);
const attrFx = { defaultGranularity: 'DATE', entities: [], records: [{ id: 'R1', type: 'ATTRIBUTE', subject: 'X', attribute: 'a', value: 'v', validFrom: '2024-01-01', validTo: null, recordedFrom: '2024-01-02T00:00:00Z', recordedTo: null }] };
const baseQ = { queryType: 'GET_ATTRIBUTE', parameters: { subject: 'X', attribute: 'a' }, businessTime: '2024-06-01', businessTimeGranularity: 'DATE', knownAt: '2025-01-01T00:00:00Z' };
check('BND-T-05 missing business time yields INSUFFICIENT_CONTEXT', () => { const { businessTime, ...q } = baseQ; const r = evaluateQuery(attrFx, q); return need(r.outcome === 'INSUFFICIENT_CONTEXT' && r.reasonCodes.includes('MISSING_BUSINESS_TIME'), r.outcome); });
check('BND-T-06 missing knowledge time yields INSUFFICIENT_CONTEXT (no clock fallback)', () => { const { knownAt, ...q } = baseQ; const r = evaluateQuery(attrFx, q); return need(r.outcome === 'INSUFFICIENT_CONTEXT' && r.reasonCodes.includes('MISSING_OR_INVALID_KNOWLEDGE_TIME'), r.outcome); });
check('BND-T-07 missing granularity yields INSUFFICIENT_CONTEXT', () => { const { businessTimeGranularity, ...q } = baseQ; return need(evaluateQuery(attrFx, q).outcome === 'INSUFFICIENT_CONTEXT', 'not insufficient'); });
check('BND-T-08 date versus timestamp mismatch: timestamp query on a date-granularity fixture', () => {
  const r = evaluateQuery(attrFx, { ...baseQ, businessTime: '2024-06-01T00:00:00Z', businessTimeGranularity: 'TIMESTAMP' });
  return need(r.outcome === 'INSUFFICIENT_CONTEXT' && r.reasonCodes.includes('BUSINESS_TIME_GRANULARITY_MISMATCH'), `${r.outcome} ${r.reasonCodes}`);
});
check('BND-T-09 declared granularity disagreeing with value form', () => need(evaluateQuery(attrFx, { ...baseQ, businessTime: '2024-06-01T00:00:00Z' }).outcome === 'INSUFFICIENT_CONTEXT', 'not insufficient'));
check('BND-T-10 dates are never converted to timestamps', () => need(makeContext({ ...baseQ, businessTime: '2024-06-01', businessTimeGranularity: 'TIMESTAMP' }).error !== undefined, 'date accepted as timestamp'));
check('BND-T-11 conflicting mastered attribute values are reported, not chosen', () => {
  const fx = { defaultGranularity: 'DATE', entities: [], records: [
    { id: 'A', type: 'ATTRIBUTE', subject: 'X', attribute: 'a', value: 'one', validFrom: '2024-01-01', validTo: null, recordedFrom: '2024-01-02T00:00:00Z', recordedTo: null },
    { id: 'B', type: 'ATTRIBUTE', subject: 'X', attribute: 'a', value: 'two', validFrom: '2024-01-01', validTo: null, recordedFrom: '2024-01-02T00:00:00Z', recordedTo: null }] };
  const r = evaluateQuery(fx, baseQ.queryType ? { ...baseQ } : baseQ, {}).outcome;
  const c = detectMasteredConflicts(fx.records, { businessTime: '2024-06-01', allHistory: false, granularity: 'DATE', knownAt: '2025-01-01T00:00:00Z' });
  return [...need(r === 'CONFLICTING_VALUES', r), ...need(c.length === 1, 'conflict not detected')];
});
check('BND-T-12 concurrent source assertions are not mastered conflicts', () => {
  const fx = { defaultGranularity: 'DATE', entities: [], records: [
    { id: 'A', type: 'ASSERTION', subject: 'X', attribute: 'a', value: 'one', source: 'S1', validFrom: '2024-01-01', validTo: null, recordedFrom: '2024-01-02T00:00:00Z', recordedTo: null },
    { id: 'B', type: 'ASSERTION', subject: 'X', attribute: 'a', value: 'two', source: 'S2', validFrom: '2024-01-01', validTo: null, recordedFrom: '2024-01-02T00:00:00Z', recordedTo: null }] };
  const ctx = { businessTime: '2024-06-01', allHistory: false, granularity: 'DATE', knownAt: '2025-01-01T00:00:00Z' };
  const r = evaluateQuery(fx, { ...baseQ, queryType: 'GET_ASSERTIONS' });
  return [...need(detectMasteredConflicts(fx.records, ctx).length === 0, 'assertions reported as conflict'), ...need(r.outcome === 'MULTIPLE_VALUES', r.outcome)];
});
const asg = (id, ns, value, target) => ({ id, type: 'ASSIGNMENT', schemeId: 'S', namespace: ns, value, target, targetType: 'LISTING', validFrom: '2024-01-01', validTo: null, recordedFrom: '2024-01-02T00:00:00Z', recordedTo: null });
check('BND-T-13 exclusive-namespace conflict versus legitimate non-exclusive ambiguity; unspecified is never assumed', () => {
  const recs = [asg('A1', 'NS-X', 'v', 'L1'), asg('A2', 'NS-X', 'v', 'L2')];
  const ctx = { businessTime: '2024-06-01', allHistory: false, granularity: 'DATE', knownAt: '2025-01-01T00:00:00Z' };
  return [
    ...need(classifyMultiTarget(recs) === 'EXCLUSIVITY_UNSPECIFIED', 'unspecified not reported'),
    ...need(classifyMultiTarget(recs, { 'NS-X': { exclusive: true } }) === 'EXCLUSIVE_NAMESPACE_CONFLICT', 'exclusive'),
    ...need(classifyMultiTarget(recs, { 'NS-X': { exclusive: false } }) === 'LEGITIMATE_NON_EXCLUSIVE_AMBIGUITY', 'non-exclusive'),
    ...need(detectMasteredConflicts(recs, ctx, { 'NS-X': { exclusive: true } }).length === 1, 'exclusive conflict not detected'),
    ...need(detectMasteredConflicts(recs, ctx, { 'NS-X': { exclusive: false } }).length === 0, 'non-exclusive reported'),
    ...need(detectMasteredConflicts(recs, ctx).length === 0, 'unspecified reported as conflict')];
});
const merge = (id, sources, survivor) => ({ id, type: 'MERGE', sources, survivor, validFrom: '2024-01-01', validTo: null, recordedFrom: '2024-01-02T00:00:00Z', recordedTo: null });
const mctx = { businessTime: '2024-06-01', allHistory: false, granularity: 'DATE', knownAt: '2025-01-01T00:00:00Z' };
check('BND-T-14 merge chain followed transitively', () => { const f = followMerges([merge('M1', ['A'], 'B'), merge('M2', ['B'], 'C')], mctx, ['A']); return need(f.resolved[0].to === 'C' && !f.cycles.length && !f.conflicts.length, JSON.stringify(f)); });
check('BND-T-15 merge cycle detected', () => { const f = followMerges([merge('M1', ['A'], 'B'), merge('M2', ['B'], 'A')], mctx, ['A']); return need(f.cycles.length === 1 && f.resolved.length === 0, JSON.stringify(f)); });
check('BND-T-16 self-merge detected as a cycle', () => need(followMerges([merge('M1', ['A'], 'A')], mctx, ['A']).cycles.length === 1, 'self merge not a cycle'));
check('BND-T-17 conflicting merge survivors reported, first mapping not chosen', () => { const f = followMerges([merge('M1', ['A'], 'B'), merge('M2', ['A'], 'C')], mctx, ['A']); return need(f.conflicts.length === 1 && f.resolved.length === 0 && sameSet(f.conflicts[0].survivors, ['B', 'C']), JSON.stringify(f)); });
check('BND-T-18 merge closed in recorded time is not followed (unmerge by recorded-time closure)', () => {
  const m = { ...merge('M1', ['A'], 'B'), recordedTo: '2024-12-01T00:00:00Z' };
  return [...need(followMerges([m], { ...mctx, knownAt: '2025-01-01T00:00:00Z' }, ['A']).resolved[0].to === 'A', 'merge still followed'), ...need(followMerges([m], { ...mctx, knownAt: '2024-11-01T00:00:00Z' }, ['A']).resolved[0].to === 'B', 'earlier knowledge lost the merge')];
});
check('BND-T-19 resolution does not follow succession (RESOLVE_IDENTIFIER returns the assigned target only)', () => {
  const fx = { defaultGranularity: 'DATE', entities: [], records: [asg('A1', 'NS-X', 'v', 'OLD'),
    { id: 'R1', type: 'RELATIONSHIP', relType: 'SUCCEEDED_BY', from: 'OLD', to: 'NEW', validFrom: '2024-01-01', validTo: null, recordedFrom: '2024-01-02T00:00:00Z', recordedTo: null }] };
  const r = evaluateQuery(fx, { ...baseQ, queryType: 'RESOLVE_IDENTIFIER', parameters: { schemeId: 'S', value: 'v', namespace: 'NS-X', targetType: 'LISTING' } });
  return need(sameSet(r.identities, ['OLD']), `identities ${r.identities}`);
});
check('BND-T-20 lifecycle transition sequences', () => {
  const tl = lifecycleModels.find((m) => m.id === 'LCM-TL');
  const states = (tl.states || []).map((s) => (s.id || s));
  const t = tl.transitions[0];
  const from = Array.isArray(t.from) ? t.from[0] : t.from;
  const bad = states.find((a) => states.find((b) => !isPermittedTransition(tl, a, b)));
  const badTo = bad && states.find((b) => !isPermittedTransition(tl, bad, b));
  return [...need(validateStateSequence(tl, [from, t.to]).valid, 'permitted transition rejected'), ...need(!bad || !validateStateSequence(tl, [bad, badTo]).valid, 'forbidden transition accepted'), ...need(!validateStateSequence(tl, ['NOT_A_STATE']).valid, 'unknown state accepted')];
});
check('BND-T-21 every fixture lifecycle history follows its lifecycle model (findings are fixture inconsistencies, not altered)', () => lifecycleFindings.map((f) => JSON.stringify(f)));

const total = counts.passed + counts.failed + counts.skipped + counts.unsupported;
const summary = { suite: 'temporal', counts: { ...counts, total }, phase05Queries: queryTotal, boundaryTests: boundary, unsupported, failures, lifecycleFindings };
console.log(rows.filter((r) => r.status !== 'PASSED').map((r) => `${r.status.padEnd(11)} ${r.group.padEnd(9)} ${r.id}`).join('\n'));
console.log(`\nTemporal suite: passed=${counts.passed} failed=${counts.failed} skipped=${counts.skipped} unsupported=${counts.unsupported}`);
for (const f of failures) console.log(`FAIL ${f.id}: ${f.problems.join('; ')}`);
console.log(`JSON_SUMMARY ${JSON.stringify(summary)}`);
process.exit(counts.failed ? 1 : 0);
