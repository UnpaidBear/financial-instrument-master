# Temporal architecture (proposed)

Status: **Proposed**. Technology-neutral. All examples are synthetic. Machine-readable rules are in [temporal-rules.json](temporal-rules.json) (TMP-001..022); scenarios are in [temporal-resolution-scenarios.json](../examples/temporal-resolution-scenarios.json) (TSC-001..021). These have been checked structurally and against an internal reference evaluator only; they have not been run against a resolution engine, which does not exist. Related decisions: ADR-006, ADR-018 to ADR-020 and ADR-023 in the [decision register](../decisions/decision-register.md). Business-time granularity remains open under AQ-019.

## 1. Identity and record identity

- **Persistent business identity** (for example an enterprise instrument identifier) names the thing and does not change when its attributes, identifiers or market representations change (PRN-003, PRN-013).
- **Historical record identity** names one stored version of a fact about that identity (an attribute value, an identifier assignment, a lifecycle state, a relationship). Corrections create new records; they never reuse or overwrite the identity of earlier records (ADR-023).
- Whether a change preserves or replaces a persistent identity is decided by evidence, not by event type (see [instrument-lifecycle.md](../lifecycle/instrument-lifecycle.md), ADR-022).

## 2. Time dimensions

| ID | Dimension | Meaning | Role |
|---|---|---|---|
| TD-01 | Business effective time | When the fact applies in the business world | Queryable; interval `[validFrom, validTo)` |
| TD-02 | System recorded time | When the enterprise held the record as current knowledge | Queryable; interval `[recordedFrom, recordedTo)` |
| TD-03 | Source observation time | When a source says it observed the fact | Provenance only |
| TD-04 | Source publication time | When the source published it | Provenance only |
| TD-05 | Ingestion time | When the enterprise received it | Provenance only |
| TD-06 | Query times | Caller-supplied business time and knowledge time | Request context |

Only TD-01 and TD-02 take part in filtering. TD-03 to TD-05 are technical timestamps and are not business dates (TMP-019). Their absence from the canonical models is recorded as GAP-T1.

Business dates (for example a trade-date convention or an ex-date) are facts about the business world and are not technical event timestamps. A business date is not silently converted to a UTC instant (TMP-004, ADR-019); a date-granularity fact compared with a timestamp-granularity query yields INSUFFICIENT_CONTEXT until a mapping rule (calendar and time zone) is supplied (AQ-019, new AQ-030).

## 3. Interval convention

Business and recorded validity use half-open intervals: a record is visible at `T` when `validFrom <= T < validTo` (TMP-001, ADR-018).

- Adjacent versions meet: the `validTo` of one equals the `validFrom` of the next. No gap or overlap results from "last day" arithmetic.
- **Open-ended validity** is represented logically by the *absence* of an end value (null/unspecified), not by a sentinel such as 9999-12-31 (TMP-002). Physical representation is left to implementation.
- `validFrom` must be earlier than `validTo` when both are present (TMP-003).
- Sources that supply inclusive "last day" ends are converted only under an explicit, recorded, source-specific rule. The Phase 04 ticker history uses an inclusive-style end; this is recorded as a convention difference (GAP-T4), not changed.

```mermaid
flowchart LR
  A["Record A<br/>[2020-01-01, 2024-07-01)"] --- B["Record B<br/>[2024-07-01, open)"]
  note["Boundary instant 2024-07-01 belongs to B only"]
  A -.-> note
```

## 4. Granularity

Each business fact declares a granularity, DATE or TIMESTAMP (provisional pending AQ-019). Rules:

1. Comparison is only defined between facts and queries of the same granularity (TMP-004).
2. Timestamps use a fixed, explicit UTC form in the examples; this does not mandate UTC storage.
3. Mapping a date to an instant needs a named calendar and time zone, which the models do not yet provide (GAP-T4, AQ-030).

## 5. Two different questions

1. **What was effective on a business date?** Filter by business time at `T` using the *latest* knowledge.
2. **What did the enterprise believe was effective on that date, as known at system timestamp `K`?** Filter by business time `T` and recorded time `K` (TMP-005, TMP-006, ADR-020).

Both answers can differ whenever a retrospective correction, late arrival or future-dated record exists. Result sets echo the caller-supplied `T` and `K` and never use the system clock (CNV-05, TMP-022).

```mermaid
flowchart TB
  Q["Query: identity, T, K"] --> F1["Filter validFrom <= T < validTo"]
  F1 --> F2["Filter recordedFrom <= K < recordedTo"]
  F2 --> S["Apply lifecycle, entitlement and outcome rules"]
  S --> R["Result + echoed T and K"]
```

## 6. Worked bitemporal examples

### 6.1 Historical ticker change (TSC-001)

Synthetic listing LST-1001 (instrument INS-1001) carries ticker OLDT from 2020-01-01 and SYNT from 2024-07-01. Querying business date 2024-06-30 returns OLDT; 2024-07-01 returns SYNT (the boundary belongs to the later record). The fixture also holds an earlier open-ended OLDT record closed in recorded time on 2024-06-20, because the change was known before it took effect; see the fixture for exact times.

### 6.2 Retrospective correction (TSC-002)

At recorded time `R1` the enterprise held an attribute value effective from date D1. At a later `R2` it learned the true effective date was earlier. The old record is *closed in recorded time* (its `recordedTo` set to `R2`) and a replacement with the corrected `validFrom` is inserted with `recordedFrom = R2` (TMP-009, ADR-023).

| Record | validFrom | recordedFrom | recordedTo |
|---|---|---|---|
| v1 (as first believed) | D1 | R1 | R2 |
| v2 (corrected) | D0 (< D1) | R2 | open |

- Query (business time between D0 and D1, `K` between R1 and R2): v1 not yet effective, so no value.
- Same business time, `K >= R2`: v2 is visible.

Nothing is deleted; history of belief is preserved (PRN-012, PRN-014).

```mermaid
sequenceDiagram
  participant S as Source
  participant E as Enterprise store
  S->>E: Fact effective D1 (known at R1)
  E-->>E: record v1 [D1,open) recorded [R1,open)
  S->>E: Correction effective D0 (known at R2)
  E-->>E: close v1 recordedTo=R2
  E-->>E: insert v2 [D0,open) recorded [R2,open)
```

## 7. Scenario classes

| Class | Treatment | Rules |
|---|---|---|
| Retrospective correction | Close and replace in recorded time | TMP-009 |
| Late-arriving data | Business time precedes recorded time; earlier `K` queries do not see it | TMP-010 |
| Future-dated change | `validFrom` after the current business time; visible only to later `T` | TMP-011 |
| Historical reconstruction | Query with an explicit `T` and `K` | TMP-005, TMP-006, TMP-008 |
| Current-state resolution | Caller-supplied "now" `T`, latest `K`; not a distinct mechanism | TMP-007 |
| Retirement and reuse | Close the assignment interval; reuse is a new assignment with disjoint validity, and ambiguity if intervals overlap | TMP-012, TMP-013 |

Current state is not a stored flag: it is the result of a query at a caller-supplied business time (TMP-007).

## 8. Concurrent assertions versus contradictions

- Several sources may legitimately assert different values for the same fact in overlapping business time. These are preserved as source assertions and are not an error (TMP-014, TMP-019; TSC-018).
- Identifier assignments are **not** assumed mutually exclusive: a target may hold several assignments in one namespace, and a namespace may or may not allow one value to have several targets (GAP-T6, AQ-023).
- A *mastered* record set that gives several distinct current values for a fact that the model declares single-valued is a contradiction and an integrity violation (TMP-015; TSC-019). Whether a given attribute is single-valued is an open modelling choice.

## 9. Temporal referential integrity

A relationship or assignment may reference a target only if the target exists for the overlap of their intervals (TMP-016). For example, a trading line assignment must not predate the trading line, and a listing's validity must lie within known market representation of its instrument where required by the model.

## 10. Model gaps (canonical models unchanged)

GAP-T1 (source/ingestion times), GAP-T4 (granularity, time zone, calendar, PAT-001 Date datatypes), GAP-T6 (namespace exclusivity/reuse). See [temporal-rules.json](temporal-rules.json) for the full list, and [instrument-lifecycle.md](../lifecycle/instrument-lifecycle.md) for GAP-T2, GAP-T3 and GAP-T5.
