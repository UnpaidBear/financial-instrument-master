# Business glossary

**Status: proposed enterprise vocabulary, pending validation.** Definitions are proposals for this case study, not established standards. Where an external standard uses a similar term, its meaning is not assumed to match; see [industry standards catalogue](../standards/industry-standards.md). All examples are synthetic.

Concept IDs (`CON-nnn`) are stable; they are never reused or renumbered. Definitions may be revised under a new version of this document.

## Identity boundaries (proposed)

Three layers are kept distinct:

| Layer | Concepts | Answers |
| --- | --- | --- |
| Instrument identity | Financial Instrument, Security, Share Class, Fund Share Class, Derivative Contract | What is the thing, with which economic rights? |
| Listing identity | Listing | Is the instrument admitted to a market/venue under that venue's rules? |
| Trading line identity | Trading Line | Where, and in which currency, is it quoted and traded? |

- A financial instrument is not defined by where it trades. Its identity does not change when it gains or loses a listing or trading line.
- A trading line need not correspond to a formal listing (for example, trading on a venue without issuer-approved admission). Whether and how such lines are represented is an open question.
- A listing may have several trading lines (e.g. different currencies or segments).
- Not every financial instrument is a security (e.g. a bilateral derivative contract). Not every security is exchange-listed.
- Identifiers at one layer must not be assumed to resolve to another layer (see CON-038).

## 1. Instrument concepts

| ID | Concept | Proposed definition | Semantic distinctions |
| --- | --- | --- | --- |
| CON-001 | Financial Instrument | A contract or claim with defined economic rights that can be held, traded or referenced for financial purposes. | Supertype in this vocabulary. Not all instruments are securities. Distinct from Listing and Trading Line. |
| CON-002 | Security | A financial instrument that is issued in a form capable of being transferred or traded as a class of fungible units. | Subtype of Financial Instrument. Legal and regulatory definitions of "security" vary by jurisdiction and are not adopted here (requires external verification). |
| CON-003 | Security Issue | A specific issuance event or tranche by which an issuer creates securities with defined terms. | Distinct from the Security (the resulting class) and from Issuer. Multiple issues may share terms yet differ in identity. |
| CON-004 | Issuer | An organisation that creates and is obligated under a security or other instrument. | Distinct from Fund manager, listing venue and Underlying Instrument reference entity. Issuer identity is separate from instrument identity. |
| CON-005 | Equity Instrument | A security representing an ownership interest in an issuer. | Subtype of Security. Rights are defined per Share Class. |
| CON-006 | Share Class | A category of equity of one issuer with a common set of Economic Rights. | Distinct from Fund Share Class and from Listing. Two classes of the same issuer are different instruments. |
| CON-007 | Debt Instrument | A security representing a repayment obligation of an issuer, with terms such as principal, coupon and maturity. | Subtype of Security. Distinct per Security Issue where terms differ. |
| CON-008 | Fund | A pooled investment vehicle that issues interests to investors. | Distinct from its share classes and from its manager. A fund may be a legal entity or a contractual arrangement; the distinction is unresolved. |
| CON-009 | Fund Share Class | A category of fund interest with common rights, fees or currency denomination. | Distinct from Equity Share Class. Classes of one Fund share a portfolio but differ in rights or cost. |
| CON-010 | Derivative | A financial instrument whose value depends on one or more Underlying Instruments or reference variables. | Umbrella for Derivative Product and Derivative Contract. |
| CON-011 | Derivative Product | A standardised definition of a derivative type or template, from which contracts are created. | Distinct from Derivative Contract: a product is a template; a contract is a specific instance. Mapping to UPI is unverified. |
| CON-012 | Derivative Contract | A specific derivative with defined terms (e.g. strike, expiry) between parties or as a standardised series. | May or may not be a Security. May or may not be listed. |
| CON-013 | Depositary Receipt | An instrument representing ownership of underlying securities held by a custodian or depositary. | Distinct instrument from the Underlying Instrument; has its own identity and rights. Relationship to underlying is explicit. |
| CON-014 | Underlying Instrument | An instrument or variable that another instrument references for value or delivery. | A role, not a type. Same instrument can be underlying for several others. |
| CON-015 | Fungibility | The degree to which units are interchangeable without distinction. | Applies at instrument level; identical economic rights are a necessary but possibly insufficient condition. Unresolved: effect of settlement or tax differences. |
| CON-016 | Economic Rights | The entitlements attached to an instrument (e.g. dividends, voting, redemption, coupon). | Differing economic rights imply distinct instruments. Distinct from legal form and from regulatory or investment classification. |

## 2. Market concepts

| ID | Concept | Proposed definition | Semantic distinctions |
| --- | --- | --- | --- |
| CON-017 | Exchange | An organisation operating one or more markets for trading instruments. | Organisation-level concept. Distinct from Trading Venue and Market Segment. |
| CON-018 | Trading Venue | A facility or system where trading in instruments takes place. | Includes, but is not limited to, exchanges. Regulatory categories are not adopted here. |
| CON-019 | Market Segment | A defined subdivision of a venue (e.g. by instrument type, rules or trading mechanism). | Distinct from the venue; may carry its own Segment MIC. |
| CON-020 | Listing | The admission of an instrument to a trading venue or market under that venue's rules. | Identity of the admission, not of the instrument. Not every Trading Line requires a Listing. |
| CON-021 | Trading Line | A tradable, quotable representation of an instrument at a venue/segment in a trading currency. | Distinct from Listing. Several lines may exist per listing and per instrument. Granularity most commonly needed for prices and orders. |
| CON-022 | Operating MIC | An identifier for the entity operating a venue, as distinguished from its segments. | Usage of ISO 10383 terminology requires verification. Identifies an operator, not an instrument. |
| CON-023 | Segment MIC | An identifier for a market segment of an operating venue. | Related to an Operating MIC; not a venue-independent identifier. |
| CON-024 | Trading Currency | The currency in which a Trading Line is quoted and traded. | May differ from Denomination and Settlement Currency. A currency change produces a distinct Trading Line, not a distinct instrument. |
| CON-025 | Denomination Currency | The currency in which an instrument's nominal value or rights are expressed. | Property of instrument terms. May differ from Trading Currency. |
| CON-026 | Settlement Currency | The currency in which a transaction or obligation is settled. | May differ from both Denomination and Trading Currency. |
| CON-027 | Country of Issue | The country under whose jurisdiction or in whose market the instrument was issued. | Not the same as Issuer Domicile or Market Country. Definition varies by source. |
| CON-028 | Issuer Domicile | The country of legal incorporation or principal registration of the issuer. | Attribute of the Issuer, not the instrument. |
| CON-029 | Market Country | The country in which a venue or market operates. | Attribute of the venue or segment; may differ from Country of Issue. |
| CON-030 | Country of Risk | The country regarded as bearing the principal economic risk of the instrument. | Derived or assigned by methodology; methodology must be recorded. Not an identity attribute. |

## 3. Identity concepts

| ID | Concept | Proposed definition | Semantic distinctions |
| --- | --- | --- | --- |
| CON-031 | Enterprise Instrument Identity | A persistent enterprise-assigned identity for a distinct financial instrument, independent of any source or external identifier. | Not an external Identifier. Does not change when identifiers, listings or sources change. |
| CON-032 | Identifier | A value assigned under a scheme that is intended to refer to a target. | Value alone is insufficient; scheme, namespace and target granularity are required for meaning. |
| CON-033 | Identifier Scheme | A defined system for constructing and assigning identifiers, with rules and an allocation authority. | May be a standard or proprietary. Standard or scheme membership does not imply uniqueness beyond its own rules. |
| CON-034 | Identifier Namespace | The context within which identifier values are unique under a scheme. | A scheme may have one or several namespaces (e.g. by issuer, source or jurisdiction). Unresolved for each scheme. |
| CON-035 | Identifier Assignment | The association of an identifier value with a target, with validity and source. | First-class concept. Assignments can be reassigned, withdrawn or conflict. |
| CON-036 | Allocation Authority | The body responsible for assigning identifiers under a scheme. | Distinct from the data vendor distributing them. |
| CON-037 | Identification Pattern | A single identifier or combination of attributes used to identify a target (e.g. identifier plus venue plus currency). | Uniqueness of a composite pattern is never assumed. Must state namespace, target and context/time. |
| CON-038 | Resolution Target | The kind and granularity of thing an identifier or pattern resolves to (instrument, share class, listing, trading line, etc.). | Must be explicit. An identifier may resolve to different targets in different schemes. |
| CON-039 | Identity Resolution | The process of determining the Enterprise Instrument Identity, and resolution target, for a presented identifier or pattern in context and at a time. | May return one, many or no result. Distinct from Match and Merge. |
| CON-040 | Ambiguous Identity | A condition where an identification pattern resolves to more than one plausible target, or conflicting sources disagree. | A modelled outcome, not an error to be suppressed. |
| CON-041 | Source Instrument Identity | The identity of an instrument as asserted by a particular source, in the source's own terms. | Input evidence to resolution. Not equal to Enterprise Instrument Identity. |

## 4. Lifecycle and temporal concepts

| ID | Concept | Proposed definition | Semantic distinctions |
| --- | --- | --- | --- |
| CON-042 | Corporate Action | An event initiated by an issuer or authority that affects an instrument or holders (e.g. split, merger, conversion). | Not all corporate actions create a successor identity; the criteria are unresolved. |
| CON-043 | Instrument Succession | An explicit relationship in which one instrument replaces or continues another. | Relationship between two identities, not an update to one. Cardinality (1:1, 1:n, n:1) must be representable. |
| CON-044 | Instrument Lifecycle | The sequence of states an instrument passes through from creation to termination. | State model is unresolved. Distinct from Listing and Trading Line status. |
| CON-045 | Business Effective Date | The date or time from which a fact is true in the real world. | Distinct from System Recorded Timestamp. |
| CON-046 | System Recorded Timestamp | The time at which the enterprise recorded a fact. | Not a business event time. Supports reconstruction of what was known. |
| CON-047 | Validity Period | The interval during which a fact, assignment or relationship holds. | Can be expressed on business time, system time or both. |
| CON-048 | Bitemporal History | A record of facts across both business effective time and system recorded time. | Enables corrections without erasing prior knowledge. |

## 5. Mastering and governance concepts

| ID | Concept | Proposed definition | Semantic distinctions |
| --- | --- | --- | --- |
| CON-049 | Source Assertion | A statement about an instrument or identifier made by a source, retained as received. | Evidence, not truth. Distinct from the mastered value. |
| CON-050 | Golden Record | The mastered representation of an entity derived from source assertions under governed rules. | Derived, not original. Must remain traceable to assertions. |
| CON-051 | Match and Merge | Determining that assertions refer to the same entity and combining them. | Merge must be reversible or auditable; distinct from Identity Resolution of a presented identifier. |
| CON-052 | Survivorship | Rules selecting which asserted value becomes the mastered value. | Operates per attribute. Distinct from Attribute Authority (the source preference input). |
| CON-053 | Attribute Authority | The source or party deemed most authoritative for a particular attribute. | Defined per attribute, not per source overall. May vary by time or context. |
| CON-054 | Provenance | The origin and history of a datum: source, retrieval, transformation and decision. | Applies to assertions and mastered values. |
| CON-055 | Data Stewardship | Accountable human oversight of data definitions, quality and exception handling. | Governs ambiguity, conflicts and survivorship overrides. |
