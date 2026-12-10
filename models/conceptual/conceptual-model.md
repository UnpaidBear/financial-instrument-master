# Conceptual model

**Status: proposed, pending validation.** The canonical source is [conceptual-model.json](conceptual-model.json); this document is an explanatory view and defers to it for definitions, cardinalities and constraints. Concept IDs refer to the [business glossary](../../glossary/business-glossary.md); `PGX-nnn` IDs are **proposed glossary extensions** declared in the JSON (the glossary is not modified). Principles are in [principles.md](../../architecture/principles.md). Standards alignment is not claimed.

Counts: 31 entities, 51 relationships, 5 generalisations, 12 constraints, 10 proposed glossary extensions.

## Key modelling positions

- **Instrument, listing and trading line are three identities** (CC-011). A Trading Line need not be under a Listing (CR-015 is optional), and an instrument need not have an issuer, listing or trading line (CC-001).
- **Not every instrument is a security.** Security, Fund Interest and Derivative are sibling kinds that may overlap (CG-001); other kinds may exist.
- **Fund identity differs from fund share class identity** (CC-008): Fund Interest and its class-level specialisation Fund Share Class refer to exactly one Fund.
- **Derivative Product is a template, not an instrument** (CC-009); Derivative Contract is the instrument and may instantiate a product.
- **Operating and segment MICs are identifier assignments** to Trading Venue and Market Segment respectively (CC-010). No one-to-one mapping between MIC and exchange is assumed.
- **Identifier values, schemes, namespaces and assignments are explicit**; uniqueness is never assumed (CC-007).
- **Currency and country roles are separate relationships**; country of risk is an assessment with methodology and provenance (CC-012).

## Entity index

| ID | Entity | Glossary / extension refs | Note |
| --- | --- | --- | --- |
| CE-001 | Financial Instrument | CON-001, CON-016, CON-031 | Persistent enterprise identity |
| CE-002 | Security | CON-002 | Abstract; jurisdictional meaning not adopted |
| CE-003 | Equity Instrument | CON-005 | |
| CE-004 | Debt Instrument | CON-007 | |
| CE-005 | Fund Interest | PGX-001, CON-009 | |
| CE-006 | Derivative | CON-010 | Abstract |
| CE-007 | Derivative Product | CON-011 | Not an instrument |
| CE-008 | Derivative Contract | CON-012 | |
| CE-009 | Share Class | CON-006 | Specialisation of Equity Instrument |
| CE-010 | Fund Share Class | CON-009 | Specialisation of Fund Interest |
| CE-011 | Depositary Receipt | CON-013, CON-014 | Underlying via Instrument Relationship |
| CE-012 | Issuer | CON-004, CON-028 | Role played by a Party |
| CE-013 | Party | PGX-002 | |
| CE-014 | Fund | CON-008 | |
| CE-015 | Trading Venue | CON-017, CON-018, CON-022 | |
| CE-016 | Market Segment | CON-019, CON-023 | |
| CE-017 | Listing | CON-020 | |
| CE-018 | Trading Line | CON-021, CON-024 | |
| CE-019 | Identifier Scheme | CON-033 | |
| CE-020 | Identifier Assignment | CON-032, CON-035 | |
| CE-021 | Identifier Namespace | CON-034, CON-038 | |
| CE-022 | Allocation Authority | CON-036 | Role played by a Party |
| CE-023 | Instrument Relationship | PGX-004, CON-014, CON-043 | |
| CE-024 | Instrument Classification | PGX-005 | |
| CE-025 | Classification Scheme | PGX-006 | |
| CE-026 | Corporate Action | CON-042 | |
| CE-027 | Source Assertion | CON-049, CON-054 | |
| CE-028 | Data Source | PGX-003 | |
| CE-029 | Currency | PGX-007 | Added to model currency roles |
| CE-030 | Country | PGX-008 | Added to model country roles |
| CE-031 | Identification Pattern | CON-037, CON-038, CON-039 | Added to declare patterns without assuming uniqueness |

Proposed glossary extensions: PGX-001 Fund Interest, PGX-002 Party, PGX-003 Data Source, PGX-004 Instrument Relationship, PGX-005 Instrument Classification, PGX-006 Classification Scheme, PGX-007 Currency, PGX-008 Country, PGX-009 Country of Risk Methodology, PGX-010 Derivative Terms (logical level). Glossary concepts not modelled in this phase: Security Issue (CON-003, AQ-013), Economic Rights as an entity (CON-016, AQ-015), Identity Resolution outcomes (CON-039/040, AQ-014).

## Generalisations

| ID | Parent | Children | Disjointness / completeness |
| --- | --- | --- | --- |
| CG-001 | Financial Instrument | Security, Fund Interest, Derivative | overlapping / incomplete |
| CG-002 | Security | Equity Instrument, Debt Instrument, Depositary Receipt | overlapping / incomplete |
| CG-003 | Equity Instrument | Share Class | disjoint / incomplete |
| CG-004 | Fund Interest | Fund Share Class | disjoint / incomplete |
| CG-005 | Derivative | Derivative Contract | disjoint / incomplete |

```mermaid
classDiagram
    FinancialInstrument <|-- Security
    FinancialInstrument <|-- FundInterest
    FinancialInstrument <|-- Derivative
    Security <|-- EquityInstrument
    Security <|-- DebtInstrument
    Security <|-- DepositaryReceipt
    EquityInstrument <|-- ShareClass
    FundInterest <|-- FundShareClass
    Derivative <|-- DerivativeContract
    class Security { <<abstract>> }
    class Derivative { <<abstract>> }
```

## Subject area 1: instrument, fund and derivative identity

```mermaid
erDiagram
    PARTY ||--o| ISSUER : "is played by"
    ISSUER |o--o{ FINANCIAL_INSTRUMENT : issues
    FUND ||--o{ FUND_INTEREST : "has interests"
    PARTY |o--o| FUND : "legally represents"
    DERIVATIVE_PRODUCT |o--o{ DERIVATIVE_CONTRACT : "is instantiated by"
    FINANCIAL_INSTRUMENT ||--o{ INSTRUMENT_RELATIONSHIP : "is source in"
    FINANCIAL_INSTRUMENT ||--o{ INSTRUMENT_RELATIONSHIP : "is target in"
    CORPORATE_ACTION |o--o{ INSTRUMENT_RELATIONSHIP : "gives rise to"
    CORPORATE_ACTION }o--|{ FINANCIAL_INSTRUMENT : affects
```

Fund and Derivative Product have their own identities. Fund Interest, Fund Share Class and Derivative Contract are instruments.

## Subject area 2: market representation

```mermaid
erDiagram
    TRADING_VENUE ||--o{ MARKET_SEGMENT : "has segments"
    FINANCIAL_INSTRUMENT ||--o{ LISTING : "is listed through"
    TRADING_VENUE ||--o{ LISTING : "hosts listings"
    MARKET_SEGMENT |o--o{ LISTING : "contains listings"
    FINANCIAL_INSTRUMENT ||--o{ TRADING_LINE : "is traded through"
    TRADING_VENUE ||--o{ TRADING_LINE : "hosts trading lines"
    MARKET_SEGMENT |o--o{ TRADING_LINE : "contains trading lines"
    LISTING |o--o{ TRADING_LINE : "has trading lines"
    CURRENCY ||--o{ TRADING_LINE : "is trading currency of"
    PARTY |o--o{ TRADING_VENUE : operates
```

## Subject area 3: currency and country roles

```mermaid
erDiagram
    CURRENCY |o--o{ FINANCIAL_INSTRUMENT : "denomination"
    CURRENCY }o--o{ FINANCIAL_INSTRUMENT : "settlement"
    CURRENCY |o--o{ DEBT_INSTRUMENT : "coupon"
    CURRENCY |o--o{ FUND : "base"
    COUNTRY |o--o{ ISSUER : "domicile"
    COUNTRY }o--o{ FINANCIAL_INSTRUMENT : "country of issue"
    COUNTRY }o--o{ TRADING_VENUE : "market country"
    COUNTRY }o--o{ FINANCIAL_INSTRUMENT : "country of risk"
```

## Subject area 4: identifiers

```mermaid
erDiagram
    IDENTIFIER_SCHEME }o--|{ ALLOCATION_AUTHORITY : "is allocated by"
    PARTY |o--o| ALLOCATION_AUTHORITY : "is played by"
    IDENTIFIER_SCHEME ||--|{ IDENTIFIER_NAMESPACE : "defines namespace"
    IDENTIFIER_NAMESPACE ||--o{ IDENTIFIER_ASSIGNMENT : "contains assignments"
    IDENTIFIER_ASSIGNMENT }o--o{ SOURCE_ASSERTION : "is evidenced by"
    IDENTIFICATION_PATTERN }o--o{ IDENTIFIER_NAMESPACE : uses
```

An Identifier Assignment has exactly one target (CC-003) from: instrument, listing, trading line, party, venue, segment, derivative product or fund (CR-028 to CR-035; not drawn).

## Subject area 5: classification and mastering evidence

```mermaid
erDiagram
    CLASSIFICATION_SCHEME ||--o{ INSTRUMENT_CLASSIFICATION : "contains classifications"
    FINANCIAL_INSTRUMENT ||--o{ INSTRUMENT_CLASSIFICATION : "is classified by"
    DATA_SOURCE ||--o{ SOURCE_ASSERTION : makes
    PARTY |o--o{ DATA_SOURCE : provides
```

A Source Assertion has at most one resolved subject (CC-004) among instrument, listing, trading line, party and venue (CR-044 to CR-048; not drawn).

## Material assumptions

1. Share Class and Fund Share Class are class-level specialisations of instruments, not separate non-instrument concepts (AQ-012).
2. Issuer and Allocation Authority are roles played by a Party rather than Party subtypes.
3. A segment belongs to exactly one venue (CR-008); a scheme has at least one namespace (CR-026) and at least one allocation authority (CR-025).
4. Settlement currency is held at instrument level as a default; per-transaction settlement is out of scope.
5. Coupon currency is single-valued; multi-currency coupons are deferred (AQ-021).
6. All definitions are proposed and unvalidated; standards-derived semantics require external verification.

Related decisions are in the [decision register](../../decisions/decision-register.md); unresolved questions are in the [open questions register](../../architecture/open-questions.md).
