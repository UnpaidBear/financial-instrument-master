# Industry standards catalogue

**Status: investigation catalogue, not a compliance claim.** This catalogue gives a general orientation to each item. It does not reproduce normative clauses, licence terms or editions. Anything marked **[VERIFY]** requires confirmation against the authoritative publisher or allocating body before reliance. Inclusion does not assert conformance. Applicability, version and licensing are unassessed.

## Categories

| Category | Meaning | Members |
| --- | --- | --- |
| Identification standard | Standardised scheme for identifying a target | ISO 6166, ISO 10383, ISO 17442, ISO 4914, ISO 4217, ISO 3166 (code lists), ISO 18774 (short name) |
| Classification standard | Standardised attribute taxonomy | ISO 10962 |
| Semantic model / messaging standard | Business or semantic model, or message definitions | ISO 20022 Business Model, ISO 20022 securities reference data messages, FIBO |
| Open or proprietary identification scheme | Maintained by an industry body or vendor | SEDOL, CUSIP, CINS, FIGI, Composite FIGI, Share Class FIGI, RIC, tickers |
| Guideline | Allocation practice | ANNA ISIN allocation guidelines |

Category placement is a proposed reading. **[VERIFY]** whether a given item is formally a standard, open specification or proprietary.

## Catalogue

### STD-001 ISO 20022 Business Model
- **Purpose:** Financial industry model and methodology for developing messages. **[VERIFY]**
- **Identification scope:** None as such; defines business concepts and components.
- **Architectural relevance:** Reference for concept alignment and message contracts.
- **Limitations:** Not an identification scheme. Alignment of this vocabulary to it is unassessed.

### STD-002 ISO 20022 securities reference data messages
- **Purpose:** Messages for exchanging securities reference data. **[VERIFY]** which message sets and versions exist and apply.
- **Identification scope:** Carries identifiers from other schemes.
- **Architectural relevance:** Possible shape for data-product contracts.
- **Limitations:** Fit with this architecture's identity model is undetermined.

### STD-003 ISO 6166 — ISIN
- **Purpose:** International securities identification numbering. **[VERIFY]**
- **Identification scope:** Typically security or issue-level; not venue or trading line. **[VERIFY]**
- **Architectural relevance:** Common external identifier; a candidate for assignments at instrument level.
- **Limitations:** Not itself identifying a listing or currency; combined patterns are not assumed unique. Licensing of associated data **[VERIFY]**.

### STD-004 ISO 10383 — MIC
- **Purpose:** Codes for markets and venues. **[VERIFY]**
- **Identification scope:** Venue (operating and segment levels), not instruments.
- **Architectural relevance:** Context for listings and trading lines.
- **Limitations:** Operating versus segment semantics **[VERIFY]**.

### STD-005 ISO 10962 — CFI
- **Purpose:** Classification of financial instruments by attributes. **[VERIFY]**
- **Identification scope:** None; classifies.
- **Architectural relevance:** One classification scheme among several (PRN-009).
- **Limitations:** Does not identify; version differences **[VERIFY]**.

### STD-006 ISO 18774 — FISN
- **Purpose:** Short name format for financial instruments. **[VERIFY]**
- **Identification scope:** Descriptive name, not a unique identifier.
- **Architectural relevance:** Display and supporting attribute.
- **Limitations:** Not assumed unique.

### STD-007 ISO 17442 — LEI
- **Purpose:** Identification of legal entities. **[VERIFY]**
- **Identification scope:** Legal entity (e.g. issuer), not instrument.
- **Architectural relevance:** Issuer identification.
- **Limitations:** Not every issuer may hold one **[VERIFY]**.

### STD-008 ISO 4217 — Currency codes
- **Purpose:** Currency codes. **[VERIFY]**
- **Identification scope:** Currencies.
- **Architectural relevance:** Trading, denomination and settlement currency attributes.
- **Limitations:** Code-change history and non-ISO currencies **[VERIFY]**.

### STD-009 ISO 3166 — Country codes
- **Purpose:** Country and subdivision codes. **[VERIFY]**
- **Identification scope:** Countries.
- **Architectural relevance:** Country of issue, domicile, market and risk.
- **Limitations:** Codes do not define which country concept applies.

### STD-010 ISO 4914 — UPI
- **Purpose:** Unique product identifier for OTC derivatives. **[VERIFY]**
- **Identification scope:** Derivative product, not contract. **[VERIFY]**
- **Architectural relevance:** Derivative Product identification (CON-011).
- **Limitations:** Scope and status **[VERIFY]**.

### STD-011 SEDOL
- **Purpose:** Securities identifier scheme. **[VERIFY]** administering body.
- **Identification scope:** Typically security at market level. **[VERIFY]**
- **Architectural relevance:** Common source identifier; pattern for market-level resolution.
- **Limitations:** Proprietary; licensing **[VERIFY]**.

### STD-012 CUSIP
- **Purpose:** Securities identifier scheme, principally North America. **[VERIFY]**
- **Identification scope:** Security or issue level. **[VERIFY]**
- **Architectural relevance:** Source identifier.
- **Limitations:** Licensing and redistribution **[VERIFY]**.

### STD-013 CINS
- **Purpose:** CUSIP-style identifiers for non-North American issuers. **[VERIFY]**
- **Identification scope:** Security level. **[VERIFY]**
- **Architectural relevance:** Source identifier.
- **Limitations:** Relationship to CUSIP namespace **[VERIFY]**.

### STD-014 FIGI
- **Purpose:** Open financial instrument global identifier. **[VERIFY]** governance and terms.
- **Identification scope:** Instrument at trading level. **[VERIFY]**
- **Architectural relevance:** Candidate for trading line assignments.
- **Limitations:** Semantics of levels **[VERIFY]**.

### STD-015 Composite FIGI
- **Purpose:** FIGI grouping related trading listings. **[VERIFY]**
- **Identification scope:** Group across venues, within a country or region. **[VERIFY]**
- **Architectural relevance:** Illustrates a resolution target between instrument and trading line.
- **Limitations:** Grouping rules **[VERIFY]**.

### STD-016 Share Class FIGI
- **Purpose:** FIGI grouping by share class. **[VERIFY]**
- **Identification scope:** Share class level. **[VERIFY]**
- **Architectural relevance:** Share class resolution target (CON-006).
- **Limitations:** Mapping to enterprise identity unassessed.

### STD-017 RIC
- **Purpose:** Vendor instrument code. **[VERIFY]**
- **Identification scope:** Vendor-defined, typically market-level.
- **Architectural relevance:** Source identifier.
- **Limitations:** Proprietary; reuse and licensing **[VERIFY]**.

### STD-018 Exchange ticker symbols
- **Purpose:** Venue-assigned short trading codes.
- **Identification scope:** Within a venue; context-dependent.
- **Architectural relevance:** Trading line pattern component.
- **Limitations:** Reusable and changeable over time; not unique across venues **[VERIFY]** per venue rules.

### STD-019 FIBO
- **Purpose:** Financial industry ontology. **[VERIFY]** governance.
- **Identification scope:** None; semantic model.
- **Architectural relevance:** Reference for semantic alignment.
- **Limitations:** Concept equivalence to the glossary is unassessed.

### STD-020 ANNA ISIN allocation guidelines
- **Purpose:** Guidance on ISIN allocation by national numbering agencies. **[VERIFY]**
- **Identification scope:** ISIN assignment practice.
- **Architectural relevance:** Informs allocation authority and reassignment semantics (CON-036).
- **Limitations:** Content and access **[VERIFY]**; no clauses are reproduced here.
