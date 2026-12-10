// Read-only instrument explorer over the Phase 04 synthetic universe and optional Phase 05 fixture records.
// Returns stable enterprise identities and architecture references. It does not invent canonical model attributes:
// data absent from the fixtures is reported as NOT_AVAILABLE_IN_FIXTURES. Browser-compatible ES module.

import { visibleAt } from './temporal-engine.mjs';

export const NOT_AVAILABLE = 'NOT_AVAILABLE_IN_FIXTURES';

/** Conceptual (CE-) and logical (LE-) model references from the canonical models; lifecycle models from lifecycle/corporate-action-impact.json. */
export const ARCHITECTURE_REFS = Object.freeze({
  INSTRUMENT: { conceptual: 'CE-001', logical: 'LE-013', lifecycleModel: 'LCM-INS' },
  ISSUER: { conceptual: 'CE-012', logical: 'LE-004' },
  CLASSIFICATION: { conceptual: 'CE-024', logical: 'LE-034' },
  VENUE: { conceptual: 'CE-015', logical: 'LE-035' },
  MARKET_SEGMENT: { conceptual: 'CE-016', logical: 'LE-037' },
  LISTING: { conceptual: 'CE-017', logical: 'LE-038', lifecycleModel: 'LCM-LST' },
  TRADING_LINE: { conceptual: 'CE-018', logical: 'LE-039', lifecycleModel: 'LCM-TL' },
  IDENTIFIER_ASSIGNMENT: { conceptual: 'CE-020', logical: 'LE-010', lifecycleModel: 'LCM-ASG' },
  RELATIONSHIP: { conceptual: 'CE-023', logical: 'LE-029' },
  SOURCE_ASSERTION: { conceptual: 'CE-027', logical: 'LE-040', lifecycleModel: 'LCM-MAP' },
});

const ref = (k) => ({ ...ARCHITECTURE_REFS[k] });

export function createExplorer({ universe, fixture = null, registry = null, lifecycleModels = [] }) {
  const byId = (list) => new Map(list.map((x) => [x.id, x]));
  const instruments = byId(universe.instruments);
  const listings = byId(universe.listings);
  const lines = byId(universe.tradingLines);
  const products = byId(universe.derivativeProducts);
  const records = (fixture && fixture.records) || [];

  const instrumentView = (i) => ({
    id: i.id, name: i.name, architectureRefs: ref('INSTRUMENT'),
    issuer: { status: NOT_AVAILABLE, architectureRefs: ref('ISSUER') },
    classifications: { status: NOT_AVAILABLE, architectureRefs: ref('CLASSIFICATION') },
    listingIds: [...(i.listings || [])], tradingLineIds: [...(i.tradingLines || [])],
  });

  return {
    listInstruments: () => universe.instruments.map(instrumentView),
    getInstrument: (id) => (instruments.has(id) ? instrumentView(instruments.get(id)) : null),
    getIssuer: (id) => (instruments.has(id) ? { instrumentId: id, status: NOT_AVAILABLE, architectureRefs: ref('ISSUER') } : null),
    getClassifications: (id) => (instruments.has(id) ? { instrumentId: id, status: NOT_AVAILABLE, architectureRefs: ref('CLASSIFICATION') } : null),
    listDerivativeProducts: () => universe.derivativeProducts.map((d) => ({ id: d.id, contractIds: [...(d.contracts || [])] })),
    getDerivativeProduct: (id) => (products.has(id) ? { id, contractIds: [...(products.get(id).contracts || [])] } : null),
    listListings: (instrumentId) => universe.listings.filter((l) => !instrumentId || l.instrument === instrumentId).map((l) => ({ id: l.id, instrumentId: l.instrument, operatingMic: l.operatingMic, architectureRefs: ref('LISTING') })),
    getListing: (id) => (listings.has(id) ? { id, instrumentId: listings.get(id).instrument, operatingMic: listings.get(id).operatingMic, tradingLineIds: universe.tradingLines.filter((t) => t.listing === id).map((t) => t.id), architectureRefs: ref('LISTING') } : null),
    listTradingLines: (filter = {}) => universe.tradingLines
      .filter((t) => (!filter.instrumentId || t.instrument === filter.instrumentId) && (!filter.listingId || t.listing === filter.listingId))
      .map((t) => ({ id: t.id, instrumentId: t.instrument, listingId: t.listing || null, mic: t.mic, currency: t.currency, recordedLifecycleStatus: t.lifecycleStatus || null, architectureRefs: ref('TRADING_LINE') })),
    listVenues: () => universe.venues.map((v) => ({ operatingMic: v.operatingMic, marketCountry: v.marketCountry, segmentMics: [...(v.segments || [])], architectureRefs: ref('VENUE'), segmentArchitectureRefs: ref('MARKET_SEGMENT') })),
    getTradingLineVenue: (id) => {
      const t = lines.get(id);
      if (!t) return null;
      const v = universe.venues.find((x) => x.operatingMic === t.mic || (x.segments || []).includes(t.mic));
      return v ? { tradingLineId: id, operatingMic: v.operatingMic, marketCountry: v.marketCountry, segmentMic: t.mic === v.operatingMic ? null : t.mic } : { tradingLineId: id, status: NOT_AVAILABLE };
    },
    /** Identifier assignments for an identity; restricted values withheld unless the caller supplies the scheme as entitled. */
    getIdentifierAssignments: (id, entitlements) => {
      if (!registry) return { status: NOT_AVAILABLE, reason: 'No registry supplied' };
      return registry.assignments.filter((a) => a.target === id).map((a) => {
        const s = registry.schemes.get(a.schemeId);
        const restricted = ['RESTRICTED', 'REDISTRIBUTION_PROHIBITED'].includes(s.licensing && s.licensing.usageRestrictionCode);
        const sch = entitlements && entitlements.schemes;
        const ok = !restricted || sch === '*' || (Array.isArray(sch) && sch.includes(s.id));
        return { assignmentId: a.id, schemeId: a.schemeId, namespace: a.namespace, value: ok ? a.value : null, entitlementStatus: ok ? 'RETURNED' : 'VALUE_WITHHELD', status: a.status, architectureRefs: ref('IDENTIFIER_ASSIGNMENT') };
      });
    },
    /** Phase 05 fixture relationships (predecessor/successor and others) visible at the explicit query context. */
    getRelationships: (id, ctx) => records.filter((r) => r.type === 'RELATIONSHIP' && (r.from === id || r.to === id) && visibleAt(r, ctx))
      .map((r) => ({ id: r.id, relType: r.relType || null, from: r.from, to: r.to, architectureRefs: ref('RELATIONSHIP') })),
    /** Lifecycle states recorded for a subject in the fixture at the explicit query context. */
    getLifecycleStates: (id, ctx) => ({
      subjectId: id,
      states: records.filter((r) => r.type === 'LIFECYCLE' && r.subject === id && visibleAt(r, ctx)).map((r) => ({ recordId: r.id, state: r.state, validFrom: r.validFrom || null, validTo: r.validTo || null })),
      permittedModels: lifecycleModels.map((m) => m.id),
    }),
  };
}
