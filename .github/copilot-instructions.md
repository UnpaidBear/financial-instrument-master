# Copilot instructions

- Treat this repository as a model-as-code architecture case study, not a production security master.
- Develop conceptual and semantic models before logical or physical implementation. Keep architecture and models as version-controlled source.
- Explicitly distinguish established standards, proposed architecture decisions and unresolved questions. Do not claim standards compliance without evidence.
- Do not assume composite identification patterns are universally unique; specify namespace, resolution target and relevant context and time.
- Use synthetic examples only. Do not introduce client-specific or proprietary data.
- Keep architecture technology-neutral until implementation decisions are justified.
- Maintain traceability between concepts, models, architecture decisions, contracts and tests.
- Never manually edit generated artefacts: `models/conceptual/conceptual-model.json`, `models/conceptual/conceptual-model.md`, `glossary/business-glossary.md`, `semantic/generated/`, or any file in `docs/`. Edit the authoritative YAML, documentation templates or portal sources and regenerate the affected outputs.
- Follow the granular source procedures in the README and run the compiler freshness check, relevant tests and portal validation after changes.
- Inspect only necessary files and make targeted edits to conserve tokens. Do not perform unsolicited refactoring or create additional artifacts.
- Do not create commits automatically.
