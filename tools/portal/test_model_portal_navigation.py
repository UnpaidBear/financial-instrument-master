import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import build_portal
import validate_portal


class ModelNavigationTests(unittest.TestCase):
    def test_grouped_navigation_retains_every_page_at_each_depth(self):
        for depth in (0, 1):
            page = build_portal.page_shell("Semantic", "Semantic", "", depth=depth,
                                           active="Ontology & Semantic Engineering")
            navigation = page.split('<nav id="primary-nav"', 1)[1].split("</nav>", 1)[0]
            parser = validate_portal.HTMLIndex()
            parser.feed(navigation)
            self.assertCountEqual(
                parser.links, ["../" * depth + href for _, href in build_portal.nav_items()]
            )
            self.assertEqual(navigation.count('<details class="nav-group">'), 4)
            self.assertIn('aria-current="page"', navigation)

    def test_diagram_links_use_stable_entity_ids(self):
        entities = [
            {"id": "CE-001", "name": "Financial Instrument"},
            {"id": "CE-012", "name": "Issuer"},
        ]
        source = "## Example\n\n```mermaid\nerDiagram\n    FINANCIAL_INSTRUMENT ||--o| ISSUER : issued\n```\n"
        parser = validate_portal.HTMLIndex()
        parser.feed(build_portal.model_mermaid_diagrams(source, entities))
        self.assertEqual(len(parser.linked_mermaid_sources), 1)
        self.assertIn('"financialinstrument": "CE-001"', parser.linked_mermaid_sources[0][1])
        self.assertIn('"issuer": "CE-012"', parser.linked_mermaid_sources[0][1])
        svg = build_portal.svg_diagram("Example", entities, [], entity_links=True)
        parser = validate_portal.HTMLIndex()
        parser.feed(svg)
        self.assertEqual(parser.diagram_nodes, ["#CE-001", "#CE-012"])

    def test_unmapped_diagram_entity_fails_generation(self):
        source = "```mermaid\nclassDiagram\n    FinancialInstrument <|-- Unknown\n```\n"
        with self.assertRaisesRegex(ValueError, "Unknown conceptual diagram entity: Unknown"):
            build_portal.model_mermaid_diagrams(
                source, [{"id": "CE-001", "name": "Financial Instrument"}]
            )

    def test_validation_detects_broken_forward_reverse_and_diagram_links(self):
        with tempfile.TemporaryDirectory() as directory:
            copied = Path(directory) / "docs"
            shutil.copytree(validate_portal.OUT, copied)
            model_path = copied / "conceptual-model.html"
            model = model_path.read_text(encoding="utf-8")
            model = model.replace('href="glossary.html#CON-001"', 'href="glossary.html#CON-999"', 1)
            model = model.replace("&quot;financialinstrument&quot;: &quot;CE-001&quot;",
                                  "&quot;financialinstrument&quot;: &quot;CE-999&quot;", 1)
            model_path.write_text(model, encoding="utf-8")
            glossary_path = copied / "glossary.html"
            glossary = glossary_path.read_text(encoding="utf-8")
            glossary = glossary.replace('href="conceptual-model.html#CE-001"',
                                        'href="conceptual-model.html#CE-999"', 1)
            glossary_path.write_text(glossary, encoding="utf-8")
            logical_path = copied / "logical-model.html"
            logical = logical_path.read_text(encoding="utf-8")
            logical = logical.replace('href="semantic/#LE-001"',
                                      'href="semantic/#LE-999"', 1)
            logical_path.write_text(logical, encoding="utf-8")
            with mock.patch.object(validate_portal, "OUT", copied):
                errors = validate_portal.validate()["errors"]
            self.assertTrue(any("CE-001: missing glossary link to CON-001" in e for e in errors))
            self.assertTrue(any("CON-001: missing reverse link to CE-001" in e for e in errors))
            self.assertTrue(any("LE-001: missing logical-to-semantic link" in e for e in errors))
            self.assertTrue(any("incorrect Mermaid entity links" in e for e in errors))
            self.assertTrue(any("missing deep-link target" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
