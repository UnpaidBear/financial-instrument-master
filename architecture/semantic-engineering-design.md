# Semantic engineering design

Status: implemented as a synthetic, static-portal demonstrator. Generated
artefacts and validation results are checked in CI and published with the
existing portal. The business models remain proposed; external ontology
alignment, physical data-product mappings and a live SPARQL service are not
implemented.

## Scope and principles

Generate RDF as Turtle from authoritative sources, not manually maintained
ontology files. The pilot's conceptual elements and glossary are granular YAML;
the logical model remains authoritative JSON. The existing compiler and portal
consume these sources and remain in place. No physical data-product source is
present in this pilot: generate physical traceability only when an authoritative
source and explicit references become available.

Keep three resource kinds distinct: `CON`/`PGX` are SKOS *concepts* describing
vocabulary; `CE` are OWL *classes* describing kinds of things; real instruments
and other data records are *instances*. A concept-to-class reference is
traceability, not `owl:sameAs`, `owl:equivalentClass` or an instance assertion.
Logical model elements describe the design; do not treat logical entities as
equivalent to conceptual classes or foreign-key identifiers as object links.

## URI and version policy

Namespace: `https://unpaidbear.github.io/financial-instrument-master/semantic/`.
Use fragment identifiers derived verbatim from existing stable IDs, for example
`.../semantic/#CON-001`, `#CE-001`, `#CR-001`, `#LE-013` and `#LA-013-01`.
Generate a landing page at the base with corresponding anchors so these HTTP
URIs are dereferenceable and link back to existing portal definitions. The
static portal provides dereferenceable pages; no runtime resolver is provided.
Never reassign identifiers; publish version and source revision in a generated
manifest. Stable term URIs survive model revisions; immutable release snapshots
are separately versioned and do not replace them.

Use stable namespace IDs with reserved prefixes such as `shape-` and
`property-shape-`; they cannot collide with source IDs. SHACL inverse paths use
deterministically named blank nodes because SHACL path expressions are anonymous.
Do not derive business instance URIs from class or concept IDs.

## Mapping specification

`fim:` below denotes the published namespace. Custom traceability predicates are
generated vocabulary terms documenting source references, not semantic
equivalence or asserted business facts.

| Authoritative source | Generated representation (demonstrator subset) | Guardrails |
|---|---|---|
| `CON-nnn`, `PGX-nnn` YAML | `skos:Concept`, `skos:prefLabel`, `skos:definition`, `skos:inScheme`; generated glossary `skos:ConceptScheme` | Preserve ID, status and distinctions as annotations; distinguish proposed extensions and do not infer `skos:broader`. |
| `CE-nnn` YAML | `owl:Class`, `rdfs:label`, definition and status annotations | Preserve assumptions; `isAbstract` is metadata, not an OWL prohibition on direct instances. |
| Entity `glossaryRefs` | `fim:referencesConcept` from `CE` to `CON`/`PGX` | Emit only explicit source references. Reverse portal links are generated from these same references, not additional business assertions. |
| `CG-nnn` parent and children | Each child `rdfs:subClassOf` parent; retain `CG` ID, discriminator, completeness, disjointness and assumptions as provenance annotations | No disjointness for overlapping groups; incomplete groups are not exhaustive. Do not generate disjointness or covering axioms without an explicitly approved, unambiguous mapping. |
| `CR-nnn` relationship | `owl:ObjectProperty` with name, inverse name, source/target IDs, cardinalities and assumptions as metadata | A property denotes the stated direction. Do not globally assert `rdfs:domain`/`rdfs:range`, an inverse property or functionality merely from labels or scoped cardinalities. |
| `LE` and `LA` in logical JSON, including pattern-derived attributes | Logical design resources and `LA` `owl:DatatypeProperty` terms with owner, definition, datatype, optionality and explicit source references | Expand patterns with the existing portal/compiler logic and stable generated `LA` IDs. Do not assert a global OWL datatype range for unresolved or technology-neutral types. |
| `conceptualRefs`, `glossaryRefs`, `traceability` and explicit physical references | Typed source-reference annotations between the referenced IDs, retaining the original reference type and direction | A reference is not proof of equivalence or implementation. No physical mappings without an authoritative explicit source. |
| `CR` cardinalities and machine-interpretable constraints | Named SHACL node/property shapes, with source IDs and validation scope recorded | Generate only lossless, approved mappings; preserve every other constraint and its ID as documented metadata, with an explicit unsupported report. Never silently omit or strengthen it. |

For `CR-001`, `forward: 0..1` maps to a property shape targeting
`fim:CE-001` with `sh:path fim:CR-001`, `sh:maxCount 1` and
`sh:class fim:CE-012`; no `sh:minCount` is imposed. Its `inverse: 0..*`
adds no count restriction. Positive inverse bounds, when applicable, require a
SHACL inverse path targeting the *to* class. Bounds are counted over explicit
values in the nominated instance graph; SHACL class checks use declared type
and subclass information. Validation uses a declared, sufficiently complete
data scope; absence in an incomplete graph is not proof of a business breach.
Do not implement `CC-003` exactly-one-of or temporal/candidate-key rules until
their representation and closed-world scope have been explicitly approved.
`CC-007` must never be translated into uniqueness.

Datatype mappings and any SHACL datatype or required-value constraints require
an approved representation profile. In particular, logical `Identifier`,
`Code` and `Timestamp` are not assumed to be specific XSD types; preserve
unresolved business-time granularity. Report unsupported mappings rather than
manufacturing constraints.

## Generation, validation and portal

```text
glossary/concepts/*.yaml, glossary/extensions/*.yaml
models/conceptual/{model.yaml,entities,relationships,generalisations,constraints,traceability}/*
models/logical/logical-model.json
    -> existing compiler and validated model inputs
    -> tools/generate_semantics.py and pySHACL synthetic validation
    -> semantic/generated/{ontology.ttl,traceability.ttl,shapes.ttl,validation-results.json,manifest.json}
    -> existing portal build -> docs/semantic/ and existing entity/glossary links
```

The semantic files, manifest and landing page are generated outputs; keep no
hand-edited copies. Generate from a consistent source snapshot, using stable
ordering, deterministic helper IDs and pinned tooling. The manifest identifies
the source snapshot with a SHA-256 digest and records model versions. A single
graph is assembled for build-time SPARQL; no runtime SPARQL service is required.
The portal links to downloadable ontology, traceability, shape and validation
outputs and retains existing `CE`/`CON`/`LE`/`LA` anchors and navigation.
SHACL currently covers only explicit relationship cardinality bounds and target
classes. Other conceptual constraints remain reported as unsupported metadata.

Keep generated ontology and shapes separate from instance datasets. SHACL
checks run against explicitly selected, synthetic instance fixtures plus the
declared schema graph; do not validate the ontology itself as instance data.
Avoid network imports and assumptions about external standards or licences.

## Example SPARQL queries

Against the assembled generated graph:

```sparql
PREFIX fim: <https://unpaidbear.github.io/financial-instrument-master/semantic/#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?child ?label WHERE {
  ?child rdfs:subClassOf fim:CE-001 ; rdfs:label ?label .
}
```

```sparql
PREFIX fim: <https://unpaidbear.github.io/financial-instrument-master/semantic/#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
SELECT ?entity ?concept ?definition WHERE {
  ?entity fim:referencesConcept ?concept .
  ?concept a skos:Concept ; skos:definition ?definition .
}
```

```sparql
PREFIX fim: <https://unpaidbear.github.io/financial-instrument-master/semantic/#>
SELECT ?logicalEntity ?attribute WHERE {
  ?logicalEntity fim:referencesConceptual fim:CE-001 ;
                 fim:hasAttribute ?attribute .
}
```

`fim:referencesConceptual` preserves explicit logical `conceptualRefs`;
`fim:hasAttribute` represents the explicit logical owner, including expanded
pattern attributes. Queries return only asserted reference links unless a caller
explicitly selects an entailment regime.

## Acceptance criteria

1. Generated Turtle parses, is deterministic and isomorphic across clean builds;
   manifest records source revision, versions and unsupported mappings. Freshness
   and parser checks run in CI.
2. Compare generated IDs, labels, definitions, statuses, references, hierarchy,
   cardinalities and constraint coverage with their authoritative sources; no
   new equivalence, disjointness, completeness, uniqueness or business facts.
3. Test SHACL with valid, missing, excess, wrong-class and inverse-cardinality
   synthetic cases; document scope and unimplemented constraints explicitly.
   Validate instance graphs separately from ontology and glossary graphs.
4. Execute the example SPARQL queries against generated files; verify results
   against source IDs, including pattern-expanded attributes.
5. Resolve every generated URI/anchor locally; validate links in both directions
   and keyboard navigation. Preserve existing portal URLs and presentation.
6. Preserve current repository and demonstrator test results; review any new
   warnings, proposed type mappings and unsupported constraints before release.

## Estimate and decisions

The timeboxed demonstrator implements a bounded subset: explicit relationship
cardinalities, synthetic pySHACL cases, logical entity/attribute traceability
and build-time SPARQL. The broader mapping/profile approval and semantic review
described above remain future work; no physical-model sources or external
ontology reconciliation are assumed.

The namespace base and relationship-cardinality mappings are established for
this static demonstrator. Broader semantic migrations require explicit approval
of a logical datatype profile, SHACL data scope and exact constraint mappings.
If source information cannot support a lossless mapping, retain it as metadata
and flag it for review.
