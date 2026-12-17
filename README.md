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
| `glossary/` | Authoritative per-concept YAML and generated business glossary |
| `models/` | Authoritative granular conceptual YAML and logical model sources |
| `identity/` | Identifier schemes, patterns and resolution concepts |
| `temporal/` | Bitemporal architecture and rules |
| `lifecycle/` | Corporate actions and instrument lifecycle |
| `examples/` | Synthetic identity and temporal scenarios |
| `decisions/` | Architecture decision register |
| `contracts/` | Proposed API contract |
| `demonstrator/` | Existing reference engines |
| `tests/` | Identity and temporal test suites |
| `tools/portal/` | Deterministic static portal build and validation |
| `semantic/generated/` | Generated Phase 2A Turtle graph |
| `docs/` | Generated GitHub Pages website |

## Granular conceptual model sources

The individual YAML files under `glossary/concepts/`, `glossary/extensions/` and
`models/conceptual/{entities,relationships,generalisations,constraints,traceability}/`
are authoritative. Model metadata is maintained in `models/conceptual/model.yaml`.
Logical attributes remain within their existing logical entities.

The consolidated `models/conceptual/conceptual-model.json`, conceptual model
documentation and `glossary/business-glossary.md` are generated views. Do not edit
them or the generated `docs/` portal directly. Edit the YAML, templates under
`tools/templates/`, or portal sources as appropriate. Rebuild with
`python tools/compile_model.py` followed by `python tools/portal/build_portal.py`.
Use `python tools/compile_model.py --check` and
`python tools/portal/check_generated_portal.py` to detect stale generated files.

### Maintaining a concept, entity or relationship

1. **Add:** Choose a new, never-used ID (`CON-nnn`, `CE-nnn` or `CR-nnn`).
   Create `<ID>.yaml` in `glossary/concepts/`, `models/conceptual/entities/`
   or `models/conceptual/relationships/` respectively, using an existing file
   of that type as a guide. Include the required definition or relationship
   endpoints, cardinalities and relevant cross-references; set the glossary
   section and approval status for a concept. Add a corresponding template
   heading and placeholder if introducing a new glossary section.
2. **Modify:** Edit the owning YAML file without changing its ID. Update
   affected references, assumptions, traceability, documentation templates
   and Mermaid diagrams where applicable. Review proposed semantic changes
   through the normal architecture decision process.
3. **Retire:** Approve and document the retirement and any replacement in the
   relevant decision or traceability records. Find and resolve all references
   and dependent model, documentation, portal and test content before removing
   the source file. Do not reuse the ID; Git history preserves the old record.
4. **Regenerate and validate:** Run the compiler and portal build above, then
   the freshness checks, `python -m unittest tools.test_compile_model`,
   `python -m unittest discover -s tools/portal -p "test_*portal*.py"`,
   `python tools/validate_repository.py`, the identity and temporal Node
   suites, and `python tools/portal/validate_portal.py`. Review source and
   generated diffs together. CI runs these checks on pushes and pull requests.

The [migration standard](model-as-code-migration-standard.md) describes the
reusable approach for subsequent repositories.

## Semantic graph (Phase 2A)

Run `python -m tools.generate_semantics` to generate
`semantic/generated/ontology.ttl` from the glossary and conceptual YAML.
Use `python -m tools.generate_semantics --check` and
`python -m unittest tools.test_generate_semantics` to validate it. Do not edit
the Turtle file directly. The portal publishes its stable identifier-based URI
anchors under `semantic/`.

The graph contains glossary concepts, conceptual classes and explicitly
referenced object properties and subclass links. Relationship endpoints are
annotations, not global OWL domain or range axioms. The YAML remains
authoritative: cardinality constraints, logical/physical traceability, SHACL
and instance data are outside this phase. The portal publishes the Turtle graph,
identifier-based semantic URI anchors, catalogues and six build-time SPARQL
examples; it does not provide a live query service.

## Validation and known limitations

The final local quality gate has:

- 44 identity tests passed, 0 failed, 1 unsupported scenario
- 106 temporal tests passed, 0 failed
- 44 repository structural checks passed, 0 failed, 1 known warning
- 21 generated pages, 0 portal validation errors or warnings

SCN-020 remains unsupported. AI-01 through AI-06, model gaps and external standards verification requirements remain documented in the portal. OpenAPI validation is structural only and does not establish conformance.

## Phase 07 portal

Install the dependencies used by the model compiler and semantic generator:

```powershell
python -m pip install -r requirements.txt
```

Build the generated GitHub Pages portal from the canonical artefacts:

```powershell
python -m tools.generate_semantics
python tools/portal/build_portal.py
```

Architecture diagrams render offline in the browser using the locally hosted Mermaid 10.9.3 renderer (MIT license). Their authoritative definitions remain the Mermaid blocks in the architecture Markdown.
Conceptual diagram entities link to their stable `CE-nnn` definitions; entity
and glossary links support navigation in both directions and keyboard access.

Use a Python environment with the installed requirements for portal builds and
validation; the LibreOffice Python fallback may not include those dependencies.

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
