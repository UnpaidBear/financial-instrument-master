# Architecture scope

## Investigation

The case study will investigate:

- Financial instruments, securities, issuers, share classes, listings and trading lines as distinct concepts; multiple listings, trading currencies, fungibility and distinct economic rights.
- ISIN, SEDOL, CUSIP, CINS, FIGI, RIC, ticker and internal identifiers; identifier namespaces, uniqueness, ambiguity and resolution target granularity.
- MICs, operating MICs and segment MICs; identification patterns including ISIN, SEDOL, ISIN + country + currency, and ISIN + MIC + currency. No pattern is assumed universally unique.
- Enterprise instrument identity, persistent internal identifiers and an instrument identity resolution capability.
- Instrument subtyping and multiple asset classification schemes covering equity, debt, fund interests and derivatives.
- Corporate actions, instrument succession and lifecycle management, including business effective time and system recorded time.
- Source assertions, provenance, match and merge, survivorship and stewardship.
- API, event and bulk data product consumption, including identifier licensing and redistribution constraints.

## Industry alignment

Investigate ISO 20022, ISO 6166, ISO 10383, ISO 10962, ISO 18774, ISO 17442, ISO 4914 and FIGI as relevant standards or industry references. Their applicability, version, licensing and any conformance requirements must be assessed; their inclusion does not assert compliance.

## Boundaries

This is a model-as-code architecture case study, not a production security master. Examples and the eventual demonstrator use synthetic data only; client-specific and proprietary data are excluded. The initial foundation contains no models, schemas, application code, diagrams, dependencies or portal.

## Unresolved questions

- What are the identity boundaries and resolution targets for instruments, share classes, listings and trading lines, and when do economic rights or corporate actions create a successor identity?
- Under what namespace, market, temporal and source conditions can each identifier or composite pattern resolve a target unambiguously?
- How should conflicting assertions, uncertain matches, merges, splits and corrections be governed and represented across both time dimensions?
- Which classification schemes, standards versions and licensing terms apply to each data product, and which identifiers may be redistributed?
- Which API, event and bulk contracts and implementation technologies best support the eventual synthetic demonstrator?
