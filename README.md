# Enterprise Financial Instrument Master

A model-as-code architecture case study for the Jasper Insight architecture portfolio. This is not a production security master implementation.

The objective is to establish a governed, source-independent enterprise understanding of financial instrument identity, reference data mastering and temporal identity resolution.

The eventual showcase will include a navigable architecture portal and a working identity resolution demonstrator using synthetic data. This foundation does not select an implementation technology or claim standards compliance.

## Architecture

- [Vision](architecture/vision.md)
- [Scope and open questions](architecture/scope.md)

Architecture, models and subsequent decisions will be maintained as version-controlled source. Standards alignment, proposed decisions and unresolved questions must remain distinguishable.

## Showcase

This repository publishes a proposed, independent architecture case study. It is not a production financial instrument master and does not claim standards conformance.

The static portal presents the architecture through:

- A business glossary and searchable model explorers
- Conceptual and logical relationship diagrams
- Identifier schemes and identification patterns
- Temporal and corporate-action architecture
- Architecture decisions, open questions and traceability
- Interactive identity resolution, bitemporal and financial instrument demonstrators

All fixture data is synthetic. Browser entitlement behaviour is illustrative, not a production security boundary.

## Repository structure

| Path | Purpose |
|---|---|
| `architecture/` | Vision, scope and architecture principles |
| `glossary/` | Proposed business vocabulary |
| `models/` | Conceptual and logical model sources |
| `identity/` | Identifier schemes, patterns and resolution concepts |
| `temporal/` | Bitemporal architecture and rules |
| `lifecycle/` | Corporate actions and instrument lifecycle |
| `examples/` | Synthetic identity and temporal scenarios |
| `decisions/` | Architecture decision register |
| `contracts/` | Proposed API contract |
| `demonstrator/` | Existing reference engines |
| `tests/` | Identity and temporal test suites |
| `tools/portal/` | Deterministic static portal build and validation |
| `docs/` | Generated GitHub Pages website |

## Validation and known limitations

The final local quality gate has:

- 44 identity tests passed, 0 failed, 1 unsupported scenario
- 106 temporal tests passed, 0 failed
- 44 repository structural checks passed, 0 failed, 1 known warning
- 20 generated pages, 0 portal validation errors or warnings

SCN-020 remains unsupported. AI-01 through AI-06, model gaps and external standards verification requirements remain documented in the portal. OpenAPI validation is structural only and does not establish conformance.

## Phase 07 portal

Build the generated GitHub Pages portal from the canonical artefacts:

```powershell
python tools/portal/build_portal.py
```

Architecture diagrams render offline in the browser using the locally hosted Mermaid 10.9.3 renderer (MIT license). Their authoritative definitions remain the Mermaid blocks in the architecture Markdown.

Verified local fallback on this machine:

```powershell
& "C:\Program Files\LibreOffice\program\python.exe" tools/portal/build_portal.py
& "C:\Program Files\LibreOffice\program\python.exe" tools/portal/validate_portal.py
& "C:\Program Files\LibreOffice\program\python.exe" -m http.server 8000 --directory docs
```

Validate the repository artefacts and generated portal:

```powershell
python tools/validate_repository.py
python tools/portal/validate_portal.py
```

Preview the generated site locally:

```powershell
python -m http.server 8000 --directory docs
```

Then open `http://localhost:8000/`. The generated `docs/` directory is publishable only because it contains copied synthetic demonstrator data and engines.
