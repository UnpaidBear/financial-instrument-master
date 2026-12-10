# Instrument lifecycle architecture (proposed)

Status: **Proposed**. State and transition models are machine-readable in [corporate-action-impact.json](corporate-action-impact.json) (LCM-INS, LCM-LST, LCM-TL, LCM-ASG, LCM-MAP; transitions LCT-*). Corporate action events CAE-001..020 describe *typical* impacts only; none is a mandatory rule, and industry allocation rules are marked REQUIRES_VERIFICATION. Temporal semantics are in [temporal-architecture.md](../temporal/temporal-architecture.md). Related decisions: ADR-021, ADR-022, ADR-016, ADR-008. The proposed states extend the canonical lifecycle code lists CL-08 and CL-12, which are unchanged (GAP-T3). Each state is a bitemporal fact with business and recorded intervals (TMP-021).

## 1. Principle: independent lifecycles

Instrument, listing, trading line, identifier assignment and source identity mapping each have their own lifecycle (ADR-021, PRN-002). **Delisting does not terminate the financial instrument**: it ends one market representation. A trading line may exist without a listing (AQ-001), so listing and trading line lifecycles are also independent. Terminating a parent does not automatically terminate dependents; each end is a separate, evidenced fact subject to temporal referential integrity (TMP-016).

## 2. State models

### 2.1 Financial instrument (LCM-INS)

States: PLANNED, ACTIVE, SUSPENDED, MATURED, EXPIRED, REDEEMED, SUPERSEDED, CANCELLED, RETIRED, UNKNOWN.

```mermaid
stateDiagram-v2
  [*] --> PLANNED
  UNKNOWN --> ACTIVE: LCT-INS-11
  PLANNED --> ACTIVE: LCT-INS-01
  PLANNED --> CANCELLED: LCT-INS-02
  ACTIVE --> SUSPENDED: LCT-INS-03
  SUSPENDED --> ACTIVE: LCT-INS-04
  ACTIVE --> MATURED: LCT-INS-05
  ACTIVE --> EXPIRED: LCT-INS-06
  ACTIVE --> REDEEMED: LCT-INS-07
  SUSPENDED --> REDEEMED: LCT-INS-07
  ACTIVE --> SUPERSEDED: LCT-INS-08
  SUSPENDED --> SUPERSEDED: LCT-INS-08
  ACTIVE --> CANCELLED: LCT-INS-09
  SUSPENDED --> CANCELLED: LCT-INS-09
  MATURED --> RETIRED: LCT-INS-10
  EXPIRED --> RETIRED: LCT-INS-10
  REDEEMED --> RETIRED: LCT-INS-10
  SUPERSEDED --> RETIRED: LCT-INS-10
  CANCELLED --> RETIRED: LCT-INS-10
```

### 2.2 Listing (LCM-LST) and trading line (LCM-TL)

```mermaid
stateDiagram-v2
  direction LR
  [*] --> PLANNED
  PLANNED --> ACTIVE: LCT-LST-01
  PLANNED --> CANCELLED: LCT-LST-02
  ACTIVE --> SUSPENDED: LCT-LST-03
  SUSPENDED --> ACTIVE: LCT-LST-04
  ACTIVE --> DELISTED: LCT-LST-05
  SUSPENDED --> DELISTED: LCT-LST-05
```

Trading line (LCM-TL):
```mermaid
stateDiagram-v2
  direction LR
  [*] --> PLANNED
  PLANNED --> ACTIVE: LCT-TL-01
  PLANNED --> TERMINATED: LCT-TL-02
  ACTIVE --> SUSPENDED: LCT-TL-03
  SUSPENDED --> ACTIVE: LCT-TL-04
  ACTIVE --> TERMINATED: LCT-TL-05
  SUSPENDED --> TERMINATED: LCT-TL-05
```

### 2.3 Identifier assignment (LCM-ASG) and source identity mapping (LCM-MAP)

```mermaid
stateDiagram-v2
  direction LR
  [*] --> PENDING
  PENDING --> ACTIVE: LCT-ASG-01
  PENDING --> WITHDRAWN: LCT-ASG-02
  ACTIVE --> SUSPECT: LCT-ASG-03
  SUSPECT --> ACTIVE: LCT-ASG-04
  SUSPECT --> WITHDRAWN: LCT-ASG-05
  ACTIVE --> WITHDRAWN: LCT-ASG-06
  ACTIVE --> RETIRED: LCT-ASG-07
  ACTIVE --> REASSIGNED: LCT-ASG-08
```

Source identity mappings (SCH-018 assignments) use CANDIDATE, ACTIVE, SUSPECT, REJECTED, SUPERSEDED and RETIRED (LCT-MAP-01..07). REJECTED records a mapping found to be wrong; it is preserved, not deleted (ADR-023, TSC-015).

## 3. Terminal-state vocabulary

| State | Proposed meaning | Applies to |
|---|---|---|
| MATURED | Scheduled end of a term instrument at its maturity date | Debt-like |
| EXPIRED | Scheduled end of a contract or right at expiry | Derivatives, rights |
| REDEEMED | Ended by repayment or redemption, scheduled or early | Debt, funds |
| SUPERSEDED | Replaced by one or more successors via an evidenced succession | Any instrument |
| CANCELLED | Never became or ceased being valid by decision (for example withdrawn issue) | Any |
| SUSPENDED | Temporarily inactive; may return to ACTIVE | Instrument, listing, trading line |
| DELISTED | Listing removed; instrument unaffected | Listing |
| TERMINATED | Trading line ends | Trading line |
| RETIRED | Administrative end of active record-keeping after a substantive terminal state; identity and history are retained | Instrument, assignment, mapping |

Definitions are proposed enterprise vocabulary; regulatory or market-specific meanings of these terms require external verification.

## 4. Kinds of change

| Change | What changes | Identity effect | Typical record |
|---|---|---|---|
| Attribute versioning | A descriptive value (e.g. name) | Same identity | New attribute record |
| Identifier reassignment | Which target an identifier value points at, or which value a target holds | Same target identity; assignment records change | Close and open assignments (TMP-012, TMP-013) |
| Market representation change | Listing or trading line created, changed, suspended or ended | Instrument identity unchanged | Listing / trading line lifecycle |
| Instrument succession | Evidenced relationship from predecessor(s) to successor(s) | Distinct identities, linked | Succession relationship (TMP-020) |
| Identity merge | Two enterprise identities judged to be the same thing | Survivor remains; source marked merged | Merge event (TMP-017) |
| Identity unmerge | A merge found incorrect | Original identities restored | Unmerge event (TMP-018) |

**Merge versus succession.** A merge asserts that two identities were always the same thing (a mastering correction, effective from the earlier start). Succession asserts that two different instruments exist, with one following another at a point in time (a business event). Succession is never followed automatically in resolution, and a corporate action must not be recorded as a merge to simplify matching (ADR-022, TSC-012 to TSC-014 versus TSC-016).

Successions may be one-to-one, one-to-many (TSC-013) or many-to-one (TSC-014), and a corporate action may preserve identity (TSC-011) or create successors (TSC-012); evidence decides, and no event type forces either outcome.

## 5. Proposed merge and unmerge event semantics

| Element | Merge event | Unmerge event |
|---|---|---|
| Original identities | All identities merged, with their pre-merge states | The merge being reversed |
| Surviving identity | Identity retained as survivor | Survivor and restored identities |
| Business effective time | Time from which the identities are treated as one (may be retrospective) | Time from which they are separate again |
| System recorded time | When the decision was recorded | When the reversal was recorded |
| Evidence | Supporting source assertions, matching evidence | Evidence that the merge was wrong |
| Stewardship approval | Approver, decision and rationale | Approver, decision and rationale |
| Effect on history | Redirect from source to survivor, queryable with `followMerge`; source records preserved | Reversal closes the merge in recorded time; earlier knowledge-time queries still see the merge |

Unmerge never deletes the merge or survivor history: it is a non-destructive correction (ADR-023, TSC-017). Contradictory merges (cycles, a survivor that is itself merged away without a chain) need further rules (AQ-028).

## 6. Corporate action impacts

[corporate-action-impact.json](corporate-action-impact.json) lists 20 event types, each event lists possible instrument, listing, trading line and identifier impacts (all described as typical, not mandatory), temporal implications, possible succession, evidence needed and linked scenarios. Allocation rules of identifier schemes in response to events (for example whether an ISIN changes on a split) are not asserted and are marked REQUIRES_VERIFICATION.

## 7. Model gaps (canonical models unchanged)

| ID | Gap |
|---|---|
| GAP-T2 | No merge or unmerge event entities |
| GAP-T3 | CL-08 and CL-12 lack the proposed states and a termination reason |
| GAP-T5 | No lifecycle transition entity or event link |
| GAP-T1, T4, T6 | See [temporal-rules.json](../temporal/temporal-rules.json) |
