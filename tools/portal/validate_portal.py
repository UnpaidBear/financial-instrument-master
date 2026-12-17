#!/usr/bin/env python3
"""Structural validator for the generated docs/ GitHub Pages portal.

Python 3.8 standard library only. It checks internal links, assets, module
dependencies, duplicate IDs, fragment targets, navigation and dashboard metrics.
It does not perform browser rendering or full OpenAPI conformance validation.
"""
from __future__ import annotations

import html.parser
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

from rdflib import Graph, Namespace
from rdflib.namespace import OWL, RDF, SKOS


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs"
MERMAID_PAGES = {
    "identity/identity-resolution.md": "identity-resolution.html",
    "identity/identity-mastering.md": "identity-resolution.html",
    "temporal/temporal-architecture.md": "temporal-architecture.html",
    "lifecycle/instrument-lifecycle.md": "instrument-lifecycle.html",
    "models/conceptual/conceptual-model.md": "conceptual-model.html",
    "models/logical/logical-model.md": "logical-model.html",
}


class HTMLIndex(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.links = []
        self.assets = []
        self.mermaid_sources = []
        self.mermaid_figure = None
        self.mermaid_source = None
        self.mermaid_entity_links = None
        self.linked_mermaid_sources = []
        self.unrendered_mermaid = False
        self.entity_refs = {}
        self.glossary_refs = {}
        self.semantic_refs = {}
        self.row = None
        self.glossary_entry = None
        self.semantic_entry = None
        self.current_link = None
        self.diagram_nodes = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag == "a" and "href" in attrs:
            self.links.append(attrs["href"])
            self.current_link = attrs["href"]
            if self.row is not None:
                self.row["links"].append(attrs["href"])
            if self.glossary_entry is not None:
                self.glossary_entry["links"].append(attrs["href"])
            if self.semantic_entry is not None:
                self.semantic_entry["links"].append(attrs["href"])
        if tag in ("link", "script", "img") and attrs.get("href"):
            self.assets.append(attrs["href"])
        if tag in ("script", "img") and attrs.get("src"):
            self.assets.append(attrs["src"])
        classes = attrs.get("class", "").split()
        if tag == "figure" and "mermaid-diagram" in classes:
            self.mermaid_figure = attrs.get("data-source-sha256")
            self.mermaid_entity_links = attrs.get("data-entity-links")
        if tag == "template" and "mermaid-source" in classes:
            self.mermaid_source = []
        if tag == "tr":
            self.row = {"id": None, "links": []}
        if self.row is not None and re.fullmatch(r"CE-\d{3}", attrs.get("id", "")):
            self.row["id"] = attrs["id"]
        if tag == "article" and "glossary-entry" in classes:
            self.glossary_entry = {"id": attrs.get("id"), "links": []}
        if tag == "article" and "semantic-entry" in classes:
            self.semantic_entry = {"id": attrs.get("id"), "links": []}
        if tag == "g" and "entity-node" in classes:
            self.diagram_nodes.append(self.current_link)
        if "mermaid" in classes and tag in ("pre", "code", "div"):
            self.unrendered_mermaid = True

    def handle_data(self, data):
        if self.mermaid_source is not None:
            self.mermaid_source.append(data)
        elif re.search(r"```[ \t]*mermaid\b", data, re.IGNORECASE):
            self.unrendered_mermaid = True

    def handle_endtag(self, tag):
        if tag == "template" and self.mermaid_source is not None:
            source = "".join(self.mermaid_source)
            self.mermaid_sources.append((self.mermaid_figure, source))
            if self.mermaid_entity_links is not None:
                self.linked_mermaid_sources.append((source, self.mermaid_entity_links))
            self.mermaid_source = None
        if tag == "tr" and self.row is not None:
            if self.row["id"]:
                self.entity_refs[self.row["id"]] = self.row["links"]
            self.row = None
        if tag == "article" and self.glossary_entry is not None:
            self.glossary_refs[self.glossary_entry["id"]] = self.glossary_entry["links"]
            self.glossary_entry = None
        if tag == "article" and self.semantic_entry is not None:
            self.semantic_refs[self.semantic_entry["id"]] = self.semantic_entry["links"]
            self.semantic_entry = None
        if tag == "a":
            self.current_link = None
        if tag == "figure":
            self.mermaid_figure = None
            self.mermaid_entity_links = None


def load_json(path):
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def validate():
    errors = []
    warnings = []
    html_files = sorted(OUT.rglob("*.html"))
    required_pages = {
        "index.html", "dashboard.html", "vision.html", "principles.html",
        "glossary.html", "standards.html", "conceptual-model.html",
        "logical-model.html", "schemes.html", "patterns.html",
        "identity-resolution.html", "temporal-architecture.html",
        "corporate-actions.html", "instrument-lifecycle.html",
        "decisions.html", "open-questions.html", "api-contract.html",
        "scenarios.html", "quality.html", "demonstrators.html", "semantic/index.html",
    }
    if len(html_files) != len(required_pages):
        errors.append("expected %d portal HTML pages, found %d" % (len(required_pages), len(html_files)))
    actual_pages = {str(p.relative_to(OUT)).replace("\\", "/") for p in html_files}
    for page in sorted(required_pages - actual_pages):
        errors.append("missing required navigation page: %s" % page)

    indices = {}
    for page in html_files:
        parser = HTMLIndex()
        try:
            parser.feed(page.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append("%s: cannot parse HTML: %s" % (page.relative_to(OUT), exc))
            continue
        rel = str(page.relative_to(OUT)).replace("\\", "/")
        indices[rel] = parser
        if parser.unrendered_mermaid:
            errors.append("%s: unrendered Mermaid block" % rel)
        local_ids = {}
        for value in parser.ids:
            local_ids.setdefault(value, []).append(rel)
        for value, pages in local_ids.items():
            if len(pages) > 1:
                errors.append("duplicate HTML id %s in %s" % (value, rel))

    expected_diagrams = {}
    for directory in ("architecture", "glossary", "standards", "decisions", "identity",
                      "temporal", "lifecycle", "models"):
        for path in (ROOT / directory).rglob("*.md"):
            rel = path.relative_to(ROOT).as_posix()
            if rel not in MERMAID_PAGES and re.search(
                    r"^```mermaid\b", path.read_text(encoding="utf-8"), re.M):
                errors.append("%s: Mermaid diagrams have no portal destination" % rel)
    for source_path, page in MERMAID_PAGES.items():
        text = (ROOT / source_path).read_text(encoding="utf-8").replace("\r\n", "\n")
        sources = re.findall(r"^```mermaid\s*\n(.*?)^```[ \t]*$", text, re.M | re.S)
        expected_diagrams.setdefault(page, []).extend(
            hashlib.sha256(source.rstrip("\n").encode("utf-8")).hexdigest()
            for source in sources
        )
    for rel, parser in indices.items():
        actual = []
        for digest, source in parser.mermaid_sources:
            actual_digest = hashlib.sha256(source.encode("utf-8")).hexdigest()
            if digest != actual_digest:
                errors.append("%s: Mermaid source digest mismatch" % rel)
            actual.append(actual_digest)
        if Counter(actual) != Counter(expected_diagrams.get(rel, [])):
            errors.append("%s: missing, duplicate, or unexpected Mermaid diagrams" % rel)
        if actual and not {"assets/mermaid.min.js", "assets/mermaid-renderer.js"}.issubset(set(parser.assets)):
            errors.append("%s: Mermaid renderer scripts missing" % rel)

    conceptual_index = indices.get("conceptual-model.html")
    glossary_index = indices.get("glossary.html")
    if conceptual_index and glossary_index:
        conceptual = load_json(ROOT / "models/conceptual/conceptual-model.json")
        entities = {entity["id"]: entity for entity in conceptual["entities"]}
        names = {re.sub(r"[^a-z0-9]", "", entity["name"].lower()): entity["id"]
                 for entity in entities.values()}
        for entity_id, entity in entities.items():
            references = entity.get("glossaryRefs", [])
            links = conceptual_index.entity_refs.get(entity_id, [])
            for ref in references:
                if "glossary.html#" + ref not in links:
                    errors.append("%s: missing glossary link to %s" % (entity_id, ref))
                if "conceptual-model.html#" + entity_id not in glossary_index.glossary_refs.get(ref, []):
                    errors.append("%s: missing reverse link to %s" % (ref, entity_id))
        for href in conceptual_index.diagram_nodes:
            if not href or not href.startswith("#") or href[1:] not in entities:
                errors.append("conceptual-model.html: diagram entity missing valid definition link")
        if not conceptual_index.diagram_nodes:
            errors.append("conceptual-model.html: focused diagram has no entities")
        if len(conceptual_index.linked_mermaid_sources) != len(conceptual_index.mermaid_sources):
            errors.append("conceptual-model.html: conceptual Mermaid diagram links missing")
        for source, encoded in conceptual_index.linked_mermaid_sources:
            try:
                links = json.loads(encoded)
            except json.JSONDecodeError:
                errors.append("conceptual-model.html: invalid Mermaid entity link data")
                continue
            if source.startswith("classDiagram"):
                pairs = re.findall(r"^\s*(\w+)\s+<\|--\s+(\w+)", source, re.M)
                declared = re.findall(r"^\s*class\s+(\w+)\s*\{", source, re.M)
            else:
                pairs = re.findall(r"^\s*(\w+)\s+[|o}{.]+--[|o}{.]+\s+(\w+)\s*:", source, re.M)
                declared = re.findall(r"^\s*(\w+)\s*\{", source, re.M)
            keys = {re.sub(r"[^a-z0-9]", "", name.lower())
                    for name in declared + [name for pair in pairs for name in pair]}
            if not keys or any(key not in names for key in keys):
                errors.append("conceptual-model.html: unknown or missing Mermaid entities")
            elif links != {key: names[key] for key in keys}:
                errors.append("conceptual-model.html: incorrect Mermaid entity links")

    semantic_index = indices.get("semantic/index.html")
    logical_index = indices.get("logical-model.html")
    semantic_files = {
        "ontology.ttl": ROOT / "semantic" / "generated" / "ontology.ttl",
        "traceability.ttl": ROOT / "semantic" / "generated" / "traceability.ttl",
        "shapes.ttl": ROOT / "semantic" / "generated" / "shapes.ttl",
        "validation-results.json": ROOT / "semantic" / "generated" / "validation-results.json",
        "manifest.json": ROOT / "semantic" / "generated" / "manifest.json",
    }
    semantic_paths = {name: OUT / "semantic" / name for name in semantic_files}
    for name, path in semantic_paths.items():
        if not path.is_file():
            errors.append("missing published semantic artefact " + name)
        elif not semantic_files[name].is_file() or path.read_bytes() != semantic_files[name].read_bytes():
            errors.append("published semantic artefact differs from generated " + name)

    if semantic_index and conceptual_index and glossary_index and logical_index:
        ontology_path = semantic_paths["ontology.ttl"]
        traceability_path = semantic_paths["traceability.ttl"]
        shapes_path = semantic_paths["shapes.ttl"]
        if ontology_path.is_file() and traceability_path.is_file() and shapes_path.is_file():
            graph = Graph().parse(ontology_path, format="turtle")
            graph += Graph().parse(traceability_path, format="turtle")
            shapes = Graph().parse(shapes_path, format="turtle")
            graph += shapes
            fim = Namespace("https://unpaidbear.github.io/financial-instrument-master/semantic/#")
            sh = Namespace("http://www.w3.org/ns/shacl#")
            source_id_pattern = re.compile(
                r"^(?:CON|PGX|CE|CR|CG|CC|LE|LA)-\d{3}(?:-[A-Z0-9]+)?$"
            )
            for term in set(graph.subjects()):
                if str(term).startswith(str(fim)):
                    identifier = str(term)[len(str(fim)):]
                    if source_id_pattern.fullmatch(identifier) and identifier not in semantic_index.ids:
                        errors.append("semantic/index.html: missing semantic URI anchor " + identifier)
            for term in graph.subjects(RDF.type, OWL.Class):
                identifier = str(term)[len(str(fim)):]
                links = semantic_index.semantic_refs.get(identifier, [])
                if "../conceptual-model.html#" + identifier not in links:
                    errors.append(identifier + ": missing semantic-to-conceptual link")
                if "semantic/#" + identifier not in conceptual_index.entity_refs.get(identifier, []):
                    errors.append(identifier + ": missing conceptual-to-semantic link")
                for concept in graph.objects(term, fim.referencesConcept):
                    concept_id = str(concept)[len(str(fim)):]
                    if "#" + concept_id not in links:
                        errors.append(identifier + ": missing semantic concept link " + concept_id)
                    if "#" + identifier not in semantic_index.semantic_refs.get(concept_id, []):
                        errors.append(concept_id + ": missing semantic class link " + identifier)
            for term in graph.subjects(RDF.type, SKOS.Concept):
                identifier = str(term)[len(str(fim)):]
                if "../glossary.html#" + identifier not in semantic_index.semantic_refs.get(identifier, []):
                    errors.append(identifier + ": missing semantic-to-glossary link")
                if "semantic/#" + identifier not in glossary_index.glossary_refs.get(identifier, []):
                    errors.append(identifier + ": missing glossary-to-semantic link")
            for term in graph.subjects(RDF.type, OWL.ObjectProperty):
                identifier = str(term)[len(str(fim)):]
                if "../conceptual-model.html#" + identifier not in semantic_index.semantic_refs.get(identifier, []):
                    errors.append(identifier + ": missing semantic-to-relationship link")

            logical_entities = list(graph.subjects(RDF.type, fim.LogicalEntity))
            for term in logical_entities:
                identifier = str(term)[len(str(fim)):]
                if "../logical-model.html#" + identifier not in semantic_index.semantic_refs.get(identifier, []):
                    errors.append(identifier + ": missing semantic-to-logical link")
                if identifier not in logical_index.ids or "semantic/#" + identifier not in logical_index.links:
                    errors.append(identifier + ": missing logical-to-semantic link")
            logical_attributes = list(graph.subjects(RDF.type, OWL.DatatypeProperty))
            for term in logical_attributes:
                identifier = str(term)[len(str(fim)):]
                if "../logical-model.html#" + identifier not in semantic_index.semantic_refs.get(identifier, []):
                    errors.append(identifier + ": missing semantic-to-logical attribute link")
                if identifier not in logical_index.ids or "semantic/#" + identifier not in logical_index.links:
                    errors.append(identifier + ": missing logical-to-semantic attribute link")
                if graph.value(term, fim.attributeOf) is None:
                    errors.append(identifier + ": missing logical attribute owner")

            expected_shapes = 2 * len(load_json(ROOT / "models/conceptual/conceptual-model.json")["relationships"])
            if len(list(shapes.subjects(RDF.type, sh.NodeShape))) != expected_shapes:
                errors.append("SHACL node-shape count does not match explicit relationship cardinalities")
            validation_path = semantic_paths["validation-results.json"]
            if validation_path.is_file():
                validation = load_json(validation_path)
                expected_cases = {
                    "valid mandatory relationship": True,
                    "missing mandatory relationship": False,
                    "excess cardinality": False,
                    "excess inverse cardinality": False,
                    "incorrect target class": False,
                }
                actual_cases = {case["name"]: case["conforms"] for case in validation["cases"]}
                if actual_cases != expected_cases:
                    errors.append("semantic validation cases do not match expected SHACL results")
                if not validation["unsupportedConstraints"]:
                    errors.append("semantic validation report omits unsupported constraints")

    for rel, parser in indices.items():
        page = OUT / rel
        for href in parser.links + parser.assets:
            if not href:
                continue
            split = urlsplit(href)
            if split.scheme or href.startswith("//"):
                warnings.append("%s: external dependency %s" % (rel, href))
                continue
            path_text = split.path
            if not path_text:
                target = page
            else:
                target = (page.parent / path_text).resolve()
            if target.is_dir():
                target = target / "index.html"
            if not target.exists():
                errors.append("%s: broken internal link or asset %s" % (rel, href))
                continue
            if split.fragment and target.suffix.lower() == ".html":
                target_rel = str(target.relative_to(OUT)).replace("\\", "/")
                target_parser = indices.get(target_rel)
                if target_parser is None:
                    continue
                if split.fragment not in target_parser.ids:
                    errors.append("%s: missing deep-link target %s#%s" % (rel, target_rel, split.fragment))

    # Navigation destinations are checked explicitly through the index.
    index = indices.get("index.html")
    if index:
        destinations = set()
        for href in index.links:
            if href and not urlsplit(href).scheme and urlsplit(href).path:
                destination = urlsplit(href).path
                destinations.add(destination + "index.html" if destination.endswith("/") else destination)
        for page in sorted(required_pages - {"index.html"}):
            if page not in destinations:
                warnings.append("index navigation does not directly list %s" % page)

    # JavaScript engine dependencies copied by the build must exist.
    engine_dir = OUT / "assets" / "engines"
    for name in ("temporal-engine.mjs", "identity-engine.mjs", "instrument-engine.mjs"):
        if not (engine_dir / name).is_file():
            errors.append("missing copied engine: assets/engines/%s" % name)

    js_dependencies = [
        OUT / "assets" / "identity.js",
        OUT / "assets" / "temporal.js",
        OUT / "assets" / "instrument.js",
        OUT / "assets" / "site.js",
        OUT / "assets" / "styles.css",
    ]
    for path in js_dependencies:
        if not path.is_file():
            errors.append("missing portal asset: %s" % path.relative_to(OUT))

    for js in (OUT / "assets" / "identity.js", OUT / "assets" / "temporal.js", OUT / "assets" / "instrument.js"):
        text = js.read_text(encoding="utf-8")
        for match in re.findall(r"(?:from\s+|import\s*\()\s*[\"']([^\"']+)[\"']", text):
            if match.startswith("."):
                resolved = (js.parent / match).resolve()
                if not resolved.exists():
                    errors.append("%s: missing JavaScript module dependency %s" % (js.relative_to(OUT), match))
        for http in re.findall(r"https?://[^\"')\\s]+", text):
            warnings.append("%s: external URL %s" % (js.relative_to(OUT), http))

    # Generated manifest and metric consistency.
    manifest_path = OUT / "build-manifest.json"
    if not manifest_path.is_file():
        errors.append("missing build-manifest.json")
    else:
        manifest = load_json(manifest_path)
        if manifest.get("pageCount") != len(html_files):
            errors.append("build-manifest pageCount=%s but found %d HTML pages" % (
                manifest.get("pageCount"), len(html_files)))
        metrics = manifest.get("metrics", {})
        conceptual = load_json(ROOT / "models/conceptual/conceptual-model.json")
        logical = load_json(ROOT / "models/logical/logical-model.json")
        schemes = load_json(ROOT / "identity/identifier-schemes.json")
        patterns = load_json(ROOT / "identity/identification-patterns.json")
        temporal = load_json(ROOT / "temporal/temporal-rules.json")
        actions = load_json(ROOT / "lifecycle/corporate-action-impact.json")
        identity_scenarios = load_json(ROOT / "examples/identity-resolution-scenarios.json")
        temporal_scenarios = load_json(ROOT / "examples/temporal-resolution-scenarios.json")
        glossary_text = (ROOT / "glossary/business-glossary.md").read_text(encoding="utf-8")
        concept_count = len(set(re.findall(r"^\|\s*(CON-\d{3})\s*\|", glossary_text, re.M)))
        explicit_attributes = len(logical["attributes"])
        patterns_by_id = {p["id"]: p for p in logical["attributePatterns"]}
        pattern_derived_attributes = sum(
            len(patterns_by_id[pattern_id]["templateAttributes"])
            for entity in logical["entities"]
            for pattern_id in entity.get("patterns", [])
        )
        total_attributes = explicit_attributes + pattern_derived_attributes
        expected = {
            "Business concept count": concept_count,
            "Conceptual entities": len(conceptual["entities"]),
            "Conceptual relationships": len(conceptual["relationships"]),
            "Logical entities": len(logical["entities"]),
            "Explicit logical attributes": explicit_attributes,
            "Pattern-derived logical attributes": pattern_derived_attributes,
            "Logical attributes": total_attributes,
            "Identifier schemes": len(schemes["schemes"]),
            "Identification patterns": len(patterns["patterns"]),
            "Temporal rules": len(temporal["rules"]),
            "Corporate actions": len(actions["events"]),
            "Lifecycle models": len(actions["lifecycleModels"]),
            "Identity scenarios": len(identity_scenarios["scenarios"]),
            "Temporal scenarios": len(temporal_scenarios["scenarios"]),
            "Temporal queries": sum(len(s["queries"]) for s in temporal_scenarios["scenarios"]),
        }
        for name, value in expected.items():
            if metrics.get(name) != value:
                errors.append("incorrect dashboard metric %s: manifest=%s source=%s" % (
                    name, metrics.get(name), value))

    # Data and engine pages must not reference repository paths outside docs.
    for path in html_files:
        text = path.read_text(encoding="utf-8")
        if re.search(r"(?:src|href)=[\"'][.][.]/(?:models|identity|temporal|lifecycle|examples|architecture|decisions|glossary|standards|contracts)/", text):
            errors.append("%s: link escapes generated docs directory" % path.relative_to(OUT))

    return {
        "pages": len(html_files),
        "errors": errors,
        "warnings": warnings,
        "missingAssets": sum(1 for e in errors if "missing " in e or "broken " in e),
    }


def main():
    if not OUT.is_dir():
        print(json.dumps({"pages": 0, "errors": ["docs directory missing"], "warnings": [], "missingAssets": 1}))
        return 1
    result = validate()
    print(json.dumps(result, indent=2, sort_keys=True))
    print("Portal validation: pages=%d errors=%d warnings=%d" % (
        result["pages"], len(result["errors"]), len(result["warnings"])))
    for error in result["errors"]:
        print("ERROR %s" % error)
    for warning in result["warnings"]:
        print("WARNING %s" % warning)
    return 1 if result["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
