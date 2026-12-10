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
        self.unrendered_mermaid = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag == "a" and "href" in attrs:
            self.links.append(attrs["href"])
        if tag in ("link", "script", "img") and attrs.get("href"):
            self.assets.append(attrs["href"])
        if tag in ("script", "img") and attrs.get("src"):
            self.assets.append(attrs["src"])
        classes = attrs.get("class", "").split()
        if tag == "figure" and "mermaid-diagram" in classes:
            self.mermaid_figure = attrs.get("data-source-sha256")
        if tag == "template" and "mermaid-source" in classes:
            self.mermaid_source = []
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
            self.mermaid_source = None
        if tag == "figure":
            self.mermaid_figure = None


def load_json(path):
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def validate():
    errors = []
    warnings = []
    html_files = sorted(OUT.rglob("*.html"))
    if len(html_files) != 20:
        errors.append("expected 20 portal HTML pages, found %d" % len(html_files))

    required_pages = {
        "index.html", "dashboard.html", "vision.html", "principles.html",
        "glossary.html", "standards.html", "conceptual-model.html",
        "logical-model.html", "schemes.html", "patterns.html",
        "identity-resolution.html", "temporal-architecture.html",
        "corporate-actions.html", "instrument-lifecycle.html",
        "decisions.html", "open-questions.html", "api-contract.html",
        "scenarios.html", "quality.html", "demonstrators.html",
    }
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
                destinations.add(urlsplit(href).path)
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
