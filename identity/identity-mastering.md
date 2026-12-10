# Identity mastering architecture

**Status:** Proposed. Technology-neutral. Complements [identity-resolution.md](./identity-resolution.md); relies on ADR-012, ADR-014, ADR-016 and ADR-008 in the [decision register](../decisions/decision-register.md).

## 1. Resolution versus mastering

| | Identity resolution | Identity mastering |
| --- | --- | --- |
| Effect | Read-only | Controlled creation and maintenance |
| Trigger | Consumer query | Source assertion, steward decision, corporate action |
| Output | Outcome and candidates | New, merged, unmerged or succeeded identities |
| Ambiguous input | Reports AMBIGUOUS | Routes to candidate review |
| Authority | None over identity | Allocation authority for enterprise identities |

An ambiguous or unmatched **lookup never** creates, merges or modifies an identity. At most it raises a work item.

## 2. Mastering pipeline

```mermaid
flowchart TD
    S[Source assertion ingestion] --> N[Validate and normalise]
    N --> G[Candidate generation]
    G --> D[Deterministic matching]
    D --> R[Rule-based matching]
    R --> P[Probabilistic matching - possible future]
    D --> E[Match decision with confidence and evidence]
    R --> E
    P --> E
    E -->|clear match| L[Link assertion to identity]
    E -->|no candidate| H[Steward review: create identity?]
    E -->|several or conflicting| H
    H --> C[Create / link / reject]
    C --> V[Attribute survivorship]
    L --> V
    V --> A[(Audit and provenance)]
```

## 3. Stages

| Stage | Description |
| --- | --- |
| Source assertion ingestion | Assertions are stored as received with source, receipt time and subject kind (CE-027, LE-040). They are never overwritten. |
| Candidate generation | Uses identification patterns and the resolution capability to propose candidate identities. A source-specific identifier is interpreted only inside its source namespace. |
| Deterministic matching | Exact namespace-aware identifier matches at the declared target level. |
| Rule-based matching | Contextual and economic-term rules, e.g. the patterns marked candidate-only. Outcomes are provisional unless confirmed. |
| Probabilistic matching | A possible future capability. Not designed here and not assumed to be needed. Any use requires thresholds, evidence and steward oversight (AQ-027). |
| Duplicate detection | Two identities believed to represent one instrument become a merge candidate. The same two identities may also be a legitimate pair (for example different share classes); equality of some identifiers is not proof. |
| Conflicting source assertions | Retained side by side. Attribute authority and survivorship decide what is mastered, without erasing the losing assertion (PRN-014, PRN-015). |
| Confidence and evidence | Each decision records the evidence kinds used (direct assignment, context filter, economic terms), the rule or pattern ID, and a confidence class (deterministic or provisional). Numeric scores are not mandated. |
| Stewardship review | Required when matching is ambiguous, conflicting, provisional, or when creation, merge, unmerge or succession is proposed. Decisions are recorded with rationale (CON-055). |
| Identity creation | Only by mastering, after no sufficient existing candidate and, where policy requires, steward approval. Creation does not require an ISIN (SCN-018). |
| Attribute survivorship | Attribute-level authority rules select the mastered value from assertions, recording provenance (LE-041, LE-042). |
| Auditability | Every mastering action is recorded with actor, time, evidence and prior state; history is append-only. |

## 4. Merge and unmerge

A merge declares that two enterprise identities denote the same instrument. Proposed handling (ADR-016):

1. The merge is a recorded, reversible **event**, not a deletion. The retired identity stays resolvable and points to the survivor (a `MERGED_INTO` relationship).
2. Identifier assignments, assertions and provenance linked to either identity are retained with their original links.
3. The survivor's view is derived through the merge record, so it can be recomputed.
4. **Unmerge** (correcting an incorrect historical merge) reverses the merge record by a new event. The original merge, its evidence and the correction all remain in system-recorded history; consumers asking "as known then" still see the earlier state, and "as known now" see the corrected state (bitemporal, PRN-012).
5. Data derived from the incorrect merge (for example reassigned assignments) is re-derived from the preserved assertions and steward decisions, not edited in place.
6. Downstream consumers are notified of the effective change; how is an implementation matter.

```mermaid
sequenceDiagram
    participant S as Steward
    participant M as Mastering
    participant H as Recorded history
    S->>M: Approve merge of ID-A into ID-B
    M->>H: Record merge event (evidence, time)
    Note over M,H: Later, merge found incorrect
    S->>M: Approve unmerge
    M->>H: Record unmerge event; link to original merge
    M->>H: Re-derive assignments and attributes from preserved assertions
    Note over H: As-known-then and as-known-now both reproducible
```

The model does not yet have explicit merge-event entities (AQ-028).

## 5. Merge versus corporate-action succession

| | Merge | Succession |
| --- | --- | --- |
| Meaning | Two identities were the same instrument and are consolidated | Different instruments, one replaces or continues another |
| Cause | Data duplication or correction | A real-world event (corporate action) |
| Effect on historical identity | Retired identity redirects to survivor | Both identities remain distinct and valid in their own periods |
| Representation | Mastering merge event | Instrument Relationship (SUCCESSION or REPLACEMENT), optionally linked to a Corporate Action (CE-023, CE-026) |
| Reversible by | Unmerge | Correction of the relationship, if recorded incorrectly |

Criteria for when a corporate action creates a successor identity remain open (AQ-002). A succession relationship is never converted into a merge, and resolution does not auto-follow either (SCN-022).

## 6. Incorrect historical matches

An incorrect link (for example a wrong source mapping, SCN-023) is first marked SUSPECT; consumers receive PROVISIONAL results. A steward then confirms or corrects it. The correction supersedes the earlier assignment by recorded time; the earlier record is closed on system time, not deleted. Retrospective business-time corrections are supported by bitemporal history (SCN-020).

## 7. Open points

AQ-014 (persisting resolution outcomes), AQ-027 (probabilistic matching governance), AQ-028 (merge and unmerge event model), AQ-002 (succession criteria), AQ-004 (fungibility criteria).
