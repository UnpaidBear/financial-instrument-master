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

from rdflib import Graph, Literal
from rdflib.namespace import OWL, RDF, RDFS, SKOS

from tools import generate_semantics as semantic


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
            {(fim[entity["id"]], fim[ref]) for entity in self.sources["entities"]
             for ref in entity.get("glossaryRefs", [])},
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

    def test_check_rejects_missing_or_stale_turtle(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "ontology.ttl"
            with mock.patch.object(semantic, "OUTPUT", output), \
                    mock.patch("sys.argv", ["generate_semantics", "--check"]), \
                    contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(semantic.main(), 1)
                output.write_text("stale", encoding="utf-8")
                self.assertEqual(semantic.main(), 1)


if __name__ == "__main__":
    unittest.main()
