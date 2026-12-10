# Identity resolution architecture

**Status:** Proposed. Technology-neutral. Not an implementation. See [identifier-schemes.json](./identifier-schemes.json), [identification-patterns.json](./identification-patterns.json), [decision register](../decisions/decision-register.md) (ADR-011 to ADR-017), [API contract](../contracts/api/identity-resolution.openapi.json) and [scenarios](../examples/identity-resolution-scenarios.json). Standards statements are unverified (see [industry-standards.md](../standards/industry-standards.md)).

## 1. Purpose and boundary

Identity resolution is a **read-only** capability that maps supplied identifiers and context to enterprise identities at an **explicit target level** (instrument, listing, trading line, derivative product and others). It does not create, merge, modify or retire identities; those are controlled mastering actions ([identity-mastering.md](./identity-mastering.md), ADR-012).

| In scope | Out of scope |
| --- | --- |
| Identifier validation and normalisation | Creating or changing enterprise identities |
| Namespace-aware matching, contextual filtering | Survivorship and attribute mastering |
| Historical (bitemporal) resolution | Stewardship workflow |
| Cross-referencing a known identity to its identifiers | Persistence or engine technology choices |
| Detection of conflicts and ambiguity | Licence negotiation (entitlements are enforced, not decided) |

## 2. Capabilities

| Capability | Behaviour |
| --- | --- |
| Validation and normalisation | Per-scheme rules from the catalogue; the supplied value is preserved. Failure gives `INVALID_IDENTIFIER`. Rules are unverified. |
| Target selection | The caller always states the target type. There is no default level (PRN-005). |
| Namespace-aware matching | A value is matched only inside its declared namespace and level (RUL-002). |
| Contextual filtering | Market country, operating MIC, segment MIC and trading currency narrow candidates. Roles are explicit and filters never confer identity (RUL-004). |
| Historical resolution | `businessEffective` and `systemKnowledgeTimestamp` select assignments valid and known at those times. It is a query characteristic, not an outcome. |
| Cross-referencing | Returns identifiers held for a known enterprise identity, including retired and suspect ones when asked. |
| Multiple identifiers | Each is resolved independently and then compared (RUL-007). |
| Conflicts | Disjoint candidate sets give `CONFLICTING_IDENTIFIERS`. |
| Ambiguity | More than one valid candidate gives `AMBIGUOUS` with all candidates. |
| Missing and retired identifiers | `NOT_FOUND` or `INSUFFICIENT_CONTEXT`, with reason codes such as `RETIRED_IDENTIFIER`. |
| Source-specific identifiers | Only resolved with their source namespace (CON-041). |
| Entitlement enforcement | Identifier values the caller may not receive are withheld and marked `VALUE_WITHHELD` (ADR-017). |

## 3. Outcomes

| Outcome | Meaning | Candidates |
| --- | --- | --- |
| `EXACT_MATCH` | One valid candidate at the requested level after validation, matching and filtering. | 1 |
| `AMBIGUOUS` | Two or more valid candidates remain. | 2 or more |
| `NOT_FOUND` | Well-formed input with no matching assignment, or only retired or terminated matches excluded by policy. | 0 |
| `INVALID_IDENTIFIER` | A supplied identifier fails validation. | 0 |
| `CONFLICTING_IDENTIFIERS` | Supplied identifiers resolve to disjoint candidates. | 2 or more |
| `INSUFFICIENT_CONTEXT` | No pattern can be applied with the supplied inputs. | 0 |
| `PROVISIONAL_MATCH` | A single candidate reached through suspect assignments, unverified mapping or economic terms only. | 1 |

Rule: the service **never silently selects** a candidate when several remain (RUL-006). An `EXACT_MATCH` for a pattern in one dataset is not evidence that the pattern is unique.

## 4. Resolution flow

```mermaid
flowchart TD
    A[Request: identifiers, context, target type, temporal] --> B{Identifiers valid?}
    B -- no --> X1[INVALID_IDENTIFIER]
    B -- yes --> C{Pattern applicable?}
    C -- no --> X2[INSUFFICIENT_CONTEXT]
    C -- yes --> D[Match per identifier in namespace at business and system time]
    D --> E{Any match?}
    E -- no --> X3[NOT_FOUND]
    E -- yes --> F{Multiple identifiers disjoint?}
    F -- yes --> X4[CONFLICTING_IDENTIFIERS]
    F -- no --> G[Apply contextual filters]
    G --> H[Traverse to requested target level]
    H --> I{Candidates remaining}
    I -- more than one --> X5[AMBIGUOUS]
    I -- none --> X3
    I -- one --> J{Provisional basis?}
    J -- yes --> X6[PROVISIONAL_MATCH]
    J -- no --> X7[EXACT_MATCH]
    X5 --> K[Entitlement filter on values]
    X6 --> K
    X7 --> K
    X4 --> K
```

## 5. Capability boundaries

```mermaid
flowchart LR
    subgraph Consumers
      C1[Operational consumers]
      C2[Analytics]
    end
    subgraph Resolution[Identity resolution - read-only]
      R1[Validate and normalise]
      R2[Match and filter]
      R3[Cross-reference]
    end
    subgraph Mastering[Identity mastering - controlled writes]
      M1[Source assertions]
      M2[Candidate matching]
      M3[Stewardship]
      M4[Identity create, merge, unmerge, succession]
    end
    subgraph Reference[Reference data store - logical]
      D1[(Identities and assignments)]
      D2[(Source assertions and provenance)]
    end
    ENT[Entitlement policy]
    C1 --> Resolution
    C2 --> Resolution
    Resolution --> D1
    Resolution -.checks.-> ENT
    Mastering --> D1
    Mastering --> D2
    Resolution -. unresolved cases .-> M2
```

Unresolved or ambiguous lookups **may be reported** to mastering as work items; they never change identities directly.

## 6. Logical capability, not necessarily a microservice

Identity resolution is a **logical enterprise capability** because many consumers need consistent semantics: one set of target levels, outcomes and ambiguity rules (ADR-011). That does not imply a separately deployed service. It could be a shared library, a database-side function, a service or a combination. Deployment depends on latency, scale, data-locality and entitlement needs, which are not yet evidenced and are deliberately unresolved (PRN-017). The contract in [identity-resolution.openapi.json](../contracts/api/identity-resolution.openapi.json) describes semantics, not a deployment.

## 7. Resolution targets and patterns

Direct identifier matching, contextual filtering and economic-term matching are distinct (see pattern classes). Indicative intended targets:

| Pattern family | Intended target | Note |
| --- | --- | --- |
| ISIN, CUSIP, CINS, Share Class FIGI | Instrument | Lower levels only by traversal, normally ambiguous. |
| SEDOL, RIC, ticker | Listing or trading line | Declared per namespace (AQ-005, AQ-006). |
| FIGI | Trading line | Provisional. |
| Composite FIGI | Listing (provisional) | Model gap GAP-01 / AQ-025. |
| ISIN + context | Listing or trading line | Candidate patterns, never universally unique. |
| UPI | Derivative product | Contracts require further terms. |
| Economic terms | Instrument (contract) | At most provisional. |

Currency, country, CFI and FISN are never instrument identifiers. Currency and country appear only as context with explicit roles (market country, trading currency).

## 8. Temporal behaviour

- `businessEffective`: when the fact was true. Date or timestamp granularity is provisional (AQ-019).
- `systemKnowledgeTimestamp`: when the enterprise knew it; supports replay of past answers and corrections (SCN-020).
- Defaults are current business time and current knowledge.
- Lifecycle policy (`ACTIVE_ONLY` or `INCLUDE_TERMINATED`) is provisional pending AQ-009.
- Succession is reported as a related identity and is **never followed automatically** (SCN-022).

## 9. Entitlements

Identifier schemes may carry licensing and redistribution constraints (PRN-016). Resolution may use a restricted identifier internally to match, but returns its value only if entitled; otherwise `entitlementStatus` is `VALUE_WITHHELD`. Whether a match on a restricted identifier itself leaks information is an open question (AQ-026).

## 10. Model gaps and assumptions

- GAP-01: no market-country grouping entity (AQ-025).
- GAP-02: namespace has one target kind; multi-level schemes need separate namespaces (AQ-005).
- Resolution outcomes are not persisted (AQ-014).
- Scheme format and licensing claims are unverified (AQ-010).
