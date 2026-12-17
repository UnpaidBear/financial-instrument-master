# Model-as-code migration standard

Use this as a migration baseline, adapting paths to existing repository
conventions without changing meaning or published URLs.

## Structure and naming

- Keep one human-maintained YAML file per business concept, conceptual entity,
  relationship, generalisation and constraint. Keep logical attributes inside
  their owning logical entity; maintain proposed extensions separately.
- Group by purpose, for example `glossary/concepts/`, `glossary/extensions/`
  and `models/conceptual/{entities,relationships,generalisations,constraints}/`.
  Keep model metadata and traceability in explicit authoritative sources.
- Name each file `<stable-ID>.yaml` and match its internal `id`. Retain existing
  identifier formats and explicit cross-references. Never renumber or reuse
  an ID, including after retirement.

## Authority and generation

- Establish one authoritative source for each independently governed item.
  Identify generated JSON, documentation and portal outputs as non-authoritative.
  Keep narrative and diagrams in authoritative templates where needed.
- Compile granular sources in stable order into existing consumer paths. Generate
  documentation and portal outputs from those sources and templates; do not
  manually edit generated files. Preserve approval status, constraints,
  cardinalities, definitions and traceability.
- Provide a non-mutating freshness check and run it in CI. Where a portal embeds
  build timestamps, exclude only those timestamps from freshness comparison.

## Interactive model navigation

- Generate clickable, keyboard-accessible diagram entities from authoritative
  model references. Link each entity to its definition using its stable ID as
  a bookmarkable URL fragment; do not infer relationships from display labels.
- Generate bidirectional links between business concepts and conceptual
  entities. Where authoritative references exist, link onwards to logical
  models and attributes, and to physical data products; do not invent mappings.
- Apply consistent identifier anchors, link behaviour and accessible focus across
  architecture portals, retaining existing URLs, layouts and styling.
- Automatically validate link targets, fragments, mappings and reverse links,
  including links created when diagrams render. Test keyboard navigation and
  fail validation for missing or incorrect references.

The Financial Instrument Master is the reference pattern: its
[portal generator](tools/portal/build_portal.py) derives entity and glossary
links from the compiled authoritative sources; its
[Mermaid renderer](tools/portal/assets/mermaid-renderer.js) adds diagram links;
and its [portal validator](tools/portal/validate_portal.py) checks mappings and
targets. See the [live conceptual model](https://unpaidbear.github.io/financial-instrument-master/conceptual-model.html).
Physical data-product navigation is required where such references exist; it is
not demonstrated by this pilot.

## Semantic generation and publication

- Generate RDFLib Turtle from authoritative glossary, conceptual and logical
  sources: SKOS concepts, OWL conceptual classes and relationship properties,
  RDFS subclass links, and traceability resources for logical entities and
  attributes. Keep concepts distinct from classes and instances. Generate
  cross-layer links only from explicit source references; preserve source IDs
  and approval status.
- Derive stable semantic URIs from existing identifiers. Publish the generated
  Turtle and a dereferenceable namespace with catalogue anchors, linking both
  ways to the existing portal. Treat endpoint references as annotations unless
  stronger axioms are explicitly approved.
- Generate SHACL cardinality and target-class shapes only from explicit,
  supported relationship bounds. Validate synthetic instances with pySHACL;
  report every unsupported conceptual constraint and do not infer business
  rules, uniqueness or closed-world facts from incomplete data.
- Execute demonstration SPARQL against the assembled generated graph during
  the portal build and display actual results. Publish downloadable ontology,
  traceability, shapes and validation results. Validate references,
  deterministic generation, source equivalence, URI anchors and bidirectional
  links in CI. Map logical datatypes to XSD only after approving a
  representation profile; create physical mappings only from authoritative
  physical sources. Do not claim external ontology alignment unless it has
  been implemented and validated.

The Financial Instrument Master reference uses
[generate_semantics.py](tools/generate_semantics.py),
[semantic_portal.py](tools/portal/semantic_portal.py) and the existing portal
build and validation workflow. Its current SHACL demonstrator is limited to
explicit conceptual cardinalities and synthetic data; unsupported rules are
listed in the validation report. SPARQL is executed at build time. Graph
databases and live SPARQL services are not part of this pattern.

## Validation and equivalence

- Capture the clean baseline, model content and existing validation results.
  Compare parsed reconstructed models and glossary definitions to that baseline;
  investigate every difference, allowing only explicitly reviewed non-semantic
  source-authority metadata changes.
- Validate identifiers, cross-references and existing consumers; run compiler
  tests, repository validation, portal build and link checks. Confirm generated
  output is reproducible and stale or missing output fails CI.
- Record existing warnings and unsupported scenarios separately from regressions.
  Preserve published navigation, links and presentation.

## Git and AI-assisted development

- Start from a clean baseline on a dedicated branch. Review source and generated
  diffs together; commit a coherent migration only after validation. Merge and
  publish only with approval, and verify the live portal afterwards.
- In repository Copilot instructions, identify authoritative sources and
  explicitly prohibit manual edits to generated artefacts. AI-assisted changes
  must preserve identifiers and semantics, regenerate outputs and run the same
  checks as human changes.
- Approve and document retirements, resolve dependent references and never reuse
  retired identifiers. Rely on Git history for recoverability.
