# Logical model

**Status: proposed, pending validation.** The canonical source is [logical-model.json](logical-model.json); this document is an explanatory view and defers to it for definitions, datatypes, optionality and constraints. It is derived from the [conceptual model](../conceptual/conceptual-model.md). It is technology-neutral: no physical datatypes, DDL or vendor choices.

Counts: 42 entities, 214 explicit attributes plus 204 pattern-expanded attributes (418 total), 66 relationships, 2 generalisations, 30 constraints, 21 code lists.

## Conventions

- **Persistent business identity vs record identity.** Each entity has a persistent business identity attribute (for example `instrumentId`). Individual historical records carry a separate `recordId` supplied by an attribute pattern (below). Business identity never changes between versions; record identity changes with every version.
- **Attribute patterns.** `PAT-001` Bitemporal record (`recordId`, `validFrom`, `validTo`, `recordedFrom`, `recordedTo`) applies to 40 entities. `PAT-002` Append-only record (`recordId`, `recordedAt`) applies to Source Assertion and Attribute Provenance. Expanded attribute IDs are `LA-<entity number>-P01..P05` and `LA-<entity number>-A01..A02`. Business-time granularity (date or timestamp) is unresolved (AQ-019).
- **Enterprise identity.** `instrumentId` is the enterprise instrument identity. ISIN and other external identifiers are Identifier Assignments, never primary keys (LC-012).
- **Candidate natural keys** (LC-001 to LC-009) exist only where a code is stable within a validity context. No identifier value or composite identification pattern is declared unique (LC-010, LC-011); this includes ISIN with country and currency, and ISIN with MIC and currency.
- **Polymorphic references** (identifier assignment target, source assertion subject, provenance target) are constrained by LC-013 rather than modelled as foreign keys.
- **Datatypes** are logical only: Identifier, String, Text, Code, Integer, Decimal, Boolean, Date, Timestamp. Code lists are provisional; many are deferred (CL-99).

## Entity index

| Subject area | Entities |
| --- | --- |
| Reference | LE-001 Currency, LE-002 Country, LE-003 Party, LE-004 Issuer, LE-005 Allocation Authority, LE-006 Data Source |
| Identifiers | LE-007 Identifier Scheme, LE-008 Identifier Scheme Allocation, LE-009 Identifier Namespace, LE-010 Identifier Assignment, LE-011 Identification Pattern, LE-012 Identification Pattern Component |
| Instrument core and subtypes | LE-013 Financial Instrument, LE-014 Equity Instrument, LE-015 Debt Instrument, LE-016 Fund, LE-017 Fund Interest, LE-024 Depositary Receipt |
| Derivatives | LE-018 Derivative Product, LE-019 Derivative Contract, LE-020 Option Terms, LE-021 Future Terms, LE-022 Swap Terms, LE-023 Swap Leg |
| Currency and country roles | LE-025 Instrument Settlement Currency, LE-026 Instrument Country of Issue, LE-027 Country of Risk Methodology, LE-028 Country of Risk Assessment, LE-036 Venue Market Country |
| Relationships and events | LE-029 Instrument Relationship, LE-030 Corporate Action, LE-031 Corporate Action Affected Instrument |
| Classification | LE-032 Classification Scheme, LE-033 Classification Value, LE-034 Instrument Classification |
| Market | LE-035 Trading Venue, LE-037 Market Segment, LE-038 Listing, LE-039 Trading Line |
| Mastering | LE-040 Source Assertion, LE-041 Attribute Provenance, LE-042 Attribute Authority Rule |

## Generalisations and composition

| ID | Parent | Children | Mechanism |
| --- | --- | --- | --- |
| LG-001 | Financial Instrument | Equity, Debt, Fund Interest, Derivative Contract, Depositary Receipt | Shared-identity subtype entities, discriminated by `structuralKindCode`; disjoint, incomplete |
| LG-002 | Derivative Contract | Option Terms, Future Terms, Swap Terms | Composition of terms, discriminated by `contractKindCode`; disjoint, incomplete |

- Structural subtype and classification are separate (ADR-005, LC-030): `structuralKindCode` selects the subtype entity; classification uses Classification Scheme, Value and Instrument Classification.
- The logical subtype is single-valued even though the conceptual generalisation permits overlap; overlap (for example a fund interest that is also a security) is carried by `securityIndicatorCode` and classification (AQ-015, AQ-018).
- Share Class and Fund Share Class attributes sit within Equity and Fund Interest rather than separate entities. `investableIndicator` and `shareClassDesignation` distinguish the investable fund share class from the Fund (separate `fundId`, LC-024).
- Options, futures and swaps use composition because they are term structures of a contract, not distinct instrument identities. Depositary receipt underlying links use Instrument Relationship (LC-018).

## Subject area 1: instrument core and subtypes

```mermaid
erDiagram
    FINANCIAL_INSTRUMENT ||--o| EQUITY_INSTRUMENT : "is equity"
    FINANCIAL_INSTRUMENT ||--o| DEBT_INSTRUMENT : "is debt"
    FINANCIAL_INSTRUMENT ||--o| FUND_INTEREST : "is fund interest"
    FINANCIAL_INSTRUMENT ||--o| DEPOSITARY_RECEIPT : "is receipt"
    FINANCIAL_INSTRUMENT ||--o| DERIVATIVE_CONTRACT : "is derivative"
    FUND ||--o{ FUND_INTEREST : "has interests"
    ISSUER |o--o{ FINANCIAL_INSTRUMENT : issues
    FINANCIAL_INSTRUMENT ||--o{ INSTRUMENT_CLASSIFICATION : "has classifications"
    CLASSIFICATION_VALUE ||--o{ INSTRUMENT_CLASSIFICATION : "is assigned"
    CLASSIFICATION_SCHEME ||--o{ CLASSIFICATION_VALUE : contains
```

## Subject area 2: derivatives

```mermaid
erDiagram
    DERIVATIVE_PRODUCT |o--o{ DERIVATIVE_CONTRACT : "has contracts"
    DERIVATIVE_CONTRACT ||--o| OPTION_TERMS : "has option terms"
    DERIVATIVE_CONTRACT ||--o| FUTURE_TERMS : "has future terms"
    DERIVATIVE_CONTRACT ||--o| SWAP_TERMS : "has swap terms"
    SWAP_TERMS ||--o{ SWAP_LEG : "has legs"
```

## Subject area 3: market representation and roles

```mermaid
erDiagram
    TRADING_VENUE ||--o{ MARKET_SEGMENT : "has segments"
    FINANCIAL_INSTRUMENT ||--o{ LISTING : "is listed through"
    FINANCIAL_INSTRUMENT ||--o{ TRADING_LINE : "is traded through"
    TRADING_VENUE ||--o{ LISTING : hosts
    TRADING_VENUE ||--o{ TRADING_LINE : hosts
    MARKET_SEGMENT |o--o{ LISTING : contains
    MARKET_SEGMENT |o--o{ TRADING_LINE : contains
    LISTING |o--o{ TRADING_LINE : "has trading lines"
    CURRENCY ||--o{ TRADING_LINE : "trading currency"
    COUNTRY ||--o{ VENUE_MARKET_COUNTRY : "market country"
    TRADING_VENUE ||--o{ VENUE_MARKET_COUNTRY : has
```

A trading line may exist with no listing. When it references a listing, instrument and venue must agree (LC-020).

```mermaid
erDiagram
    FINANCIAL_INSTRUMENT ||--o{ INSTRUMENT_SETTLEMENT_CURRENCY : has
    CURRENCY ||--o{ INSTRUMENT_SETTLEMENT_CURRENCY : "settlement currency"
    CURRENCY |o--o{ FINANCIAL_INSTRUMENT : "denomination currency"
    CURRENCY |o--o{ DEBT_INSTRUMENT : "coupon currency"
    CURRENCY |o--o{ FUND : "fund base currency"
    FINANCIAL_INSTRUMENT ||--o{ INSTRUMENT_COUNTRY_OF_ISSUE : has
    COUNTRY ||--o{ INSTRUMENT_COUNTRY_OF_ISSUE : "country of issue"
    COUNTRY |o--o{ ISSUER : "issuer domicile"
    FINANCIAL_INSTRUMENT ||--o{ COUNTRY_OF_RISK_ASSESSMENT : has
    COUNTRY ||--o{ COUNTRY_OF_RISK_ASSESSMENT : "country of risk"
    COUNTRY_OF_RISK_METHODOLOGY ||--o{ COUNTRY_OF_RISK_ASSESSMENT : governs
    DATA_SOURCE |o--o{ COUNTRY_OF_RISK_ASSESSMENT : supplies
```

Country of risk is only held as an assessment with a mandatory methodology (LC-022).

## Subject area 4: identifiers

```mermaid
erDiagram
    IDENTIFIER_SCHEME ||--|{ IDENTIFIER_SCHEME_ALLOCATION : "has allocations"
    ALLOCATION_AUTHORITY ||--o{ IDENTIFIER_SCHEME_ALLOCATION : allocates
    IDENTIFIER_SCHEME ||--|{ IDENTIFIER_NAMESPACE : "defines namespaces"
    IDENTIFIER_NAMESPACE ||--o{ IDENTIFIER_ASSIGNMENT : "contains assignments"
    IDENTIFICATION_PATTERN ||--|{ IDENTIFICATION_PATTERN_COMPONENT : "has components"
    IDENTIFIER_NAMESPACE |o--o{ IDENTIFICATION_PATTERN_COMPONENT : "is used by"
```

`Identifier Assignment` references its target by `targetEntityCode` and `targetBusinessId` (LC-013), restricted to the namespace's declared resolution target kind (LC-014). Operating MIC and segment MIC are assignments targeting Trading Venue and Market Segment (LC-028).

## Subject area 5: succession and events

```mermaid
erDiagram
    FINANCIAL_INSTRUMENT ||--o{ INSTRUMENT_RELATIONSHIP : "is source"
    FINANCIAL_INSTRUMENT ||--o{ INSTRUMENT_RELATIONSHIP : "is target"
    CORPORATE_ACTION |o--o{ INSTRUMENT_RELATIONSHIP : "gives rise to"
    CORPORATE_ACTION ||--|{ CORPORATE_ACTION_AFFECTED_INSTRUMENT : affects
    FINANCIAL_INSTRUMENT ||--o{ CORPORATE_ACTION_AFFECTED_INSTRUMENT : "is affected"
    ISSUER |o--o{ CORPORATE_ACTION : initiates
```

Succession and replacement are relationships between instrument identities (ADR-008), not versions of one record.

## Subject area 6: mastering, provenance and temporality

```mermaid
erDiagram
    DATA_SOURCE ||--o{ SOURCE_ASSERTION : makes
    SOURCE_ASSERTION ||--o{ ATTRIBUTE_PROVENANCE : supports
    ATTRIBUTE_AUTHORITY_RULE |o--o{ ATTRIBUTE_PROVENANCE : "is applied in"
    DATA_SOURCE ||--o{ ATTRIBUTE_AUTHORITY_RULE : "is ranked by"
```

Attribute Provenance links a mastered attribute value on a specific historical `targetRecordId` to its supporting assertion, so history is preserved when records are superseded. Source Assertion and Attribute Provenance are append-only (LC-023).

## Lifecycle

`lifecycleStatusCode` on Financial Instrument, and status codes on Listing and Trading Line, use a provisional code list (CL-12) pending resolution of the lifecycle semantics (AQ-009).

## Material assumptions

1. Logical structural kind is single-valued; overlap is handled through `securityIndicatorCode` and classification.
2. Attribute provenance, authority rules and country-of-risk assessments use polymorphic references constrained by rule, not by foreign keys.
3. Settlement currency, country of issue and venue market country are separate role entities because they are many-valued.
4. Identity resolution outcomes are not persisted in this phase (AQ-014).
5. All code lists are provisional; usage restriction categories are placeholders and not derived from any licence terms.

Related decisions are in the [decision register](../../decisions/decision-register.md); unresolved questions are in the [open questions register](../../architecture/open-questions.md).
