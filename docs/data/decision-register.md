# Architecture decision register

All decisions are **Proposed** and pending validation. They are not established standards and make no claim of standards compliance. Model element IDs refer to [conceptual-model.json](../models/conceptual/conceptual-model.json) (CE/CR/CG/CC) and [logical-model.json](../models/logical/logical-model.json) (LE/LA/LR/LG/LC); concept IDs refer to the [glossary](../glossary/business-glossary.md) and principles to [principles.md](../architecture/principles.md). Open questions are in [open-questions.md](../architecture/open-questions.md).

| ID | Title | Status |
| --- | --- | --- |
| ADR-001 | Separation of instrument and market representation identity | Proposed |
| ADR-002 | Persistent enterprise instrument identifiers | Proposed |
| ADR-003 | Identifier assignments as first-class entities | Proposed |
| ADR-004 | Explicit identity resolution target granularity | Proposed |
| ADR-005 | Separation of subtyping and classification | Proposed |
| ADR-006 | Bitemporal reference data architecture | Proposed |
| ADR-007 | Preservation of source assertions and provenance | Proposed |
| ADR-008 | Instrument succession versus attribute versioning | Proposed |
| ADR-009 | Separation of listing and trading line | Proposed |
| ADR-010 | Canonical machine-readable model sources | Proposed |
| ADR-011 | Identity resolution as an enterprise capability | Proposed |
| ADR-012 | Separation of resolution, cross-referencing and mastering | Proposed |
| ADR-013 | Machine-readable identification patterns | Proposed |
| ADR-014 | Explicit ambiguity and conflict handling | Proposed |
| ADR-015 | Temporal identity resolution | Proposed |
| ADR-016 | Controlled identity merge and unmerge | Proposed |
| ADR-017 | Identifier entitlement-aware publication | Proposed |
| ADR-018 | Half-open temporal validity intervals | Proposed |
| ADR-019 | Explicit business-time granularity | Proposed |
| ADR-020 | Historical reconstruction and knowledge-time queries | Proposed |
| ADR-021 | Independent instrument and market representation lifecycles | Proposed |
| ADR-022 | Evidence-driven corporate action identity decisions | Proposed |
| ADR-023 | Non-destructive temporal corrections | Proposed |

## ADR-001: Separation of instrument and market representation identity

- **Status:** Proposed
- **Context:** Sources commonly blur an instrument with where it is listed or traded. Identifiers resolve to different granularities (instrument, listing, trading line).
- **Proposed decision:** Financial Instrument, Listing and Trading Line each have their own persistent identity. Market representation entities reference the instrument; the instrument never depends on them. An instrument may have no listing or trading line.
- **Alternatives considered:** (a) Single "security" record with market attributes embedded. (b) Instrument identity derived from instrument plus market key.
- **Rationale:** Prevents identity change when venues, currencies or listings change; supports multiple listings and trading currencies.
- **Consequences:** More entities and joins; resolution must state its target granularity (ADR-004). Consumers needing a single line must be given an explicit selection rule.
- **Related principles:** PRN-002, PRN-003. **Related concepts:** CON-001, CON-020, CON-021. **Model:** CE-001, CE-017, CE-018, CC-011, LE-013, LE-038, LE-039.
- **Outstanding validation:** Confirm with stewards that no required use case needs derived identity; resolve AQ-001.

## ADR-002: Persistent enterprise instrument identifiers

- **Status:** Proposed
- **Context:** External identifiers are reassigned, withdrawn, licensed or scoped to a market. No single external identifier is assumed to cover all instruments.
- **Proposed decision:** Each distinct financial instrument has a persistent enterprise identity (`instrumentId`) independent of any external identifier. Funds and derivative products have separate identities (`fundId`, `derivativeProductId`).
- **Alternatives considered:** (a) Use ISIN as primary key. (b) Use a vendor identifier. (c) Use a composite natural key.
- **Rationale:** Stability across source changes and licensing constraints; avoids unsupported uniqueness assumptions.
- **Consequences:** Requires an identity creation and retirement process and identity resolution capability. External identifiers become attributes via assignments.
- **Related principles:** PRN-003, PRN-011. **Related concepts:** CON-031. **Model:** CE-001, CE-014, CE-007, LC-012, LC-024, LC-025.
- **Outstanding validation:** Define the criteria for creating a new identity versus amending an existing one (AQ-002, AQ-004).

## ADR-003: Identifier assignments as first-class entities

- **Status:** Proposed
- **Context:** An identifier value has meaning only with its scheme, namespace, target and period.
- **Proposed decision:** Identifier Scheme, Namespace, Allocation Authority and Assignment are explicit entities. Assignments carry target, status, validity and usage rights.
- **Alternatives considered:** (a) Identifier columns on the instrument. (b) A generic key-value attribute table without scheme semantics.
- **Rationale:** Supports reassignment, withdrawal, conflict and licensing control without schema change per scheme.
- **Consequences:** Polymorphic target reference needs rule-based integrity (LC-013). Querying by identifier requires namespace context.
- **Related principles:** PRN-004, PRN-006, PRN-016. **Related concepts:** CON-032 to CON-037. **Model:** CE-019 to CE-022, CE-031, LE-007 to LE-012.
- **Outstanding validation:** Namespace definitions for each scheme (AQ-005, AQ-006); licensing terms (AQ-010).

## ADR-004: Explicit identity resolution target granularity

- **Status:** Proposed
- **Context:** The same identifier type may refer to an instrument, listing or trading line depending on scheme, and composite patterns may be ambiguous.
- **Proposed decision:** Each namespace and each identification pattern declares a resolution target kind and an evidence-based uniqueness status. No pattern is assumed unique. Resolution results state the target level.
- **Alternatives considered:** (a) Assume a default level for all identifiers. (b) Declare ISIN plus country plus currency or ISIN plus MIC plus currency unique.
- **Rationale:** Avoids silent mis-resolution and unsupported uniqueness claims.
- **Consequences:** Resolution can return multiple or no results; ambiguity handling is required (PRN-008).
- **Related principles:** PRN-005, PRN-007, PRN-008. **Related concepts:** CON-037 to CON-040. **Model:** CE-021, CE-031, CC-007, LA-009-06, LA-011-04, LC-010, LC-011, LC-013, LC-014.
- **Outstanding validation:** Evidence for uniqueness status of each namespace and pattern; persistence of resolution outcomes (AQ-014).

## ADR-005: Separation of subtyping and classification

- **Status:** Proposed
- **Context:** Structural differences (equity, debt, fund, derivative) differ from classification perspectives (legal, economic, regulatory, investment).
- **Proposed decision:** Structural subtype is a single-valued discriminator selecting subtype entities or composed terms; classification uses separate schemes, values and assignments. Subtypes are added only where justified.
- **Alternatives considered:** (a) A single type hierarchy encoding classification. (b) Classification only, with no subtype entities.
- **Rationale:** Classifications are many, versioned and perspective-specific; structure drives attributes.
- **Consequences:** Overlapping conceptual kinds are expressed by security indicator and classification. Consumers must not infer subtype from classification.
- **Related principles:** PRN-009, PRN-010. **Related concepts:** CON-002, CON-010. **Model:** CG-001, CG-002, CE-024, CE-025, LG-001, LG-002, LC-030.
- **Outstanding validation:** Hybrid instruments (AQ-015); fund interests that are securities (AQ-018).

## ADR-006: Bitemporal reference data architecture

- **Status:** Proposed
- **Context:** Corrections and late-arriving facts require knowing both when a fact was true and when it was known.
- **Proposed decision:** Versioned entities carry business validity (`validFrom`, `validTo`) and system recorded period (`recordedFrom`, `recordedTo`), with a record identity separate from persistent business identity. Evidence entities are append-only.
- **Alternatives considered:** (a) Single effective-dated history. (b) Audit log outside the model.
- **Rationale:** Supports point-in-time and as-known-at reconstruction without losing prior knowledge.
- **Consequences:** More complex queries and constraints (LC-015, LC-016). Granularity of business time is unresolved.
- **Related principles:** PRN-011, PRN-012. **Related concepts:** CON-045 to CON-048. **Model:** PAT-001, PAT-002, LC-015, LC-016, LC-023.
- **Outstanding validation:** Date versus timestamp business time (AQ-019); retention and correction policies.

## ADR-007: Preservation of source assertions and provenance

- **Status:** Proposed
- **Context:** Mastered values must be explainable, and source claims conflict.
- **Proposed decision:** Source assertions are retained as received. Mastered attribute values link to supporting assertions through Attribute Provenance referencing a historical record. Attribute-level authority rules rank sources.
- **Alternatives considered:** (a) Store only mastered values. (b) Provenance at record level only.
- **Rationale:** Enables audit, survivorship replay and steward review.
- **Consequences:** Storage growth; polymorphic references need rule-based integrity.
- **Related principles:** PRN-014, PRN-015. **Related concepts:** CON-049 to CON-055. **Model:** CE-027, CE-028, CR-050, LE-040, LE-041, LE-042, LC-023.
- **Outstanding validation:** Survivorship rule governance; assertion subject granularity (AQ-022).

## ADR-008: Instrument succession versus attribute versioning

- **Status:** Proposed
- **Context:** Some corporate actions change attributes of one instrument; others create, end or replace instruments.
- **Proposed decision:** Attribute change is represented as record versioning of one identity. Replacement or continuation across identities is an explicit Instrument Relationship, optionally linked to a Corporate Action. Criteria for a new identity are governed decisions.
- **Alternatives considered:** (a) Always version one identity. (b) Always create a new identity on any action.
- **Rationale:** Preserves historical identity and supports one-to-many and many-to-one succession.
- **Consequences:** Needs governed criteria and steward review.
- **Related principles:** PRN-011, PRN-013. **Related concepts:** CON-042 to CON-044. **Model:** CE-023, CE-026, LE-029, LE-030, LE-031, LC-017.
- **Outstanding validation:** Criteria and examples per action type (AQ-002, AQ-017).

## ADR-009: Separation of listing and trading line

- **Status:** Proposed
- **Context:** Listing is an admission under venue rules; trading line is a quotable representation in a currency. They may differ in number and existence.
- **Proposed decision:** Listing and Trading Line are separate entities. A trading line may reference a listing optionally; when it does, instrument and venue must agree.
- **Alternatives considered:** (a) Merge into one entity. (b) Require every trading line to have a listing.
- **Rationale:** Supports trading without formal listing and multiple lines per listing.
- **Consequences:** Consumers must choose the level they need.
- **Related principles:** PRN-002. **Related concepts:** CON-020, CON-021. **Model:** CE-017, CE-018, CR-015, CC-002, LE-038, LE-039, LA-039-05, LC-020.
- **Outstanding validation:** How trading without admission is represented and classified (AQ-001).

## ADR-010: Canonical machine-readable model sources

- **Status:** Proposed
- **Context:** The architecture is a model-as-code case study requiring traceability and later automated processing.
- **Proposed decision:** The JSON files are the canonical conceptual and logical model sources, with stable cross-reference IDs. Markdown files are explanatory views that must not introduce conflicting definitions.
- **Alternatives considered:** (a) Markdown as the source. (b) A modelling tool repository.
- **Rationale:** Enables validation and generation while remaining technology-neutral.
- **Consequences:** Markdown views must be reviewed with JSON changes; a validation procedure is needed.
- **Related principles:** PRN-017, PRN-018. **Related concepts:** none. **Model:** CM-FIM, LM-FIM.
- **Outstanding validation:** Agreed schema for the model JSON and automated consistency checks.

Phase 04 decisions below relate to [identity-resolution.md](../identity/identity-resolution.md), [identity-mastering.md](../identity/identity-mastering.md), [identifier-schemes.json](../identity/identifier-schemes.json), [identification-patterns.json](../identity/identification-patterns.json), the [API contract](../contracts/api/identity-resolution.openapi.json) and the [scenarios](../examples/identity-resolution-scenarios.json).

## ADR-011: Identity resolution as an enterprise capability

- **Status:** Proposed
- **Context:** Consumers need consistent answers to "which enterprise identity does this identifier denote at this level?". Ad hoc per-consumer lookups give inconsistent target levels and silent selection.
- **Proposed decision:** Identity resolution is a logical enterprise capability with one set of target types, outcomes and ambiguity rules. It may be realised as a library, service or database function; a separately deployed microservice is not required.
- **Alternatives considered:** (a) Each consuming application resolves its own identifiers. (b) A mandatory standalone service. (c) Resolution embedded in the mastering component.
- **Rationale:** Shared semantics avoid divergence; deployment shape is not yet justified by evidence (PRN-017).
- **Consequences:** The semantic contract must be governed; deployment decisions are deferred and need non-functional evidence.
- **Related principles:** PRN-005, PRN-008, PRN-017. **Related concepts:** CON-038, CON-039. **Model:** CE-031, LE-010, LE-011.
- **Outstanding validation:** Latency, scale and entitlement needs that would favour a deployment option.

## ADR-012: Separation of resolution, cross-referencing and mastering

- **Status:** Proposed
- **Context:** Read queries and identity maintenance have different risk and authority. A lookup that creates or merges identities can corrupt history.
- **Proposed decision:** Resolution and cross-referencing are read-only. Creation, merge, unmerge, succession and survivorship are mastering actions with stewardship and audit. An ambiguous lookup never changes identities.
- **Alternatives considered:** (a) Resolve-or-create semantics. (b) A single combined component.
- **Rationale:** Protects persistent identity (PRN-003) and provenance (PRN-014).
- **Consequences:** Unmatched lookups yield NOT_FOUND and, at most, a reported work item; consumers needing a new identity must go through mastering.
- **Related principles:** PRN-003, PRN-013, PRN-014, PRN-015. **Related concepts:** CON-039, CON-051, CON-055. **Model:** CE-027, LE-040, LE-041, LE-042.
- **Outstanding validation:** Service-level expectations for identity creation requests (AQ-014).

## ADR-013: Machine-readable identification patterns

- **Status:** Proposed
- **Context:** Patterns such as ISIN plus MIC plus currency are used informally and are sometimes treated as unique keys.
- **Proposed decision:** Identification patterns are declared as data (components, roles, intended target, matching rules, uniqueness expectation, temporal needs). Each is a candidate pattern; no pattern is declared universally unique. Direct matching, contextual filtering and economic-term matching are distinguished.
- **Alternatives considered:** (a) Hard-coded matching logic. (b) Declare selected composites unique.
- **Rationale:** Makes assumptions reviewable, testable against scenarios and consistent with PRN-006 and PRN-007.
- **Consequences:** The pattern catalogue must be maintained and evidenced; engines interpret it.
- **Related principles:** PRN-006, PRN-007, PRN-018. **Related concepts:** CON-037. **Model:** CE-031, LE-011, LE-012, LC-010, LC-011.
- **Outstanding validation:** Evidence for uniqueness status per pattern and namespace (AQ-005, AQ-006).

## ADR-014: Explicit ambiguity and conflict handling

- **Status:** Proposed
- **Context:** Identifiers commonly match several market representations, and supplied identifiers may disagree.
- **Proposed decision:** Resolution returns one of EXACT_MATCH, AMBIGUOUS, NOT_FOUND, INVALID_IDENTIFIER, CONFLICTING_IDENTIFIERS, INSUFFICIENT_CONTEXT or PROVISIONAL_MATCH. When several valid candidates remain the service returns all of them with reasons and never selects one. Economic-term and suspect-assignment matches are at most provisional.
- **Alternatives considered:** (a) Apply a default preference order. (b) Return the best-scored candidate. (c) Fail with an error.
- **Rationale:** Silent selection hides uncertainty (PRN-008). Explicit outcomes let consumers apply their own policy.
- **Consequences:** Consumers must handle multiple candidates. Optional selection policies, if ever added, must be explicit and caller-requested.
- **Related principles:** PRN-007, PRN-008. **Related concepts:** CON-040. **Model:** CE-031, LC-011.
- **Outstanding validation:** Whether consumers need caller-supplied tie-break policies; persistence of outcomes (AQ-014).

## ADR-015: Temporal identity resolution

- **Status:** Proposed
- **Context:** Identifiers change, are reassigned or corrected; consumers need answers as of a date and as known at a time.
- **Proposed decision:** Historical resolution is a temporal characteristic of a request, using business effective time and system knowledge time. It is not a separate outcome. Defaults are current time and current knowledge. Lifecycle policy is explicit; succession is reported, not followed automatically.
- **Alternatives considered:** (a) Current-only resolution. (b) A distinct HISTORICAL outcome. (c) Automatic redirection to successors.
- **Rationale:** Consistent with bitemporal architecture (ADR-006) and historical identity (PRN-011).
- **Consequences:** Requests carry temporal parameters; business-time granularity stays provisional until AQ-019 is resolved.
- **Related principles:** PRN-011, PRN-012, PRN-013. **Related concepts:** CON-045, CON-046, CON-048. **Model:** PAT-001, LC-015, LC-016.
- **Outstanding validation:** Date versus timestamp (AQ-019); lifecycle status semantics (AQ-009).

## ADR-016: Controlled identity merge and unmerge

- **Status:** Proposed
- **Context:** Duplicates and incorrect matches occur and must be fixable without losing history.
- **Proposed decision:** Merge and unmerge are recorded, reversible mastering events under stewardship. A retired identity remains resolvable and points to the survivor; unmerge restores prior links by a new event; derived data is re-derived from preserved assertions. Merge is distinct from corporate-action succession, which is an Instrument Relationship.
- **Alternatives considered:** (a) Delete the duplicate. (b) Overwrite identifiers in place. (c) Treat succession and merge uniformly.
- **Rationale:** Preserves audit history and as-known-then reconstruction (PRN-011, PRN-014).
- **Consequences:** An explicit merge event model is needed; it does not yet exist in the logical model (AQ-028).
- **Related principles:** PRN-003, PRN-011, PRN-013, PRN-014. **Related concepts:** CON-043, CON-051, CON-055. **Model:** CE-023, CE-026, LE-029, LE-040.
- **Outstanding validation:** Merge event entities; downstream propagation expectations.

## ADR-017: Identifier entitlement-aware publication

- **Status:** Proposed
- **Context:** Some identifier schemes may carry licensing or redistribution constraints. The terms are unverified.
- **Proposed decision:** Resolution and cross-reference return identifier values only if the caller is entitled; otherwise the matched identifier is reported with entitlementStatus VALUE_WITHHELD. Each scheme and assignment carries a usage restriction classification.
- **Alternatives considered:** (a) Return all values to all callers. (b) Exclude restricted schemes from resolution entirely.
- **Rationale:** Meets PRN-016 without making resolution depend on redistribution rights.
- **Consequences:** Entitlement policy is an external dependency; matching on a restricted identifier may itself disclose information (AQ-026).
- **Related principles:** PRN-016. **Related concepts:** CON-033, CON-035. **Model:** LA-007-05, LA-010-07, LA-006-05.
- **Outstanding validation:** Licence terms per scheme (AQ-010); entitlement model.

## ADR-018: Half-open temporal validity intervals

- **Status:** Proposed
- **Context:** Mixed inclusive and exclusive end conventions cause gaps, overlaps and boundary errors. The Phase 04 ticker history uses an inclusive-style end (GAP-T4).
- **Proposed decision:** Business and recorded validity are half-open `[from, to)`. An open end is the absence of a value, not a sentinel date. Inclusive source ends are converted only under explicit, recorded, source-specific rules.
- **Alternatives considered:** (a) Closed intervals. (b) Sentinel far-future end values. (c) Per-source conventions carried unchanged.
- **Rationale:** Adjacent records meet exactly; granularity changes do not alter semantics.
- **Consequences:** Ingestion needs conversion rules; consumers must use the same convention.
- **Related principles:** PRN-012, PRN-011. **Related concepts:** CON-047, CON-048. **Rules:** TMP-001, TMP-002, TMP-003. **Model:** PAT-001, LC-015.
- **Outstanding validation:** Source conventions per feed; consumer impact.

## ADR-019: Explicit business-time granularity

- **Status:** Proposed
- **Context:** Some business facts are dates and others are instants. Silent conversion changes meaning (AQ-019).
- **Proposed decision:** Every business-time fact and query declares DATE or TIMESTAMP granularity. Dates are not silently converted to UTC timestamps; a mismatch yields INSUFFICIENT_CONTEXT until an explicit mapping rule (calendar and time zone) exists.
- **Alternatives considered:** (a) Timestamps only. (b) Dates only. (c) Implicit conversion to UTC midnight.
- **Rationale:** Preserves the meaning of date-based facts and exposes missing context.
- **Consequences:** Models need granularity, time zone and calendar attributes (GAP-T4); the API keeps granularity provisional.
- **Related principles:** PRN-012. **Rules:** TMP-004. **Questions:** AQ-019, AQ-030.
- **Outstanding validation:** Which facts need intraday semantics; calendar and time zone sourcing.

## ADR-020: Historical reconstruction and knowledge-time queries

- **Status:** Proposed
- **Context:** Consumers must reproduce both what was effective and what the enterprise believed at a past time.
- **Proposed decision:** Queries accept a business time and a knowledge (recorded) time. Results echo both. The system clock is never an implicit input to expected or reproducible results; "current" means a caller-supplied time at latest knowledge.
- **Alternatives considered:** (a) Business-time only. (b) Separate current-state store. (c) Audit-log reconstruction.
- **Rationale:** Supports reproducibility, audit and correction analysis.
- **Consequences:** Storage and query cost; every consumer must understand two time axes.
- **Related principles:** PRN-012, PRN-014. **Rules:** TMP-005 to TMP-008, TMP-022. **Decisions:** ADR-006, ADR-015.
- **Outstanding validation:** Performance and retention; late-arriving data policy.

## ADR-021: Independent instrument and market representation lifecycles

- **Status:** Proposed
- **Context:** Delisting or trading suspension is sometimes treated as the end of an instrument.
- **Proposed decision:** Instrument, listing, trading line, identifier assignment and source identity mapping have separate lifecycle state models. Delisting does not terminate the instrument, and a state change on one does not imply a change on another unless evidenced.
- **Alternatives considered:** (a) One combined status. (b) Cascading termination rules.
- **Rationale:** Matches ADR-001 and ADR-009 separations of identity.
- **Consequences:** Cross-lifecycle consistency checks (TMP-016) are needed; code lists need extension (GAP-T3).
- **Related principles:** PRN-002, PRN-013. **Concepts:** CON-044 (Instrument Lifecycle), Listing, Trading Line. **Decisions:** ADR-001, ADR-009.
- **Outstanding validation:** State vocabulary per market and asset class (AQ-009).

## ADR-022: Evidence-driven corporate action identity decisions

- **Status:** Proposed
- **Context:** Corporate actions may preserve an instrument identity, create successors or have other effects, and industry rules vary and are unverified.
- **Proposed decision:** Event types carry typical impacts only. Whether an identity is preserved or a successor created is decided case by case on recorded evidence with stewardship review, and succession is distinct from merge.
- **Alternatives considered:** (a) Fixed event-to-outcome rules. (b) Always create successors. (c) Always preserve identity.
- **Rationale:** No event type has verified universal behaviour.
- **Consequences:** More stewardship effort; evidence types (EVD-01..06) must be captured.
- **Related principles:** PRN-013, PRN-014. **Decisions:** ADR-008, ADR-016. **Catalogue:** CAE-001..020.
- **Outstanding validation:** Allocation-authority and market rules (external).

## ADR-023: Non-destructive temporal corrections

- **Status:** Proposed
- **Context:** Retrospective corrections must fix present answers without losing what was previously believed.
- **Proposed decision:** Corrections, withdrawals and unmerges close the superseded record in recorded time and add replacement records. Records are never overwritten or physically deleted by correction.
- **Alternatives considered:** (a) In-place update with audit log. (b) Delete and reinsert.
- **Rationale:** Preserves reproducibility and provenance.
- **Consequences:** Storage growth; erasure obligations (if any) need separate handling.
- **Related principles:** PRN-012, PRN-014. **Rules:** TMP-009, TMP-018. **Decisions:** ADR-006, ADR-007, ADR-016.
- **Outstanding validation:** Legal retention and erasure requirements.
