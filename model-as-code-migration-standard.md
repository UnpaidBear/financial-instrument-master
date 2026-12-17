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
