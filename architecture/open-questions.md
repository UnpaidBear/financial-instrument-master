# Open questions register

Unresolved questions from [scope.md](scope.md), Phase 02 and Phase 03 modelling. All have status **Open** unless stated. Related decisions are in the [decision register](../decisions/decision-register.md). Entity IDs refer to the [conceptual](../models/conceptual/conceptual-model.json) (CE/CR/CC) and [logical](../models/logical/logical-model.json) (LE/LA/LC) models. Nothing here asserts an answer; evidence requirements marked "external" need verification against authoritative sources.

## Identity, fungibility and granularity

### AQ-001 Trading lines without formal listing
- **Issue:** How is a trading line without issuer-approved or formal admission represented and distinguished from a listed one?
- **Why it matters:** Determines whether Listing is optional for resolution, reporting and venue attribution.
- **Alternatives:** (a) Optional listing link only (current). (b) Listing-basis attribute on Trading Line. (c) Distinct admission-type entity.
- **Evidence required:** Synthetic scenarios from venue rules (external); steward input.
- **Affected:** CE-017, CE-018, CR-015, LE-038, LE-039, LA-039-05.
- **Decisions:** ADR-001, ADR-009. **Status:** Open.

### AQ-002 Corporate actions that create a successor identity
- **Issue:** Which corporate action types create a new instrument identity rather than change attributes of one?
- **Why it matters:** Wrong choice breaks historical identity or fragments continuity.
- **Alternatives:** (a) Rule per action type. (b) Test on changed economic rights. (c) Steward decision with guidance.
- **Evidence required:** Worked synthetic cases per action type; economic rights comparison.
- **Affected:** CE-023, CE-026, LE-029, LE-030, LE-031.
- **Decisions:** ADR-002, ADR-008. **Status:** Open.

### AQ-003 Fund structure and identity
- **Issue:** Is a fund a legal entity, a contractual arrangement or both, and which identity (fund, sub-fund, share class) is the investable unit?
- **Why it matters:** Governs the Fund, Party link and umbrella or sub-fund structures.
- **Alternatives:** (a) Fund as party. (b) Fund as separate entity optionally linked to a party (current). (c) Add umbrella and sub-fund hierarchy.
- **Evidence required:** Synthetic fund structures; jurisdictional comparison (external).
- **Affected:** CE-014, CE-005, CE-010, CR-005, LE-016, LE-017, LA-016-04.
- **Decisions:** ADR-002. **Status:** Open.

### AQ-004 Fungibility criteria
- **Issue:** What conditions make units fungible when economic rights match but settlement, tax or identifier treatment differ?
- **Why it matters:** Decides when two assertions describe the same instrument versus different ones.
- **Alternatives:** (a) Identical economic rights only. (b) Rights plus settlement and tax. (c) Context-specific fungibility.
- **Evidence required:** Defined rights comparison method; synthetic edge cases.
- **Affected:** CE-001, CE-009, CE-010, LE-013, LE-014, LE-017.
- **Decisions:** ADR-002. **Status:** Open.

### AQ-005 Identifier namespaces per scheme
- **Issue:** What is the namespace of each identifier scheme (global, issuer, venue, source or jurisdiction)?
- **Why it matters:** Uniqueness and resolution depend on the namespace.
- **Alternatives:** (a) One namespace per scheme. (b) Namespaces by authority or market. (c) Per-source namespaces.
- **Evidence required:** Publisher documentation (external) for each scheme.
- **Affected:** CE-019, CE-021, LE-007, LE-009, LA-009-07.
- **Decisions:** ADR-003, ADR-004. **Status:** Open.
- **Phase 04 note:** [identifier-schemes.json](../identity/identifier-schemes.json) proposes one namespace per scheme variant, per-venue ticker namespaces and per-source namespaces (all unverified). GAP-02: one target kind per namespace is insufficient for multi-level schemes. No evidence yet to close.

### AQ-006 Resolution target of each scheme
- **Issue:** At what granularity does each scheme (including each FIGI variant, SEDOL, CUSIP, ticker) resolve?
- **Why it matters:** Mis-targeting links instrument-level data to market-level identifiers.
- **Alternatives:** (a) One declared target per namespace. (b) Target varies with context.
- **Evidence required:** Publisher documentation (external).
- **Affected:** CE-021, CE-031, LA-009-06, LA-011-04, LC-014.
- **Decisions:** ADR-004. **Status:** Open.
- **Phase 04 note:** Provisional targets assigned in the scheme catalogue; scenarios SCN-010, SCN-025 to SCN-027 illustrate level differences using placeholders only. Publisher documentation is still required.

### AQ-007 MIC granularity
- **Issue:** How do operating and segment MICs map to exchanges, venues and segments, and is the mapping one-to-many or many-to-many?
- **Why it matters:** The model assumes no universal one-to-one mapping between MIC and exchange.
- **Alternatives:** (a) MIC as assignments only (current). (b) Explicit operator and segment relationship entities. (c) Venue hierarchy.
- **Evidence required:** ISO 10383 documentation (external); synthetic venue cases.
- **Affected:** CE-015, CE-016, CE-020, CC-010, LE-035, LE-037, LC-028.
- **Decisions:** ADR-001, ADR-003. **Status:** Open.

### AQ-008 Country of risk methodology
- **Issue:** How are methodology, precedence, update frequency and multiple assessments governed?
- **Why it matters:** Country of risk is a methodological assessment, not an intrinsic attribute.
- **Alternatives:** (a) One current assessment per methodology. (b) Multiple concurrent assessments with precedence.
- **Evidence required:** Documented methodologies; consumer needs.
- **Affected:** CR-024, CC-012, LE-027, LE-028, LC-022.
- **Decisions:** ADR-007. **Status:** Open.

### AQ-009 Lifecycle semantics
- **Issue:** What lifecycle states apply to instruments, listings and trading lines, and who owns transitions?
- **Why it matters:** The provisional status list is not validated and affects resolution and reporting.
- **Alternatives:** (a) One shared state model. (b) Separate models per entity. (c) Derive from events.
- **Evidence required:** State and transition scenarios; steward agreement.
- **Affected:** CE-001, CE-017, CE-018, LA-013-04, LA-038-05, LA-039-07, CL-12.
- **Decisions:** ADR-006, ADR-008. **Status:** Open.
- **Phase 05 note:** [corporate-action-impact.json](../lifecycle/corporate-action-impact.json) proposes separate state models for instruments, listings, trading lines, identifier assignments and source identity mappings, with distinct terminal states (MATURED, EXPIRED, REDEEMED, SUPERSEDED, CANCELLED, RETIRED) and a termination reason, plus ADR-021. These extend CL-12 and CL-08 and remain unvalidated; no evidence yet to close.

### AQ-010 Standards versions, licensing and redistribution
- **Issue:** Which versions, licence terms and redistribution rights apply to each standard and identifier scheme?
- **Why it matters:** Governs what identifiers may be stored, exposed and redistributed.
- **Alternatives:** (a) Per-scheme usage classification (current placeholder). (b) Per-consumer entitlement model.
- **Evidence required:** Publisher terms (external); legal review.
- **Affected:** CE-019, CE-020, CE-028, LA-006-05, LA-007-05, LA-010-07.
- **Decisions:** ADR-003. **Status:** Open.

## Modelling questions arising in Phase 03

### AQ-011 Derivative product and contract identity
- **Issue:** Where is the product-contract boundary for standardised series, and how does it align to any product identifier?
- **Why it matters:** Governs identity of listed series versus bilateral contracts.
- **Alternatives:** (a) Product as template only (current). (b) Series entity between product and contract.
- **Evidence required:** ISO 4914 documentation (external); synthetic derivative cases.
- **Affected:** CE-006, CE-007, CE-008, CC-009, LE-018, LE-019, LC-025.
- **Decisions:** ADR-002, ADR-005. **Status:** Open.

### AQ-012 Share class as specialisation versus separate concept
- **Issue:** Is Share Class a specialisation of Equity Instrument or a separate rights-defining concept referenced by it?
- **Why it matters:** Affects identity and multiple-listing semantics.
- **Alternatives:** (a) Specialisation (current). (b) Separate Share Class entity referenced by equity.
- **Evidence required:** Synthetic multi-class issuer cases.
- **Affected:** CE-003, CE-009, CG-003, LE-014.
- **Decisions:** ADR-005. **Status:** Open.

### AQ-013 Security Issue
- **Issue:** Should Security Issue (CON-003) be modelled, and how does it relate to Security and Debt Instrument?
- **Why it matters:** Debt tranches and issues may share terms yet need distinct identity.
- **Alternatives:** (a) Deferred (current). (b) Entity between Issuer and Security.
- **Evidence required:** Synthetic issuance cases.
- **Affected:** CE-002, CE-004, CE-012.
- **Decisions:** ADR-002. **Status:** Open.

### AQ-014 Persistence of identity resolution outcomes
- **Issue:** Should resolution cases and candidate sets be persisted for ambiguity management?
- **Why it matters:** Ambiguity is a first-class outcome (PRN-008) but is not yet modelled.
- **Alternatives:** (a) Not persisted. (b) Case and candidate entities. (c) Event log only.
- **Evidence required:** Steward workflow needs.
- **Affected:** CE-031, CE-020, LE-010, LE-011.
- **Decisions:** ADR-004. **Status:** Open.

### AQ-015 Hybrid instruments and economic rights modelling
- **Issue:** How are instruments spanning kinds (for example convertibles) and distinct economic rights represented?
- **Why it matters:** Single-valued logical subtype may be too restrictive; rights are only partly modelled.
- **Alternatives:** (a) Primary subtype plus relationships. (b) Multiple subtype memberships. (c) Rights entity.
- **Evidence required:** Synthetic hybrid cases.
- **Affected:** CG-001, CG-002, LG-001, LA-013-03.
- **Decisions:** ADR-005. **Status:** Open.

### AQ-016 Depositary receipt underlying multiplicity
- **Issue:** Can a receipt represent several underlying instruments or time-varying ratios?
- **Why it matters:** Relationship cardinality and ratio placement.
- **Alternatives:** (a) One relationship per underlying with ratio. (b) Ratio on receipt only.
- **Evidence required:** Synthetic receipt cases.
- **Affected:** CE-011, CE-023, LE-024, LA-024-04, LA-029-06, LC-018.
- **Decisions:** ADR-008. **Status:** Open.

### AQ-017 Succession cardinality
- **Issue:** How are one-to-many, many-to-one and many-to-many successions represented and bounded?
- **Why it matters:** Mergers and splits.
- **Alternatives:** (a) Several relationship instances (current). (b) Grouping entity per event.
- **Evidence required:** Synthetic merger and split cases.
- **Affected:** CE-023, LE-029, LE-031.
- **Decisions:** ADR-008. **Status:** Open.

### AQ-018 Fund interests and security status
- **Issue:** When is a fund interest also a security, given jurisdictional variation?
- **Why it matters:** Governs overlap between Security and Fund Interest.
- **Alternatives:** (a) Overlap via security indicator (current). (b) Separate subtype entries.
- **Evidence required:** Jurisdictional definitions (external).
- **Affected:** CE-002, CE-005, CG-001, LA-013-07.
- **Decisions:** ADR-005. **Status:** Open.

### AQ-019 Business time granularity
- **Issue:** Is business validity date-based, timestamp-based or both, and what time zone convention applies?
- **Why it matters:** Corporate actions and intraday events.
- **Alternatives:** (a) Dates (current). (b) Timestamps. (c) Entity-specific.
- **Evidence required:** Use-case review.
- **Affected:** PAT-001, LC-015, LC-016.
- **Decisions:** ADR-006. **Status:** Open.
- **Phase 05 note:** [temporal-rules.json](../temporal/temporal-rules.json) proposes explicit granularity per fact, no silent date-to-timestamp conversion (TMP-004) and ADR-019. Scenarios TSC-020 and TSC-021 show the consequences. Market calendar and time zone mapping remain undecided; no evidence yet to close.

### AQ-020 Polymorphic reference integrity
- **Issue:** How is referential integrity assured for identifier assignment targets, assertion subjects and provenance targets?
- **Why it matters:** These cannot use ordinary foreign keys.
- **Alternatives:** (a) Rule-based constraint (current). (b) Per-target assignment entities.
- **Evidence required:** Review with implementation options, later.
- **Affected:** LE-010, LE-040, LE-041, LC-013.
- **Decisions:** ADR-003, ADR-007. **Status:** Open.

### AQ-021 Multi-currency coupons
- **Issue:** How are dual-currency or multi-currency coupon structures represented?
- **Why it matters:** Single coupon currency may be insufficient.
- **Alternatives:** (a) Coupon schedule entity. (b) Role entity like settlement currency.
- **Evidence required:** Synthetic debt cases.
- **Affected:** CR-019, LE-015, LA-015-06.
- **Decisions:** ADR-005. **Status:** Open.

### AQ-022 Source assertion subject coverage
- **Issue:** Which entity kinds may be asserted about and how are unresolved subjects handled?
- **Why it matters:** Conceptual model covers five subject kinds; others are deferred.
- **Alternatives:** (a) Extend subject relationships. (b) Generic subject reference.
- **Evidence required:** Source inventory (synthetic).
- **Affected:** CE-027, CR-044 to CR-048, CC-004, LE-040.
- **Decisions:** ADR-007. **Status:** Open.

### AQ-023 Identifier reassignment and reuse
- **Issue:** How are identifiers that are reused, reassigned or withdrawn represented over time?
- **Why it matters:** The same value may identify different targets at different times.
- **Alternatives:** (a) Status plus validity on assignments (current). (b) Separate reassignment event.
- **Evidence required:** Allocation rules from allocation authorities (external).
- **Affected:** CE-020, LE-010, LA-010-06, LC-010.
- **Decisions:** ADR-003, ADR-006. **Status:** Open.
- **Phase 05 note:** Rules TMP-012, TMP-013 and TMP-015 and scenarios TSC-006 and TSC-007 illustrate retirement and reuse with disjoint validity using synthetic data. Allocation-authority behaviour is still unverified; no evidence yet to close.

### AQ-024 Multiple concurrent classifications
- **Issue:** May an instrument hold several values in one scheme, and how is precedence determined?
- **Why it matters:** Classification schemes may permit multiple values.
- **Alternatives:** (a) One current value per scheme. (b) Multiple with primary flag.
- **Evidence required:** Scheme rules (external).
- **Affected:** CE-024, LE-034, LC-016.
- **Decisions:** ADR-005. **Status:** Open.

## Questions arising in Phase 04

### AQ-025 Market-country grouping of listings
- **Issue:** Some identifiers (composite FIGI is described this way) denote a grouping of market representations within a market country. The model has no such entity (GAP-01).
- **Why it matters:** Without it such identifiers resolve only provisionally.
- **Alternatives:** (a) Add a grouping entity. (b) Map to Listing provisionally (current). (c) Do not support such identifiers.
- **Evidence required:** Publisher documentation (external); consumer use cases.
- **Affected:** CE-017, CE-031, LE-038, LE-011.
- **Decisions:** ADR-004, ADR-013. **Status:** Open.

### AQ-026 Information disclosure through matching on restricted identifiers
- **Issue:** A match on a restricted identifier may reveal that an identity exists or its other identifiers even if values are withheld.
- **Why it matters:** Entitlement-aware publication may be insufficient on its own.
- **Alternatives:** (a) Withhold values only (current). (b) Require entitlement to use the identifier as an input. (c) Both.
- **Evidence required:** Licence terms (external); legal review.
- **Affected:** CE-019, CE-020, LE-007, LE-010, LA-010-07.
- **Decisions:** ADR-017. **Status:** Open.

### AQ-027 Governance of probabilistic matching
- **Issue:** Whether probabilistic matching is needed and under what thresholds, evidence and oversight.
- **Why it matters:** Wrong automated links damage identity history.
- **Alternatives:** (a) Not used. (b) Suggestion only, steward confirmed. (c) Automated above a threshold.
- **Evidence required:** Match quality measurements on synthetic or approved data.
- **Affected:** CE-027, CE-031, LE-040.
- **Decisions:** ADR-012, ADR-016. **Status:** Open.

### AQ-028 Merge and unmerge event model
- **Issue:** The logical model has no explicit entities for identity merge, unmerge or redirect events.
- **Why it matters:** ADR-016 depends on reversible, auditable merges.
- **Alternatives:** (a) Merge event entity with member links. (b) Reuse Instrument Relationship with a MERGED_INTO type. (c) Separate identity-lineage entity.
- **Evidence required:** Worked merge and unmerge cases; steward workflow review.
- **Affected:** CE-001, CE-023, LE-013, LE-029, LE-040.
- **Decisions:** ADR-016, ADR-008. **Status:** Open.
- **Phase 05 note:** Proposed merge and unmerge event semantics are in [instrument-lifecycle.md](../lifecycle/instrument-lifecycle.md) and rules TMP-017 and TMP-018; scenarios TSC-016 and TSC-017 exercise them. No event entity exists in the models (GAP-T2); no evidence yet to close.

### AQ-029 Scheme catalogue coverage beyond the standards catalogue
- **Issue:** WKN and VALOR appear in the scheme catalogue but have no STD entry; the catalogue's claims on all schemes are unverified.
- **Why it matters:** Unverified rules could be mistaken for facts in validation and matching.
- **Alternatives:** (a) Add STD entries in a later phase. (b) Remove unverified schemes. (c) Keep with explicit REQUIRES_VERIFICATION.
- **Evidence required:** Authoritative scheme documentation (external).
- **Affected:** CE-019, LE-007, LE-008.
- **Decisions:** ADR-013. **Status:** Open.

## Questions arising in Phase 05

### AQ-030 Calendar and time zone mapping for date versus timestamp facts
- **Issue:** How are date-granularity business facts compared with timestamp-granularity queries, and which calendar and time zone apply per market or fact?
- **Why it matters:** Silent conversion changes meaning; without a rule such queries return INSUFFICIENT_CONTEXT.
- **Alternatives:** (a) Market-local calendar per MIC. (b) Fixed enterprise time zone. (c) Per-fact declared zone.
- **Evidence required:** Consumer use cases; market calendar sources (external).
- **Affected:** PAT-001, LA-010-01.
- **Decisions:** ADR-019. **Status:** Open.

### AQ-031 Source observation, publication and ingestion time modelling
- **Issue:** Where are source observation, publication and ingestion times held, given that the canonical models only hold business and recorded periods (GAP-T1)?
- **Why it matters:** Late-arrival analysis and source-quality evidence need them without confusing them with business or recorded time.
- **Alternatives:** (a) Attributes on source assertions. (b) Separate ingestion event entity. (c) Provenance record only.
- **Evidence required:** Audit and reproducibility requirements.
- **Affected:** CE-026, CE-027, LE-038, LE-039.
- **Decisions:** ADR-007, ADR-020. **Status:** Open.

### AQ-032 Lifecycle state vocabulary and termination reason
- **Issue:** Are the proposed state sets (for example MATURED, EXPIRED, REDEEMED, SUPERSEDED, RETIRED) and a termination reason sufficient and distinguishable across asset classes (GAP-T3, GAP-T5)?
- **Why it matters:** Wrong state semantics could mislead resolution of retired or superseded identities.
- **Alternatives:** (a) Extend CL-08 and CL-12. (b) Separate reason code list. (c) Lifecycle transition entity.
- **Evidence required:** Asset-class review; market and regulatory definitions (external).
- **Affected:** CL-08, CL-12, LE-041.
- **Decisions:** ADR-021, ADR-022. **Status:** Open.