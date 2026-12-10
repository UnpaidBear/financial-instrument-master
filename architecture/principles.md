# Architectural principles

**Status: proposed architecture principles, pending validation.** They are not established standards. Principle IDs (`PRN-nnn`) are stable. Concept references (`CON-nnn`) point to the [business glossary](../glossary/business-glossary.md).

## PRN-001 Semantic modelling before implementation
- **Statement:** Conceptual and semantic models are developed and agreed before logical or physical design.
- **Rationale:** Identity and classification disputes are semantic; premature schemas fix ambiguous meaning.
- **Implications:** Glossary precedes models; implementation artefacts must trace to concepts.

## PRN-002 Separation of instrument identity from market representation
- **Statement:** Instrument identity is distinct from listing and trading line identity (CON-001, CON-020, CON-021).
- **Rationale:** An instrument's identity should not change when venues, currencies or listings change.
- **Implications:** Separate entities and identities per layer; trading lines may exist without formal listings; not every instrument is a security.

## PRN-003 Persistent enterprise identities
- **Statement:** Each distinct instrument has a persistent Enterprise Instrument Identity independent of external identifiers (CON-031).
- **Rationale:** External identifiers change, are reassigned or are licensed.
- **Implications:** External identifiers are attributes via assignments, never the primary key of meaning. Identity creation and retirement are governed.

## PRN-004 Identifier schemes and assignments as first-class concepts
- **Statement:** Schemes, namespaces and assignments are modelled explicitly (CON-032 to CON-036).
- **Rationale:** A value is meaningless without scheme, namespace, authority and validity.
- **Implications:** Assignments carry scheme, target, source and temporal validity; reassignment and withdrawal are representable.

## PRN-005 Explicit resolution target granularity
- **Statement:** Every identifier and pattern declares its resolution target (CON-038).
- **Rationale:** The same identifier type may point to instrument, listing or trading line depending on scheme.
- **Implications:** Resolution results state target level; cross-level resolution is an explicit mapping.

## PRN-006 Support for multiple identification patterns
- **Statement:** The architecture supports several identification patterns, simple and composite (CON-037).
- **Rationale:** Consumers present differing identifiers and contexts.
- **Implications:** Patterns are declared and versioned, not hard-coded.

## PRN-007 No assumed uniqueness of composite identification patterns
- **Statement:** Uniqueness of a pattern is never assumed; it is specified by namespace, target, context and time.
- **Rationale:** Combinations such as identifier plus country plus currency, or plus MIC, may be non-unique or change over time.
- **Implications:** Uniqueness is a testable, evidenced claim per pattern; resolution may return multiple or no results.

## PRN-008 Explicit handling of ambiguous and conflicting identification
- **Statement:** Ambiguity and conflict are first-class outcomes (CON-040).
- **Rationale:** Silent selection hides risk.
- **Implications:** Resolution outcomes include ambiguous states; stewardship workflows handle them.

## PRN-009 Separation of legal, economic, regulatory and investment classifications
- **Statement:** Classification perspectives are modelled separately and not collapsed into one hierarchy.
- **Rationale:** They serve different purposes and are governed by different bodies.
- **Implications:** Multiple schemes may classify one instrument; each classification records its scheme and version.

## PRN-010 Asset-specific subtyping where justified
- **Statement:** Subtypes (equity, debt, fund, derivative) are introduced only where attributes or rules differ materially.
- **Rationale:** Avoids both a generic attribute bag and unjustified type proliferation.
- **Implications:** Each subtype needs recorded justification and a common core.

## PRN-011 Preservation of historical identity
- **Statement:** Identities and their relationships are never overwritten or deleted when facts change.
- **Rationale:** Past positions, reports and audits refer to historical identity.
- **Implications:** Retire rather than delete; keep historical assignments.

## PRN-012 Separation of business effective time and system recorded time
- **Statement:** Both time dimensions are represented independently (CON-045, CON-046, CON-048).
- **Rationale:** Corrections and late-arriving facts require knowing both when true and when known.
- **Implications:** Facts support point-in-time and as-known-at queries.

## PRN-013 Explicit instrument succession relationships
- **Statement:** Replacement and continuation are modelled as relationships between identities (CON-043).
- **Rationale:** Corporate actions may create, end or transform instruments.
- **Implications:** Succession supports one-to-many and many-to-one; criteria for new identity are governed decisions.

## PRN-014 Preservation of source assertions and provenance
- **Statement:** Source assertions are retained as received with provenance (CON-049, CON-054).
- **Rationale:** Mastered values must be explainable and reproducible.
- **Implications:** Golden records derive from, and link to, assertions; merges are auditable.

## PRN-015 Attribute-level source authority
- **Statement:** Authority and survivorship are defined per attribute (CON-052, CON-053).
- **Rationale:** No source is best for all attributes.
- **Implications:** Authority rules are explicit, versioned and time-aware.

## PRN-016 Identifier licensing and redistribution controls
- **Statement:** Licensing and redistribution constraints are modelled with identifiers and data products.
- **Rationale:** Some identifiers or associated data may be subject to terms that restrict use (specific terms require external verification).
- **Implications:** Identifier assignments carry a rights/usage tag; consumption contracts enforce it.

## PRN-017 Technology-neutral semantic architecture
- **Statement:** Semantic architecture makes no technology selection until justified by decision.
- **Rationale:** Meaning should outlive tooling.
- **Implications:** Technology choices are recorded as later architecture decisions.

## PRN-018 Model-as-code and end-to-end traceability
- **Statement:** Models and architecture are version-controlled source with traceability from concepts to principles, models, decisions, contracts and tests.
- **Rationale:** Enables review, change history and consistency checks.
- **Implications:** Stable IDs are referenced across artefacts; changes are reviewable.
