#!/usr/bin/env python3
"""Generate the Phase 2A semantic graph from authoritative YAML sources."""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from pyshacl import validate as shacl_validate
from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import OWL, RDF, RDFS, SKOS
import yaml

from tools.compile_model import ROOT, load_yaml_files, validate_references


FIM = Namespace("https://unpaidbear.github.io/financial-instrument-master/semantic/#")
SH = Namespace("http://www.w3.org/ns/shacl#")
OUTPUT = ROOT / "semantic" / "generated" / "ontology.ttl"
TRACEABILITY_OUTPUT = ROOT / "semantic" / "generated" / "traceability.ttl"
SHAPES_OUTPUT = ROOT / "semantic" / "generated" / "shapes.ttl"
VALIDATION_RESULTS_OUTPUT = ROOT / "semantic" / "generated" / "validation-results.json"
MANIFEST_OUTPUT = ROOT / "semantic" / "generated" / "manifest.json"
LOGICAL_MODEL = ROOT / "models" / "logical" / "logical-model.json"
CARDINALITY_PATTERN = re.compile(r"^(?P<minimum>\d+)\.\.(?P<maximum>\d+|\*)$")

CONSTRAINT_DISPOSITIONS = {
    "CC-001": (
        "implemented",
        "Optional issuer, listing and trading-line relationships are represented by their explicit cardinality bounds.",
    ),
    "CC-002": (
        "implemented",
        "The optional listing relationship is represented by its explicit cardinality bounds.",
    ),
    "CC-003": (
        "unsupported",
        "Exactly-one-of across multiple relationship paths is not generated; its closed-world scope is not approved.",
    ),
    "CC-004": (
        "unsupported",
        "At-most-one-of across multiple subject paths is not generated; its closed-world scope is not approved.",
    ),
    "CC-005": (
        "unsupported",
        "Distinct relationship endpoints are not expressible by the supported cardinality and class mapping.",
    ),
    "CC-006": (
        "unsupported",
        "The modelling prohibition on direct underlying attributes is not generated as a validation rule.",
    ),
    "CC-007": (
        "unsupported",
        "No uniqueness shape is generated; the source explicitly states that uniqueness must not be assumed.",
    ),
    "CC-008": (
        "unsupported",
        "Identity separation is retained as source metadata and is not translated into an instance constraint.",
    ),
    "CC-009": (
        "unsupported",
        "Identity separation is retained as source metadata and is not translated into an instance constraint.",
    ),
    "CC-010": (
        "unsupported",
        "Namespace and identifier-target distinctions are not mapped to SHACL rules in this demonstrator.",
    ),
    "CC-011": (
        "unsupported",
        "Identity separation is retained as source metadata and is not translated into an instance constraint.",
    ),
    "CC-012": (
        "unsupported",
        "Country-of-risk assessment and provenance semantics are not generated as SHACL rules.",
    ),
}


def load_sources():
    directories = (
        ("concepts", "glossary/concepts", "CON"),
        ("extensions", "glossary/extensions", "PGX"),
        ("entities", "models/conceptual/entities", "CE"),
        ("relationships", "models/conceptual/relationships", "CR"),
        ("generalisations", "models/conceptual/generalisations", "CG"),
        ("constraints", "models/conceptual/constraints", "CC"),
    )
    sources = {}
    for collection, directory, prefix in directories:
        sources[collection] = load_yaml_files(ROOT / directory, prefix)
        if not sources[collection]:
            raise ValueError("No {} sources found in {}".format(collection, directory))
    return sources


def validate_sources(sources):
    seen = set()
    for records in sources.values():
        for record in records:
            if record["id"] in seen:
                raise ValueError("Duplicate source ID: " + record["id"])
            seen.add(record["id"])
    validate_references(sources)
    concepts = {item["id"] for item in sources["concepts"] + sources["extensions"]}
    for entity in sources["entities"]:
        for reference in entity.get("glossaryRefs", []):
            if reference not in concepts:
                raise ValueError(
                    "{} references unknown glossary concept {}".format(entity["id"], reference)
                )
    for relationship in sources["relationships"]:
        for reference in relationship.get("glossaryRefs", []):
            if reference not in concepts:
                raise ValueError(
                    "{} references unknown glossary concept {}".format(relationship["id"], reference)
                )
    for generalisation in sources["generalisations"]:
        for reference in generalisation.get("glossaryRefs", []):
            if reference not in concepts:
                raise ValueError(
                    "{} references unknown glossary concept {}".format(
                        generalisation["id"], reference
                    )
                )
    known_ids = seen | concepts
    for constraint in sources["constraints"]:
        for reference in constraint.get("appliesTo", []):
            if reference not in known_ids:
                raise ValueError(
                    "{} references unknown source element {}".format(constraint["id"], reference)
                )


def build_graph(sources):
    validate_sources(sources)
    graph = Graph()
    for prefix, namespace in (("fim", FIM), ("owl", OWL), ("rdf", RDF),
                              ("rdfs", RDFS), ("skos", SKOS)):
        graph.bind(prefix, namespace)

    for predicate in (
        "referencesConcept", "sourceEntity", "targetEntity", "approvalStatus",
        "groupParent", "groupChild",
    ):
        graph.add((FIM[predicate], RDF.type, OWL.AnnotationProperty))

    for collection, scheme_id, scheme_name in (
        ("concepts", "scheme-glossary", "Business glossary"),
        ("extensions", "scheme-extensions", "Proposed glossary extensions"),
    ):
        scheme = FIM[scheme_id]
        graph.add((scheme, RDF.type, SKOS.ConceptScheme))
        graph.add((scheme, SKOS.prefLabel, Literal(scheme_name)))
        for concept in sources[collection]:
            subject = FIM[concept["id"]]
            graph.add((subject, RDF.type, SKOS.Concept))
            graph.add((subject, SKOS.prefLabel, Literal(concept["name"])))
            graph.add((subject, SKOS.definition, Literal(concept["definition"])))
            graph.add((subject, SKOS.inScheme, scheme))
            graph.add((subject, FIM.approvalStatus, Literal(concept["status"])))
            if "semanticDistinctions" in concept:
                graph.add((subject, SKOS.scopeNote, Literal(concept["semanticDistinctions"])))

    for entity in sources["entities"]:
        subject = FIM[entity["id"]]
        graph.add((subject, RDF.type, OWL.Class))
        graph.add((subject, RDFS.label, Literal(entity["name"])))
        graph.add((subject, RDFS.comment, Literal(entity["definition"])))
        for reference in entity.get("glossaryRefs", []):
            graph.add((subject, FIM.referencesConcept, FIM[reference]))

    for relationship in sources["relationships"]:
        subject = FIM[relationship["id"]]
        graph.add((subject, RDF.type, OWL.ObjectProperty))
        graph.add((subject, RDFS.label, Literal(relationship["name"])))
        graph.add((subject, FIM.sourceEntity, FIM[relationship["from"]]))
        graph.add((subject, FIM.targetEntity, FIM[relationship["to"]]))

    for generalisation in sources["generalisations"]:
        for child in generalisation["children"]:
            graph.add((FIM[child], RDFS.subClassOf, FIM[generalisation["parent"]]))
        group = FIM[generalisation["id"]]
        graph.add((group, RDF.type, FIM.ConceptualGeneralisation))
        graph.add((group, RDFS.label, Literal(generalisation["name"])))
        graph.add((group, FIM.groupParent, FIM[generalisation["parent"]]))
        for child in generalisation["children"]:
            graph.add((group, FIM.groupChild, FIM[child]))
        for reference in generalisation.get("glossaryRefs", []):
            graph.add((group, FIM.referencesConcept, FIM[reference]))
    return graph


def render_graph(graph):
    text = graph.serialize(format="turtle")
    parsed = Graph().parse(data=text, format="turtle")
    if not graph.isomorphic(parsed):
        raise ValueError("Generated Turtle does not round-trip to the source graph")
    return "# Generated by tools.generate_semantics; do not edit.\n\n" + text.rstrip() + "\n"


def load_logical_model():
    with LOGICAL_MODEL.open("r", encoding="utf-8") as source:
        return json.load(source)


def expand_pattern_attributes(logical):
    patterns = {pattern["id"]: pattern for pattern in logical["attributePatterns"]}
    attributes = []
    for entity in logical["entities"]:
        entity_number = entity["id"].split("-", 1)[1]
        for pattern_id in entity.get("patterns", []):
            if pattern_id not in patterns:
                raise ValueError(
                    "{} references unknown attribute pattern {}".format(entity["id"], pattern_id)
                )
            pattern = patterns[pattern_id]
            for template in pattern["templateAttributes"]:
                attributes.append({
                    "id": "LA-%s-%s" % (entity_number, template["suffix"]),
                    "entityId": entity["id"],
                    "name": template["name"],
                    "definition": template["definition"],
                    "datatype": template["datatype"],
                    "optional": template["optional"],
                    "patternId": pattern_id,
                    "patternName": pattern["name"],
                    "patternDefinition": pattern["definition"],
                    "conceptualRefs": pattern.get("conceptualRefs", []),
                    "glossaryRefs": entity.get("glossaryRefs", []),
                    "principleRefs": entity.get("principleRefs", []),
                })
    return attributes


def validate_traceability_references(logical, sources):
    source_ids = {
        record["id"]
        for records in sources.values()
        for record in records
    }
    source_ids.update(
        re.findall(r"^## (PRN-\d{3})", (ROOT / "architecture" / "principles.md").read_text(
            encoding="utf-8"
        ), re.MULTILINE)
    )
    glossary_ids = {item["id"] for item in sources["concepts"] + sources["extensions"]}
    logical_ids = {entity["id"] for entity in logical["entities"]}
    attributes = list(logical["attributes"]) + expand_pattern_attributes(logical)
    attribute_ids = {attribute["id"] for attribute in attributes}
    if len(attribute_ids) != len(attributes):
        raise ValueError("Duplicate logical attribute ID")

    records = list(logical["entities"]) + attributes + list(logical["relationships"])
    for record in records:
        for field in ("conceptualRefs", "glossaryRefs"):
            for reference in record.get(field, []):
                if reference not in source_ids:
                    raise ValueError(
                        "{} references unknown {} source {}".format(
                            record["id"], field, reference
                        )
                    )
                if field == "glossaryRefs" and reference not in glossary_ids:
                    raise ValueError(
                        "{} references non-glossary source {}".format(record["id"], reference)
                    )
    for attribute in logical["attributes"]:
        if attribute["entityId"] not in logical_ids:
            raise ValueError(
                "{} references unknown logical entity {}".format(
                    attribute["id"], attribute["entityId"]
                )
            )
    for relationship in logical["relationships"]:
        for field in ("parentEntityId", "childEntityId"):
            if relationship[field] not in logical_ids:
                raise ValueError(
                    "{} references unknown logical entity {}".format(
                        relationship["id"], relationship[field]
                    )
                )
        if relationship["foreignKeyAttributeId"] not in attribute_ids:
            raise ValueError(
                "{} references unknown logical attribute {}".format(
                    relationship["id"], relationship["foreignKeyAttributeId"]
                )
            )


def add_source_references(graph, subject, record, conceptual_ids, glossary_ids):
    for field in ("conceptualRefs", "glossaryRefs"):
        for reference in record.get(field, []):
            graph.add((subject, FIM.sourceReference, Literal(field + ":" + reference)))
            if reference in conceptual_ids:
                graph.add((subject, FIM.referencesConceptual, FIM[reference]))
            elif reference in glossary_ids:
                graph.add((subject, FIM.referencesConcept, FIM[reference]))


def build_traceability_graph(logical, sources):
    validate_traceability_references(logical, sources)
    graph = Graph()
    graph.bind("fim", FIM)
    graph.bind("owl", OWL)
    graph.bind("rdf", RDF)
    graph.bind("rdfs", RDFS)
    for predicate in (
        "referencesConceptual", "hasAttribute", "attributeOf", "logicalDatatype",
        "isOptional", "sourceReference", "patternId",
    ):
        graph.add((FIM[predicate], RDF.type, OWL.AnnotationProperty))

    conceptual_ids = {
        record["id"]
        for collection in ("entities", "relationships", "generalisations", "constraints")
        for record in sources[collection]
    }
    glossary_ids = {item["id"] for item in sources["concepts"] + sources["extensions"]}

    for entity in logical["entities"]:
        subject = FIM[entity["id"]]
        graph.add((subject, RDF.type, FIM.LogicalEntity))
        graph.add((subject, RDFS.label, Literal(entity["name"])))
        graph.add((subject, RDFS.comment, Literal(entity["definition"])))
        add_source_references(graph, subject, entity, conceptual_ids, glossary_ids)

    attributes = list(logical["attributes"]) + expand_pattern_attributes(logical)
    for attribute in attributes:
        subject = FIM[attribute["id"]]
        owner = FIM[attribute["entityId"]]
        graph.add((subject, RDF.type, OWL.DatatypeProperty))
        graph.add((subject, RDFS.label, Literal(attribute["name"])))
        graph.add((subject, RDFS.comment, Literal(attribute["definition"])))
        graph.add((subject, FIM.attributeOf, owner))
        graph.add((subject, FIM.logicalDatatype, Literal(attribute["datatype"])))
        graph.add((subject, FIM.isOptional, Literal(attribute["optional"])))
        graph.add((subject, FIM.sourceReference, Literal("entityId:" + attribute["entityId"])))
        if attribute.get("patternId"):
            graph.add((subject, FIM.patternId, Literal(attribute["patternId"])))
        graph.add((owner, FIM.hasAttribute, subject))
        add_source_references(graph, subject, attribute, conceptual_ids, glossary_ids)
    return graph


def parse_cardinality(value, source_id, direction):
    match = CARDINALITY_PATTERN.fullmatch(value)
    if not match:
        raise ValueError(
            "{} has unsupported {} cardinality {}".format(source_id, direction, value)
        )
    minimum = int(match.group("minimum"))
    maximum_text = match.group("maximum")
    maximum = None if maximum_text == "*" else int(maximum_text)
    if maximum is not None and minimum > maximum:
        raise ValueError(
            "{} has invalid {} cardinality {}".format(source_id, direction, value)
        )
    return minimum, maximum


def constraint_coverage(sources):
    coverage = []
    for constraint in sources["constraints"]:
        status, reason = CONSTRAINT_DISPOSITIONS.get(
            constraint["id"],
            ("unsupported", "No approved SHACL mapping is defined for this constraint."),
        )
        coverage.append({
            "id": constraint["id"],
            "type": constraint["type"],
            "statement": constraint["statement"],
            "appliesTo": constraint.get("appliesTo", []),
            "status": status,
            "reason": reason,
        })
    return coverage


def build_shapes_graph(sources):
    validate_sources(sources)
    graph = Graph()
    graph.bind("fim", FIM)
    graph.bind("owl", OWL)
    graph.bind("rdf", RDF)
    graph.bind("rdfs", RDFS)
    graph.bind("sh", SH)
    for predicate in (
        "sourceRelationship", "sourceConstraint", "cardinalityDirection",
        "sourceCardinality", "constraintType", "constraintStatus",
        "constraintReason", "appliesTo",
    ):
        graph.add((FIM[predicate], RDF.type, OWL.AnnotationProperty))

    coverage = {item["id"]: item for item in constraint_coverage(sources)}
    for constraint in sources["constraints"]:
        subject = FIM[constraint["id"]]
        graph.add((subject, RDF.type, FIM.ConceptualConstraint))
        graph.add((subject, RDFS.label, Literal(constraint["statement"])))
        graph.add((subject, FIM.constraintType, Literal(constraint["type"])))
        graph.add((subject, FIM.constraintStatus, Literal(coverage[constraint["id"]]["status"])))
        graph.add((subject, FIM.constraintReason, Literal(coverage[constraint["id"]]["reason"])))
        for reference in constraint.get("appliesTo", []):
            graph.add((subject, FIM.appliesTo, FIM[reference]))

    for relationship in sources["relationships"]:
        for direction in ("forward", "inverse"):
            cardinality = relationship["cardinality"][direction]
            minimum, maximum = parse_cardinality(cardinality, relationship["id"], direction)
            inverse = direction == "inverse"
            source_class = relationship["to"] if inverse else relationship["from"]
            value_class = relationship["from"] if inverse else relationship["to"]
            shape = FIM["shape-%s-%s" % (relationship["id"], direction)]
            property_shape = FIM["property-shape-%s-%s" % (relationship["id"], direction)]
            graph.add((shape, RDF.type, SH.NodeShape))
            graph.add((shape, SH.targetClass, FIM[source_class]))
            graph.add((shape, SH.property, property_shape))
            graph.add((property_shape, RDF.type, SH.PropertyShape))
            if inverse:
                path = BNode("path-%s-inverse" % relationship["id"])
                graph.add((path, SH.inversePath, FIM[relationship["id"]]))
                graph.add((property_shape, SH.path, path))
            else:
                graph.add((property_shape, SH.path, FIM[relationship["id"]]))
            graph.add((property_shape, SH["class"], FIM[value_class]))
            graph.add((property_shape, FIM.sourceRelationship, FIM[relationship["id"]]))
            graph.add((property_shape, FIM.cardinalityDirection, Literal(direction)))
            graph.add((property_shape, FIM.sourceCardinality, Literal(cardinality)))
            graph.add((
                property_shape,
                SH.message,
                Literal("Source cardinality %s for %s (%s)." % (
                    cardinality, relationship["id"], direction
                )),
            ))
            if minimum:
                graph.add((property_shape, SH.minCount, Literal(minimum)))
            if maximum is not None:
                graph.add((property_shape, SH.maxCount, Literal(maximum)))
            for constraint in sources["constraints"]:
                if constraint["id"] in coverage and coverage[constraint["id"]]["status"] == "implemented":
                    if relationship["id"] in constraint.get("appliesTo", []):
                        graph.add((property_shape, FIM.sourceConstraint, FIM[constraint["id"]]))
    return graph


def synthetic_validation_results(sources):
    ontology = build_graph(sources)
    shapes = build_shapes_graph(sources)
    namespace = "urn:financial-instrument-master:synthetic:"

    def instance_graph(parties=0, wrong_class=False):
        graph = Graph()
        issuer_node = URIRef(namespace + "issuer")
        graph.add((issuer_node, RDF.type, FIM["CE-012"]))
        for index in range(parties):
            party = URIRef(namespace + "party-" + str(index + 1))
            graph.add((party, RDF.type, FIM["CE-001"] if wrong_class else FIM["CE-013"]))
            graph.add((issuer_node, FIM["CR-002"], party))
        return graph

    inverse_excess = Graph()
    shared_party = URIRef(namespace + "shared-party")
    inverse_excess.add((shared_party, RDF.type, FIM["CE-013"]))
    for index in (1, 2):
        issuer_node = URIRef(namespace + "inverse-issuer-" + str(index))
        inverse_excess.add((issuer_node, RDF.type, FIM["CE-012"]))
        inverse_excess.add((issuer_node, FIM["CR-002"], shared_party))

    fixtures = (
        ("valid mandatory relationship", instance_graph(parties=1), True),
        ("missing mandatory relationship", instance_graph(), False),
        ("excess cardinality", instance_graph(parties=2), False),
        ("excess inverse cardinality", inverse_excess, False),
        ("incorrect target class", instance_graph(parties=1, wrong_class=True), False),
    )
    shapes_conform, _, _ = shacl_validate(
        Graph(),
        shacl_graph=shapes,
        ont_graph=ontology,
        inference="rdfs",
        meta_shacl=True,
    )
    if not shapes_conform:
        raise ValueError("Generated SHACL shapes fail SHACL meta-validation")

    cases = []
    for name, data_graph, expected in fixtures:
        conforms, report_graph, _ = shacl_validate(
            data_graph,
            shacl_graph=shapes,
            ont_graph=ontology,
            inference="rdfs",
            abort_on_first=False,
        )
        results = []
        for result in report_graph.subjects(RDF.type, SH.ValidationResult):
            path = report_graph.value(result, SH.resultPath)
            value = report_graph.value(result, SH.value)
            component = report_graph.value(result, SH.sourceConstraintComponent)
            source_shape = report_graph.value(result, SH.sourceShape)
            results.append({
                "focusNode": str(report_graph.value(result, SH.focusNode)),
                "path": "" if path is None else str(path),
                "value": "" if value is None else str(value),
                "constraintComponent": "" if component is None else str(component).rsplit("#", 1)[-1],
                "sourceShape": "" if source_shape is None else str(source_shape),
            })
        results.sort(key=lambda result: (
            result["focusNode"], result["path"], result["value"],
            result["constraintComponent"], result["sourceShape"],
        ))
        if conforms != expected:
            raise ValueError(
                "Synthetic SHACL case {!r} expected conforms={}, got {}".format(
                    name, expected, conforms
                )
            )
        cases.append({
            "name": name,
            "expectedConforms": expected,
            "conforms": bool(conforms),
            "violationCount": len(results),
            "violations": results,
        })

    coverage = constraint_coverage(sources)
    unsupported = [item for item in coverage if item["status"] == "unsupported"]
    return {
        "engine": "pySHACL",
        "scope": (
            "Synthetic instance graphs validated against generated conceptual classes and shapes. "
            "Counts apply only to explicit values in each fixture; absence in incomplete production "
            "data is not treated as a business breach."
        ),
        "cases": cases,
        "constraintCoverage": coverage,
        "unsupportedConstraints": unsupported,
        "physicalDataProductMappings": {
            "count": 0,
            "reason": "No authoritative physical data-product source exists in this repository.",
        },
        "externalOntologyAlignment": {
            "status": "not implemented or validated",
            "reason": "No external ontology mappings are asserted.",
        },
    }


def source_revision(paths=None, root=ROOT):
    if paths is None:
        paths = [
            path
            for directory in (
                "glossary/concepts",
                "glossary/extensions",
                "models/conceptual/entities",
                "models/conceptual/relationships",
                "models/conceptual/generalisations",
                "models/conceptual/constraints",
            )
            for path in (root / directory).glob("*.yaml")
        ]
        paths.extend((
            root / "models/conceptual/model.yaml",
            LOGICAL_MODEL,
            root / "architecture" / "principles.md",
        ))
    digest = hashlib.sha256()
    for path in sorted(paths, key=lambda item: item.relative_to(root).as_posix()):
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(b"\0")
        normalized_text = path.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
        digest.update(normalized_text.encode("utf-8"))
        digest.update(b"\0")
    return "sha256:" + digest.hexdigest()


def render_json(value):
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def render_outputs():
    sources = load_sources()
    validate_sources(sources)
    logical = load_logical_model()
    validate_traceability_references(logical, sources)
    ontology = build_graph(sources)
    traceability = build_traceability_graph(logical, sources)
    shapes = build_shapes_graph(sources)
    validation = synthetic_validation_results(sources)
    concept_count = len(sources["concepts"]) + len(sources["extensions"])
    expanded_attributes = expand_pattern_attributes(logical)
    model_metadata = yaml.safe_load(
        (ROOT / "models" / "conceptual" / "model.yaml").read_text(encoding="utf-8")
    )
    manifest = {
        "namespace": str(FIM),
        "generator": "tools.generate_semantics",
        "sourceRevision": source_revision(),
        "sourceVersions": {
            "conceptual": model_metadata.get("version"),
            "logical": logical["model"].get("version"),
        },
        "metrics": {
            "glossaryConcepts": concept_count,
            "conceptualEntities": len(sources["entities"]),
            "conceptualRelationships": len(sources["relationships"]),
            "logicalEntities": len(logical["entities"]),
            "explicitLogicalAttributes": len(logical["attributes"]),
            "patternExpandedAttributes": len(expanded_attributes),
            "logicalAttributes": len(logical["attributes"]) + len(expanded_attributes),
            "nodeShapes": len(list(shapes.subjects(RDF.type, SH.NodeShape))),
            "propertyShapes": len(list(shapes.subjects(RDF.type, SH.PropertyShape))),
            "unsupportedConstraints": len(validation["unsupportedConstraints"]),
            "physicalDataProductMappings": 0,
        },
        "generatedFiles": [
            OUTPUT.name,
            TRACEABILITY_OUTPUT.name,
            SHAPES_OUTPUT.name,
            VALIDATION_RESULTS_OUTPUT.name,
            MANIFEST_OUTPUT.name,
        ],
    }
    return {
        OUTPUT: render_graph(ontology),
        TRACEABILITY_OUTPUT: render_graph(traceability),
        SHAPES_OUTPUT: render_graph(shapes),
        VALIDATION_RESULTS_OUTPUT: render_json(validation),
        MANIFEST_OUTPUT: render_json(manifest),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if generated Turtle is stale")
    args = parser.parse_args()
    outputs = render_outputs()
    if args.check:
        stale = [
            path.as_posix()
            for path, content in outputs.items()
            if not path.is_file() or path.read_text(encoding="utf-8") != content
        ]
        if stale:
            print("Generated semantic artefacts are missing or stale: " + ", ".join(stale), file=sys.stderr)
            return 1
        print("Generated semantic artefacts are current.")
    else:
        for path, content in outputs.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("w", encoding="utf-8", newline="\n") as output:
                output.write(content)
        print("Generated semantic ontology, traceability, shapes, validation results and manifest.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
