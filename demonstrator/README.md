# Reference demonstrator and test harness (Phase 06)

Status: **Proposed**. A lightweight, deterministic reference implementation of the Phase 04 identity resolution and Phase 05 temporal rules over **synthetic** data. It is an executable test oracle for the architecture, not a production security master, and does not demonstrate standards compliance. Check-digit algorithms are provisional and marked REQUIRES_VERIFICATION in `identity/identifier-schemes.json`.

## Layout

| File | Role |
|---|---|
| `demonstrator/src/temporal-engine.mjs` | Half-open intervals, bitemporal filtering, assignment matching, mastered-conflict detection, merge following, lifecycle sequence checks, Phase 05 query evaluation |
| `demonstrator/src/identity-engine.mjs` | Registry adapter over the Phase 04 universe, identifier validation, pattern selection, contextual filtering, resolution outcomes, entitlement-aware output |
| `demonstrator/src/instrument-engine.mjs` | Read-only explorer: instruments, issuers, classifications, listings, trading lines, venues, assignments, relationships, lifecycle states |
| `tests/test-identity.mjs` | Phase 04 scenarios and identity boundary tests |
| `tests/test-temporal.mjs` | Phase 05 queries, lifecycle sequence checks and temporal boundary tests |
| `tools/validate_repository.py` | Structural validator for explicit artefact scopes (Python standard library only) |

The engines are ES modules with no Node-specific imports, so they can run unchanged in a browser. Only the tests and validator read files. Engines never read the system clock or the expected scenario results; all times are caller-supplied. Layering: temporal, then identity, then explorer.

## Running

Node.js and Python were **not on PATH** in the authoring environment (`python` was only the Windows Store stub). Nothing was installed. Fallbacks already present on the machine are shown below.

```powershell
# With Node.js (v18+ expected) and Python 3.8+ on PATH
node tests/test-identity.mjs
node tests/test-temporal.mjs
python tools/validate_repository.py          # add --json for machine-readable output

# Fallbacks used on the authoring machine (Node v24 from VS Code's Electron, Python 3.8 from LibreOffice)
$env:ELECTRON_RUN_AS_NODE = '1'
$node = "$env:LOCALAPPDATA\Programs\Microsoft VS Code\Code.exe"
& $node tests\test-identity.mjs
& $node tests\test-temporal.mjs
Remove-Item Env:ELECTRON_RUN_AS_NODE
& "C:\Program Files\LibreOffice\program\python.exe" tools\validate_repository.py
```

Each test run prints a human-readable result and a `JSON_SUMMARY` line, and exits non-zero on failure. Unsupported and skipped items are counted separately and never as passed.

## Behaviour notes

- Identity: a pattern is selected per identifier from scheme, requested target and supplied context. Candidates come from namespace-aware matching, traversal between instrument, listing and trading line (upward is functional, downward yields a candidate set), then contextual filters. More than one candidate is `AMBIGUOUS`; disjoint sets from several identifiers are `CONFLICTING_IDENTIFIERS`; suspect, provisional or economic-term-only bases give at most `PROVISIONAL_MATCH`. No candidate is chosen arbitrarily and succession is never followed.
- Entitlements: absent entitlements mean no restricted scheme is entitled. Restricted values are replaced by `VALUE_WITHHELD` and never appear in candidates, evidence, explanations or diagnostics. Invalid identifiers are never echoed.
- Temporal: `[from, to)` for business and recorded intervals; an absent end is open; a date is never converted to a timestamp; missing business time, knowledge time or granularity is `INSUFFICIENT_CONTEXT`. A `null` business time in a Phase 05 query means explicit all-history (fixture convention).
- Namespace exclusivity is a caller-supplied policy (GAP-T6). Without one the engine reports `EXCLUSIVITY_UNSPECIFIED` and never assumes exclusivity.

## Traceability

Status: **IT** implemented and tested; **INT** implemented, not tested; **PART** partially implemented; **DEF** deferred; **EXT** requires external standards verification.

### Temporal rules (`temporal/temporal-rules.json`)

| Rule | Status | Note |
|---|---|---|
| TMP-001, 002, 003 | IT | BND-T-01..04; validator interval check |
| TMP-004 | IT | BND-T-08..10, BND-ID-04. Identity registry resolution is date-granular only |
| TMP-005, 006 | IT | All Phase 05 queries; BND-T-03 |
| TMP-007 | PART | Current state needs caller-supplied times; no clock-derived "now" by design |
| TMP-008 | IT | Phase 05 RESOLVE_IDENTIFIER queries; BND-ID-01/02 |
| TMP-009, 010, 011 | IT | Phase 05 scenarios (corrections, late arrival, future-dated) |
| TMP-012, 013 | IT | Phase 05 scenarios; reuse reported as ambiguity unless a policy is supplied |
| TMP-014 | IT | BND-T-12 |
| TMP-015 | IT | BND-T-11, 13; TSC-019 (GAP-T6 applies) |
| TMP-016 | DEF | Temporal referential integrity across entities is not enforced |
| TMP-017, 018 | IT | BND-T-14..18; TSC-016, 017 |
| TMP-019 | PART | Only business and recorded time are used; source and ingestion times are not modelled |
| TMP-020 | IT | Successor/predecessor queries; BND-T-19 |
| TMP-021 | IT | BND-T-20/21 against LCM-INS, LCM-LST, LCM-TL |
| TMP-022 | IT | Temporal context echoed in results |

### Identity rules and patterns

| Item | Status | Note |
|---|---|---|
| RUL-001 validation | IT, EXT | Algorithms provisional |
| RUL-002..008 | IT | Phase 04 SCN-001..031 except SCN-020 |
| RUL-009 entitlements | IT | BND-ID-08, 09. Whether matching on a restricted value discloses information is open (AQ-026) |
| IDP-001..016, 020 | IT | Exercised by Phase 04 scenarios |
| IDP-017..019 enterprise IDs | INT | No scenarios; no enterprise identifier assignment |
| IDP-021 economic terms | PART | Only one contract has recorded terms |
| Placeholder FIGI/UPI formats | EXT | No format claims made |

### Architecture decisions

| ADR | Status |
|---|---|
| ADR-011, 012 | PART: read-only resolution; cross-reference service and mastering DEF |
| ADR-013 | IT |
| ADR-014 | IT |
| ADR-015, 020 | IT |
| ADR-016 | PART: merge following, cycle and survivor-conflict detection only; merge creation and unmerge workflow DEF |
| ADR-017 | PART: withholding and no-leakage tested; publication controls beyond the result shape DEF |
| ADR-018, 019 | IT |
| ADR-021 | PART: lifecycle sequence checks only |
| ADR-022 | DEF: corporate-action identity decisions are not automated |
| ADR-023 | IT: recorded-time closure and retrospective corrections |
| ADR-001..010 | Not implemented by the engines |

## Architecture inconsistencies discovered

- **AI-01 Phase 04 inclusive-style validity boundary.** `LST-1001` ticker `OLDT` has `validTo: "2024-06-30"` and `SYNT` has `validFrom: "2024-07-01"`. Under the Phase 05 half-open convention (TMP-001, ADR-018) 2024-06-30 is uncovered. The fixture is **not modified or silently reinterpreted**: by default (`AS_IS`) 2024-06-30 gives `NOT_FOUND` for `OLDT`; the explicit adapter option `inclusiveEndConversion: 'CONVERT_TO_EXCLUSIVE'` applies a recorded +1 day conversion. Both are tested (BND-ID-01/02) and the validator warns. `TL-9001` `terminatedOn` has the same ambiguity (last active day or termination instant); the engine treats that date as already terminated.
- **AI-02 Namespace exclusivity (GAP-T6).** Not in the canonical models; caller policy.
- **AI-03 Outcome vocabulary.** No resolution outcome exists for integrity failures. A merge cycle returns the out-of-vocabulary `INTEGRITY_ERROR`; conflicting merge survivors return all survivors with reason `CONFLICTING_MERGE_SURVIVORS`. Phase 05 queries also use VALUE, NO_VALUE, MULTIPLE_VALUES and CONFLICTING_VALUES.
- **AI-04 Instrument state naming.** Phase 04 SCN-022 shows the predecessor as `TERMINATED`; Phase 05 models `SUPERSEDED`.
- **AI-05 Non-machine-readable fixture data.** SCN-020 history, source mappings and contract terms exist only as narrative or ad hoc `inputData`; adapters read the structured parts only.
- **AI-06 Unspecified behaviour.** Handling of partially unknown identifiers among several supplied is unspecified; the engine returns `NOT_FOUND` when none matches and reports `PARTIAL_UNMATCHED_IDENTIFIER` otherwise.

## Outstanding questions and model gaps (preserved)

AQ-001..032 stand as recorded in `architecture/open-questions.md`; this phase resolves none. Most relevant: AQ-019 (business-time granularity), AQ-026, AQ-009, AQ-023, AQ-028. Model gaps GAP-01, GAP-02 and GAP-T1..T6 are unchanged, as are the absence of persisted resolution outcomes and of issuer and classification data in the fixtures (the explorer returns `NOT_AVAILABLE_IN_FIXTURES`).

## Limitations

- In-memory only; no persistence, database, API server or entitlement service.
- Registry resolution is date-granular; timestamp granularity is supported only by the Phase 05 query evaluator.
- No probabilistic matching, mastering workflow, merge creation or unmerge workflow.
- `instrument-engine.mjs` has no dedicated test file (the file set was fixed); it was smoke-tested only (INT).
- Boundary tests check the engines against the architecture as interpreted here, not against any external standard.
