import contextlib
import copy
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from rdflib import BNode, Graph, Literal
from rdflib.namespace import OWL, RDF, RDFS, SKOS

from tools import generate_semantics as semantic
from tools.portal import semantic_portal


class GenerateSemanticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = semantic.load_sources()
        cls.graph = semantic.build_graph(cls.sources)

    def test_graph_represents_exact_source_entities_relationships_and_references(self):
        fim = semantic.FIM
        self.assertEqual(
            set(self.graph.subjects(RDF.type, SKOS.Concept)),
            {fim[item["id"]] for item in self.sources["concepts"] + self.sources["extensions"]},
        )
        self.assertEqual(
            set(self.graph.subjects(RDF.type, OWL.Class)),
            {fim[item["id"]] for item in self.sources["entities"]},
        )
        self.assertEqual(
            set(self.graph.subjects(RDF.type, OWL.ObjectProperty)),
            {fim[item["id"]] for item in self.sources["relationships"]},
        )
        self.assertEqual(
            set(self.graph.subject_objects(fim.referencesConcept)),
            {
                (fim[record["id"]], fim[ref])
                for collection in ("entities", "generalisations")
                for record in self.sources[collection]
                for ref in record.get("glossaryRefs", [])
            },
        )
        self.assertEqual(
            set(self.graph.subject_objects(RDFS.subClassOf)),
            {(fim[child], fim[group["parent"]]) for group in self.sources["generalisations"]
             for child in group["children"]},
        )
        for relationship in self.sources["relationships"]:
            subject = fim[relationship["id"]]
            self.assertEqual(list(self.graph.objects(subject, RDFS.label)), [Literal(relationship["name"])])
            self.assertEqual(list(self.graph.objects(subject, fim.sourceEntity)), [fim[relationship["from"]]])
            self.assertEqual(list(self.graph.objects(subject, fim.targetEntity)), [fim[relationship["to"]]])
        for entity in self.sources["entities"]:
            subject = fim[entity["id"]]
            self.assertEqual(list(self.graph.objects(subject, RDFS.label)), [Literal(entity["name"])])
            self.assertEqual(list(self.graph.objects(subject, RDFS.comment)), [Literal(entity["definition"])])
        for collection, scheme in (("concepts", fim["scheme-glossary"]),
                                   ("extensions", fim["scheme-extensions"])):
            for concept in self.sources[collection]:
                subject = fim[concept["id"]]
                self.assertEqual(list(self.graph.objects(subject, SKOS.inScheme)), [scheme])
                self.assertEqual(list(self.graph.objects(subject, SKOS.prefLabel)), [Literal(concept["name"])])
                self.assertEqual(list(self.graph.objects(subject, SKOS.definition)), [Literal(concept["definition"])])
                self.assertEqual(list(self.graph.objects(subject, fim.approvalStatus)), [Literal(concept["status"])])
                if "semanticDistinctions" in concept:
                    self.assertEqual(list(self.graph.objects(subject, SKOS.scopeNote)),
                                     [Literal(concept["semanticDistinctions"])])
        for predicate in (OWL.sameAs, OWL.equivalentClass, OWL.disjointWith,
                          OWL.inverseOf, RDFS.domain, RDFS.range):
            self.assertEqual(list(self.graph.triples((None, predicate, None))), [])
        self.assertEqual(list(self.graph.subjects(RDF.type, OWL.FunctionalProperty)), [])

    def test_rejects_duplicate_and_unknown_references(self):
        sources = copy.deepcopy(self.sources)
        sources["entities"].append(copy.deepcopy(sources["entities"][0]))
        with self.assertRaisesRegex(ValueError, "Duplicate source ID"):
            semantic.build_graph(sources)
        sources = copy.deepcopy(self.sources)
        sources["entities"][0]["glossaryRefs"].append("CON-999")
        with self.assertRaisesRegex(ValueError, "unknown glossary concept CON-999"):
            semantic.build_graph(sources)
        sources = copy.deepcopy(self.sources)
        sources["relationships"][0]["to"] = "CE-999"
        with self.assertRaisesRegex(ValueError, "unknown entity CE-999"):
            semantic.build_graph(sources)
        sources = copy.deepcopy(self.sources)
        sources["generalisations"][0]["children"].append("CE-999")
        with self.assertRaisesRegex(ValueError, "unknown entities CE-999"):
            semantic.build_graph(sources)

    def test_shapes_map_explicit_forward_and_inverse_cardinalities(self):
        shapes = semantic.build_shapes_graph(self.sources)
        sh = semantic.SH

        forward = semantic.FIM["shape-CR-001-forward"]
        forward_property = semantic.FIM["property-shape-CR-001-forward"]
        self.assertEqual(list(shapes.objects(forward, sh.targetClass)), [semantic.FIM["CE-001"]])
        self.assertEqual(list(shapes.objects(forward_property, sh.path)), [semantic.FIM["CR-001"]])
        self.assertEqual(list(shapes.objects(forward_property, sh["class"])), [semantic.FIM["CE-012"]])
        self.assertEqual(list(shapes.objects(forward_property, sh.minCount)), [])
        self.assertEqual(list(shapes.objects(forward_property, sh.maxCount)), [Literal(1)])

        inverse = semantic.FIM["shape-CR-002-inverse"]
        inverse_property = semantic.FIM["property-shape-CR-002-inverse"]
        inverse_path = next(shapes.objects(inverse_property, sh.path))
        self.assertEqual(list(shapes.objects(inverse, sh.targetClass)), [semantic.FIM["CE-013"]])
        self.assertIsInstance(inverse_path, BNode)
        self.assertEqual(list(shapes.objects(inverse_path, sh.inversePath)), [semantic.FIM["CR-002"]])
        self.assertEqual(list(shapes.objects(inverse_property, sh.maxCount)), [Literal(1)])

        self.assertEqual(len(list(shapes.subjects(RDF.type, sh.NodeShape))), 102)
        coverage = semantic.constraint_coverage(self.sources)
        self.assertEqual({item["id"] for item in coverage if item["status"] == "unsupported"},
                         {"CC-003", "CC-004", "CC-005", "CC-006", "CC-007",
                          "CC-008", "CC-009", "CC-010", "CC-011", "CC-012"})

    def test_pyshacl_reports_valid_missing_excess_and_wrong_class_fixtures(self):
        results = semantic.synthetic_validation_results(self.sources)
        self.assertEqual(
            {case["name"]: case["conforms"] for case in results["cases"]},
            {
                "valid mandatory relationship": True,
                "missing mandatory relationship": False,
                "excess cardinality": False,
                "excess inverse cardinality": False,
                "incorrect target class": False,
            },
        )
        cases = {case["name"]: case for case in results["cases"]}
        self.assertEqual(cases["missing mandatory relationship"]["violations"][0]["constraintComponent"],
                         "MinCountConstraintComponent")
        self.assertEqual(cases["excess cardinality"]["violations"][0]["constraintComponent"],
                         "MaxCountConstraintComponent")
        self.assertEqual(cases["excess inverse cardinality"]["violations"][0]["constraintComponent"],
                         "MaxCountConstraintComponent")
        self.assertEqual(cases["incorrect target class"]["violations"][0]["constraintComponent"],
                         "ClassConstraintComponent")
        self.assertEqual(results["physicalDataProductMappings"]["count"], 0)
        self.assertEqual(results["externalOntologyAlignment"]["status"], "not implemented or validated")

    def test_logical_traceability_matches_explicit_references_and_expands_patterns(self):
        logical = semantic.load_logical_model()
        graph = semantic.build_traceability_graph(logical, self.sources)
        fim = semantic.FIM
        self.assertEqual(
            len(list(graph.subjects(RDF.type, fim.LogicalEntity))),
            len(logical["entities"]),
        )
        expected_attributes = len(logical["attributes"]) + len(semantic.expand_pattern_attributes(logical))
        self.assertEqual(
            len(list(graph.subjects(RDF.type, OWL.DatatypeProperty))),
            expected_attributes,
        )

        records = (
            list(logical["entities"])
            + list(logical["attributes"])
            + semantic.expand_pattern_attributes(logical)
        )
        conceptual_ids = {
            record["id"]
            for collection in ("entities", "relationships", "generalisations", "constraints")
            for record in self.sources[collection]
        }
        glossary_ids = {item["id"] for item in self.sources["concepts"] + self.sources["extensions"]}
        expected_conceptual = {
            (fim[record["id"]], fim[reference])
            for record in records
            for field in ("conceptualRefs", "glossaryRefs")
            for reference in record.get(field, [])
            if reference in conceptual_ids
        }
        expected_glossary = {
            (fim[record["id"]], fim[reference])
            for record in records
            for field in ("conceptualRefs", "glossaryRefs")
            for reference in record.get(field, [])
            if reference in glossary_ids
        }
        self.assertEqual(set(graph.subject_objects(fim.referencesConceptual)), expected_conceptual)
        self.assertEqual(set(graph.subject_objects(fim.referencesConcept)), expected_glossary)
        self.assertIn((fim["LE-013"], fim["CE-001"]), set(graph.subject_objects(fim.referencesConceptual)))
        self.assertIn((fim["LE-013"], fim["CON-001"]), set(graph.subject_objects(fim.referencesConcept)))
        self.assertIn((fim["LE-013"], fim["LA-013-P01"]), set(graph.subject_objects(fim.hasAttribute)))

        combined = semantic.build_graph(self.sources) + graph + semantic.build_shapes_graph(self.sources)
        query_results = semantic_portal.query_results(combined)
        self.assertTrue(any(str(row[6]) == str(fim["LA-013-P01"]) for row in query_results[-1][3]))
        for predicate in (
            OWL.sameAs, OWL.equivalentClass, OWL.disjointWith, OWL.inverseOf,
            RDFS.domain, RDFS.range,
        ):
            self.assertEqual(list(combined.triples((None, predicate, None))), [])

        invalid = copy.deepcopy(logical)
        invalid["entities"][0]["conceptualRefs"].append("CE-999")
        with self.assertRaisesRegex(ValueError, "unknown conceptualRefs source CE-999"):
            semantic.validate_traceability_references(invalid, self.sources)

    def test_turtle_is_valid_fresh_and_deterministic_across_processes(self):
        first = semantic.render_graph(self.graph)
        self.assertEqual(set(Graph().parse(data=first, format="turtle")), set(self.graph))
        self.assertEqual(semantic.OUTPUT.read_text(encoding="utf-8"), first)
        code = ("from tools.generate_semantics import build_graph, load_sources, render_graph; "
                "print(render_graph(build_graph(load_sources())), end='')")
        for seed in ("1", "123"):
            env = dict(os.environ, PYTHONHASHSEED=seed, PYTHONIOENCODING="utf-8")
            output = subprocess.check_output(
                [sys.executable, "-c", code], cwd=semantic.ROOT, env=env, encoding="utf-8"
            )
            self.assertEqual(output, first)
        all_outputs = semantic.render_outputs()
        for path, content in all_outputs.items():
            self.assertEqual(path.read_text(encoding="utf-8"), content)
        digest_code = """import hashlib
from tools.generate_semantics import (
    build_graph, build_shapes_graph, build_traceability_graph, load_logical_model,
    load_sources, render_graph,
)
sources = load_sources()
logical = load_logical_model()
graphs = (
    build_graph(sources),
    build_traceability_graph(logical, sources),
    build_shapes_graph(sources),
)
content = ''.join(render_graph(graph) for graph in graphs)
print(hashlib.sha256(content.encode('utf-8')).hexdigest())
"""
        digests = []
        for seed in ("1", "123"):
            env = dict(os.environ, PYTHONHASHSEED=seed, PYTHONIOENCODING="utf-8")
            digests.append(subprocess.check_output(
                [sys.executable, "-c", digest_code], cwd=semantic.ROOT,
                env=env, encoding="utf-8"
            ).strip())
        self.assertEqual(digests[0], digests[1])

    def test_source_revision_is_line_ending_independent(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            lf_root = root / "lf"
            crlf_root = root / "crlf"
            relative = Path("models") / "conceptual" / "model.yaml"
            lf_path = lf_root / relative
            crlf_path = crlf_root / relative
            lf_path.parent.mkdir(parents=True)
            crlf_path.parent.mkdir(parents=True)
            lf_path.write_bytes(b"version: 1\nname: model\n")
            crlf_path.write_bytes(b"version: 1\r\nname: model\r\n")
            self.assertEqual(
                semantic.source_revision([lf_path], lf_root),
                semantic.source_revision([crlf_path], crlf_root),
            )

    def test_check_rejects_missing_or_stale_turtle(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "ontology.ttl"
            with mock.patch.object(semantic, "render_outputs", return_value={output: "generated"}), \
                    mock.patch("sys.argv", ["generate_semantics", "--check"]), \
                    contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(semantic.main(), 1)
                output.write_text("stale", encoding="utf-8")
                self.assertEqual(semantic.main(), 1)


if __name__ == "__main__":
    unittest.main()
