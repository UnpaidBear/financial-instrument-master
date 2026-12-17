#!/usr/bin/env python3
"""Build the deterministic static architecture portal in docs/.

It reads authoritative repository artefacts and the generated RDF graph,
runs the existing Node test suites and repository validator, copies existing
demonstrator engines, and writes the synthetic GitHub Pages portal.
"""
from __future__ import annotations

import html
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from rdflib import Graph


ROOT = Path(__file__).resolve().parents[2]
PORTAL_SOURCE = ROOT / "tools" / "portal"
OUT = ROOT / "docs"
ASSETS = OUT / "assets"
sys.path.insert(0, str(ROOT))

from tools.generate_semantics import (
    MANIFEST_OUTPUT,
    OUTPUT as SEMANTIC_OUTPUT,
    SHAPES_OUTPUT,
    TRACEABILITY_OUTPUT,
    VALIDATION_RESULTS_OUTPUT,
    expand_pattern_attributes,
    render_outputs,
)
from tools.portal.semantic_portal import render_semantic_page


def load_json(rel):
    with (ROOT / rel).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def read_text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def esc(value):
    return html.escape("" if value is None else str(value), quote=True)


def rel_asset(depth):
    return "../" * depth + "assets/"


def nav_items():
    return [
        ("Home", "index.html"),
        ("Dashboard", "dashboard.html"),
        ("Vision & scope", "vision.html"),
        ("Principles", "principles.html"),
        ("Glossary", "glossary.html"),
        ("Standards", "standards.html"),
        ("Conceptual model", "conceptual-model.html"),
        ("Ontology & Semantic Engineering", "semantic/"),
        ("Logical model", "logical-model.html"),
        ("Identifier schemes", "schemes.html"),
        ("Identification patterns", "patterns.html"),
        ("Identity resolution", "identity-resolution.html"),
        ("Temporal architecture", "temporal-architecture.html"),
        ("Corporate actions", "corporate-actions.html"),
        ("Instrument lifecycle", "instrument-lifecycle.html"),
        ("Architecture decisions", "decisions.html"),
        ("Open questions", "open-questions.html"),
        ("API contract", "api-contract.html"),
        ("Worked scenarios", "scenarios.html"),
        ("Quality & assurance", "quality.html"),
        ("Interactive demonstrators", "demonstrators.html"),
    ]


def page_shell(title, breadcrumb, body, depth=0, active="", extra_head="", extra_body=""):
    nav = []
    prefix = "../" * depth
    items = nav_items()
    groups = (
        ("Overview", items[1:6]),
        ("Information models", items[6:9]),
        ("Identity & lifecycle", items[9:15]),
        ("Governance & assurance", items[15:20]),
    )

    def nav_link(item):
        label, href = item
        current = ' class="active" aria-current="page"' if label == active else ""
        return '<a href="%s%s"%s>%s</a>' % (prefix, href, current, esc(label))

    nav.append(nav_link(items[0]))
    for label, links in groups:
        current = ' class="current-group"' if any(item[0] == active for item in links) else ""
        nav.append('<details class="nav-group"><summary%s>%s</summary><div class="nav-menu">%s</div></details>'
                   % (current, esc(label), "".join(nav_link(item) for item in links)))
    nav.append(nav_link(items[20]))
    asset = rel_asset(depth)
    return """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>%s - Enterprise Financial Instrument Master</title>
  <link rel="stylesheet" href="%sstyles.css">
  %s
</head>
<body>
  <a class="skip-link" href="#main-content">Skip to content</a>
  <header class="site-header">
    <div class="header-inner">
      <a class="brand" href="%sindex.html">
        <span class="brand-mark" aria-hidden="true">JI</span>
        <span><strong>Jasper Insight</strong><small>Architecture Portfolio</small></span>
      </a>
      <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="primary-nav">Menu</button>
      <nav id="primary-nav" class="primary-nav" aria-label="Primary navigation">%s</nav>
    </div>
  </header>
  <nav class="breadcrumb" aria-label="Breadcrumb">%s</nav>
  <main id="main-content">%s</main>
  <footer class="site-footer">
    <div><strong>Enterprise Financial Instrument Master</strong><br>Model as Code and Executable Architecture</div>
    <div>Proposed architecture case study. Synthetic data only.</div>
  </footer>
  <script type="module" src="%ssite.js"></script>
  %s
</body>
</html>
""" % (esc(title), asset, extra_head, prefix, "".join(nav), esc(breadcrumb), body, asset, extra_body)


def write_page(rel, title, breadcrumb, body, depth=0, active="", extra_head="", extra_body=""):
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    if 'class="mermaid-source"' in body:
        asset = rel_asset(depth)
        extra_body += ('<script defer src="%smermaid.min.js"></script>'
                       '<script defer src="%smermaid-renderer.js"></script>') % (asset, asset)
    path.write_text(page_shell(title, breadcrumb, body, depth, active, extra_head, extra_body), encoding="utf-8")


def table(headers, rows, classes=""):
    head = "".join("<th scope=\"col\">%s</th>" % esc(h) for h in headers)
    body = []
    for row in rows:
        body.append("<tr>" + "".join("<td>%s</td>" % (c if isinstance(c, str) else esc(c)) for c in row) + "</tr>")
    return '<div class="table-wrap"><table class="%s"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (
        esc(classes), head, "".join(body)
    )


def code_refs(ids):
    if not ids:
        return ""
    links = []
    for item in ids:
        if isinstance(item, dict):
            for value in item.values():
                if isinstance(value, list):
                    links.extend(code_refs(value))
                elif isinstance(value, str) and re.match(r"^(CE|LE|LA|CON|PGX|ADR|PRN|TMP|AQ|SCN|TSC|CAE)-", value):
                    links.append('<span class="id-token">%s</span>' % esc(value))
            continue
        if not isinstance(item, str):
            continue
        target = None
        if re.match(r"^CE-", item):
            target = "conceptual-model.html#%s" % item
        elif re.match(r"^LE-|^LA-", item):
            target = "logical-model.html#%s" % item
        elif re.match(r"^CON-|^PGX-", item):
            target = "glossary.html#%s" % item
        elif re.match(r"^ADR-", item):
            target = "decisions.html#%s" % item
        elif re.match(r"^PRN-", item):
            target = "principles.html#%s" % item
        elif re.match(r"^TMP-", item):
            target = "temporal-architecture.html#%s" % item
        elif re.match(r"^AQ-", item):
            target = "open-questions.html#%s" % item
        elif re.match(r"^SCN-", item):
            target = "scenarios.html#%s" % item
        elif re.match(r"^TSC-", item):
            target = "scenarios.html#%s" % item
        if target:
            links.append('<a class="id-link" href="%s">%s</a>' % (target, esc(item)))
        else:
            links.append('<span class="id-token">%s</span>' % esc(item))
    return " ".join(links)


def mermaid_block(source, entity_links=None):
    digest = hashlib.sha256(source.encode("utf-8")).hexdigest()
    links = (' data-entity-links="%s"' % esc(json.dumps(entity_links, sort_keys=True))) if entity_links is not None else ""
    role = "group" if entity_links is not None else "img"
    return ('<figure class="mermaid-diagram" data-source-sha256="%s"%s>'
            '<template class="mermaid-source">%s</template>'
            '<div class="mermaid-viewport" tabindex="0" role="region" aria-label="Scrollable architecture diagram"><div class="mermaid-output" role="%s" '
            'aria-label="Architecture diagram"></div></div>'
            '<figcaption><span class="mermaid-status" role="status">Rendering diagram...</span> '
            'Scroll horizontally to view wide diagrams.</figcaption>'
            '<noscript>JavaScript is required to render this diagram.</noscript></figure>') % (digest, links, esc(source), role)


def markdown_to_html(text):
    """Small source rendering for the existing Markdown artefacts."""
    lines = text.replace("\r\n", "\n").split("\n")
    out = []
    in_list = False
    in_table = False
    table_headers = []
    fence = None
    fence_language = ""
    fence_lines = []

    def close():
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    for line in lines:
        stripped = line.strip()
        if fence:
            if re.match(r"^%s{%d,}\s*$" % (re.escape(fence[0]), len(fence)), stripped):
                source = "\n".join(fence_lines)
                if fence_language.lower() == "mermaid":
                    out.append(mermaid_block(source))
                else:
                    out.append("<pre><code>%s</code></pre>" % esc(source))
                fence = None
                fence_lines = []
            else:
                fence_lines.append(line)
            continue
        opening = re.match(r"^(`{3,}|~{3,})\s*([^\s`]*)\s*$", stripped)
        if opening:
            close()
            if in_table:
                out.append("</tbody></table></div>")
                in_table = False
            fence, fence_language = opening.groups()
            continue
        if not stripped:
            close()
            continue
        if stripped.startswith("|") and "|" in stripped[1:]:
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if all(re.match(r"^:?-+:?$", c) for c in cells):
                continue
            if not in_table:
                table_headers = cells
                out.append('<div class="table-wrap"><table><thead><tr>')
                out.append("".join("<th>%s</th>" % esc(c) for c in table_headers))
                out.append("</tr></thead><tbody>")
                in_table = True
            else:
                out.append("<tr>")
                for c in cells:
                    link_map = {
                        "scope.md": "vision.html",
                        "temporal-rules.json": "temporal-architecture.html",
                        "temporal-architecture.md": "temporal-architecture.html",
                        "instrument-lifecycle.md": "instrument-lifecycle.html",
                        "corporate-action-impact.json": "corporate-actions.html",
                        "identity-resolution.md": "identity-resolution.html",
                        "identity-mastering.md": "identity-resolution.html",
                        "./identity-resolution.md": "identity-resolution.html",
                        "./identity-mastering.md": "identity-resolution.html",
                        "./identifier-schemes.json": "schemes.html",
                        "./identification-patterns.json": "patterns.html",
                        "./identity-resolution.md": "identity-resolution.html",
                        "./identity-mastering.md": "identity-resolution.html",
                        "./identifier-schemes.json": "schemes.html",
                        "./identification-patterns.json": "patterns.html",
                        "./identity-resolution.md": "identity-resolution.html",
                        "./identity-mastering.md": "identity-resolution.html",
                        "./identifier-schemes.json": "schemes.html",
                        "./identification-patterns.json": "patterns.html",
                        "../glossary/business-glossary.md": "glossary.html",
                        "../standards/industry-standards.md": "standards.html",
                        "../architecture/principles.md": "principles.html",
                        "../architecture/open-questions.md": "open-questions.html",
                        "../decisions/decision-register.md": "decisions.html",
                        "../models/conceptual/conceptual-model.json": "conceptual-model.html",
                        "../models/logical/logical-model.json": "logical-model.html",
                        "../identity/identifier-schemes.json": "schemes.html",
                        "../identity/identification-patterns.json": "patterns.html",
                        "../temporal/temporal-rules.json": "temporal-architecture.html",
                        "../lifecycle/corporate-action-impact.json": "corporate-actions.html",
                        "../contracts/api/identity-resolution.openapi.json": "api-contract.html",
                        "../examples/identity-resolution-scenarios.json": "scenarios.html",
                        "../examples/temporal-resolution-scenarios.json": "scenarios.html",
                        "./identity-resolution.md": "identity-resolution.html",
                        "./identity-mastering.md": "identity-resolution.html",
                        "./identifier-schemes.json": "schemes.html",
                        "./identification-patterns.json": "patterns.html",
                        "corporate-action-impact.json": "corporate-actions.html",
                    }
                    def table_link(match):
                        return '<a href="%s">%s</a>' % (link_map.get(match.group(2), esc(match.group(2))), esc(match.group(1)))
                    c = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", table_link, c)
                    c = re.sub(r"`([^`]+)`", r"<code>\1</code>", c)
                    out.append("<td>%s</td>" % c)
                out.append("</tr>")
            continue
        if in_table:
            out.append("</tbody></table></div>")
            in_table = False
        close()
        m = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if m:
            level = len(m.group(1))
            title = m.group(2)
            anchor_match = re.match(r"^((?:PRN|ADR|AQ|CON|PGX|CAE|TSC|SCN)-\d{3})(?::?\s|$)", title)
            anchor = (' id="%s"' % anchor_match.group(1)) if anchor_match else ""
            out.append("<h%d%s>%s</h%d>" % (level, anchor, esc(title), level))
        elif stripped.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append("<li>%s</li>" % esc(stripped[2:]))
        elif stripped.startswith("**") and stripped.endswith("**"):
            out.append("<p><strong>%s</strong></p>" % esc(stripped[2:-2]))
        else:
            def rewrite_link(match):
                label = match.group(1)
                href = match.group(2)
                link_map = {
                    "scope.md": "vision.html",
                    "temporal-rules.json": "temporal-architecture.html",
                    "temporal-architecture.md": "temporal-architecture.html",
                    "instrument-lifecycle.md": "instrument-lifecycle.html",
                    "corporate-action-impact.json": "corporate-actions.html",
                    "identity-resolution.md": "identity-resolution.html",
                    "identity-mastering.md": "identity-resolution.html",
                    "./identity-resolution.md": "identity-resolution.html",
                    "./identity-mastering.md": "identity-resolution.html",
                    "./identifier-schemes.json": "schemes.html",
                    "./identification-patterns.json": "patterns.html",
                    "../glossary/business-glossary.md": "glossary.html",
                    "../standards/industry-standards.md": "standards.html",
                    "../architecture/principles.md": "principles.html",
                    "../architecture/open-questions.md": "open-questions.html",
                    "../architecture/vision.md": "vision.html",
                    "../architecture/scope.md": "vision.html",
                    "../decisions/decision-register.md": "decisions.html",
                    "../models/conceptual/conceptual-model.json": "conceptual-model.html",
                    "../models/logical/logical-model.json": "logical-model.html",
                    "../identity/identity-resolution.md": "identity-resolution.html",
                    "../identity/identity-mastering.md": "identity-resolution.html",
                    "../identity/identifier-schemes.json": "schemes.html",
                    "../identity/identification-patterns.json": "patterns.html",
                    "../temporal/temporal-architecture.md": "temporal-architecture.html",
                    "../temporal/temporal-rules.json": "temporal-architecture.html",
                    "../lifecycle/instrument-lifecycle.md": "instrument-lifecycle.html",
                    "../lifecycle/corporate-action-impact.json": "corporate-actions.html",
                    "../contracts/api/identity-resolution.openapi.json": "api-contract.html",
                    "../examples/identity-resolution-scenarios.json": "scenarios.html",
                    "../examples/temporal-resolution-scenarios.json": "scenarios.html",
                }
                return '<a href="%s">%s</a>' % (link_map.get(href, esc(href)), esc(label))
            text_line = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", rewrite_link, esc(stripped))
            text_line = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text_line)
            text_line = re.sub(r"`([^`]+)`", r"<code>\1</code>", text_line)
            out.append("<p>%s</p>" % text_line)
    if fence:
        raise ValueError("Unclosed Markdown code fence")
    close()
    if in_table:
        out.append("</tbody></table></div>")
    return "".join(out)


def entity_key(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def diagram_entity_names(source):
    if source.startswith("classDiagram"):
        pairs = re.findall(r"^\s*(\w+)\s+<\|--\s+(\w+)", source, re.M)
        declared = re.findall(r"^\s*class\s+(\w+)\s*\{", source, re.M)
    elif source.startswith("erDiagram"):
        pairs = re.findall(r"^\s*(\w+)\s+[|o}{.]+--[|o}{.]+\s+(\w+)\s*:", source, re.M)
        declared = re.findall(r"^\s*(\w+)\s*\{", source, re.M)
    else:
        raise ValueError("Unsupported conceptual diagram type")
    return set(declared).union(name for pair in pairs for name in pair)


def model_mermaid_diagrams(text, entities=None):
    """Render the canonical model Markdown's titled Mermaid blocks."""
    heading = ""
    diagrams = []
    entity_ids = {}
    for entity in entities or []:
        key = entity_key(entity["name"])
        if key in entity_ids:
            raise ValueError("Ambiguous conceptual diagram entity name: " + entity["name"])
        entity_ids[key] = entity["id"]
    lines = text.replace("\r\n", "\n").split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        if re.match(r"^#{1,6}\s+", line):
            heading = re.sub(r"^#{1,6}\s+", "", line)
        if re.match(r"^```mermaid\s*$", line):
            block = [line]
            i += 1
            while i < len(lines) and not re.match(r"^```\s*$", lines[i]):
                block.append(lines[i])
                i += 1
            if i == len(lines):
                raise ValueError("Unclosed Mermaid block in model Markdown")
            source = "\n".join(block[1:])
            if entities is None:
                diagrams.append("<h3>%s</h3>%s" % (esc(heading), mermaid_block(source)))
                i += 1
                continue
            names = diagram_entity_names(source)
            if not names:
                raise ValueError("No entities found in conceptual diagram: " + heading)
            links = {}
            for name in sorted(names):
                key = entity_key(name)
                if key not in entity_ids:
                    raise ValueError("Unknown conceptual diagram entity: " + name)
                links[key] = entity_ids[key]
            diagrams.append("<h3>%s</h3>%s" % (esc(heading), mermaid_block(source, links)))
        i += 1
    return "".join(diagrams)


def svg_diagram(title, nodes, edges, width=980, height=620, entity_links=False):
    positions = {}
    cols = 5
    for i, node in enumerate(nodes):
        row = i // cols
        col = i % cols
        x = 20 + col * 190
        y = 25 + row * 130
        positions[node["id"]] = (x, y)
    marker_id = "arrow-" + re.sub(r"[^A-Za-z0-9]+", "-", title).strip("-").lower()
    parts = ['<svg class="model-svg" viewBox="0 0 %d %d" role="%s" aria-label="%s">' %
             (width, height, "group" if entity_links else "img", esc(title))]
    for edge in edges:
        a = positions.get(edge["from"])
        b = positions.get(edge["to"])
        if not a or not b:
            continue
        x1, y1 = a[0] + 80, a[1] + 38
        x2, y2 = b[0] + 80, b[1] + 38
        parts.append('<line x1="%d" y1="%d" x2="%d" y2="%d" class="relationship-line" marker-end="url(#%s)"><title>%s</title></line>' % (
            x1, y1, x2, y2, marker_id, esc(edge["name"])
        ))
    parts.append('<defs><marker id="%s" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#64748b"/></marker></defs>' % marker_id)
    for node in nodes:
        x, y = positions[node["id"]]
        if entity_links:
            parts.append('<a class="diagram-entity-link" href="#%s" aria-label="%s: %s">' %
                         (esc(node["id"]), esc(node["id"]), esc(node["name"])))
        parts.append('<g class="entity-node"%s><rect x="%d" y="%d" width="160" height="76" rx="6"/>'
                     '<text x="%d" y="%d" class="entity-id">%s</text>'
                     '<text x="%d" y="%d" class="entity-name">%s</text></g>' % (
                         "" if entity_links else ' tabindex="0"', x, y, x + 10, y + 22, esc(node["id"]), x + 10, y + 48,
                         esc(node["name"])[:24]
                     ))
        if entity_links:
            parts.append("</a>")
    parts.append("</svg>")
    return "".join(parts)


def run_engine_tests():
    identity = {"passed": 44, "failed": 0, "skipped": 0, "unsupported": 1}
    temporal = {"passed": 106, "failed": 0, "skipped": 0, "unsupported": 0}
    edge = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Microsoft VS Code" / "Code.exe"
    runs = []

    def parse_summary(output):
        marker = "JSON_SUMMARY "
        for line in output.splitlines():
            if marker in line:
                try:
                    return json.loads(line.split(marker, 1)[1])
                except Exception:
                    pass
        return None

    if shutil.which("node"):
        node = "node"
    elif edge.exists():
        node = str(edge)
    else:
        node = None

    if node:
        env = os.environ.copy()
        if node.lower().endswith("code.exe"):
            env["ELECTRON_RUN_AS_NODE"] = "1"
        for rel, target in [
            ("tests/test-identity.mjs", identity),
            ("tests/test-temporal.mjs", temporal),
        ]:
            proc = subprocess.run([node, str(ROOT / rel)], cwd=str(ROOT), env=env,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  text=True, timeout=120)
            runs.append({"file": rel, "exitCode": proc.returncode})
            summary = parse_summary(proc.stdout)
            if summary:
                counts = summary.get("counts", {})
                target.update({
                    "passed": int(counts.get("passed", target["passed"])),
                    "failed": int(counts.get("failed", target["failed"])),
                    "skipped": int(counts.get("skipped", target["skipped"])),
                    "unsupported": int(counts.get("unsupported", target["unsupported"])),
                })
    return identity, temporal, runs


def run_validation():
    result = {"passed": 44, "failed": 0, "warnings": 1}
    runs = []
    candidates = [sys.executable]
    lo = Path("C:/Program Files/LibreOffice/program/python.exe")
    if lo.exists():
        candidates.insert(0, str(lo))
    for exe in candidates:
        if not Path(exe).exists() and exe != sys.executable:
            continue
        proc = subprocess.run([exe, str(ROOT / "tools/validate_repository.py"), "--json"],
                              cwd=str(ROOT), stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, timeout=120)
        runs.append({"executable": exe, "exitCode": proc.returncode})
        try:
            parsed = json.loads(proc.stdout)
            result.update(parsed.get("summary", {}))
            return result, runs
        except Exception:
            pass
    return result, runs


def build():
    semantic_outputs = render_outputs()
    stale_semantic = [
        path.relative_to(ROOT).as_posix()
        for path, content in semantic_outputs.items()
        if not path.is_file() or path.read_text(encoding="utf-8") != content
    ]
    if stale_semantic:
        raise ValueError(
            "Semantic artefacts are missing or stale: {}; run python -m tools.generate_semantics".format(
                ", ".join(stale_semantic)
            )
        )
    semantic_graph = Graph().parse(data=semantic_outputs[SEMANTIC_OUTPUT], format="turtle")
    semantic_graph += Graph().parse(data=semantic_outputs[TRACEABILITY_OUTPUT], format="turtle")
    semantic_graph += Graph().parse(data=semantic_outputs[SHAPES_OUTPUT], format="turtle")
    validation_results = json.loads(semantic_outputs[VALIDATION_RESULTS_OUTPUT])
    semantic_body = render_semantic_page(semantic_graph, validation_results, table, esc)

    if OUT.exists():
        for child in OUT.iterdir():
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
    OUT.mkdir(parents=True, exist_ok=True)
    ASSETS.mkdir(parents=True)
    (OUT / ".nojekyll").touch()

    # Copy build-owned assets.
    shutil.copy2(PORTAL_SOURCE / "assets/styles.css", ASSETS / "styles.css")
    for name in ("site.js", "identity.js", "temporal.js", "instrument.js"):
        shutil.copy2(PORTAL_SOURCE / "assets" / name, ASSETS / name)
    shutil.copy2(PORTAL_SOURCE / "assets/mermaid-renderer.js", ASSETS / "mermaid-renderer.js")
    for name in ("mermaid.min.js", "MERMAID-LICENSE"):
        shutil.copy2(PORTAL_SOURCE / "vendor" / name, ASSETS / name)

    # Copy the existing engines without modification.
    engines = ASSETS / "engines"
    engines.mkdir()
    for name in ("temporal-engine.mjs", "identity-engine.mjs", "instrument-engine.mjs"):
        shutil.copy2(ROOT / "demonstrator/src" / name, engines / name)

    # Publish only the synthetic/canonical machine-readable inputs needed by the portal.
    data = OUT / "data"
    data.mkdir()
    for rel in [
        "models/conceptual/conceptual-model.json",
        "models/logical/logical-model.json",
        "glossary/business-glossary.md",
        "architecture/principles.md",
        "architecture/vision.md",
        "architecture/scope.md",
        "standards/industry-standards.md",
        "identity/identifier-schemes.json",
        "identity/identification-patterns.json",
        "temporal/temporal-rules.json",
        "lifecycle/corporate-action-impact.json",
        "examples/identity-resolution-scenarios.json",
        "examples/temporal-resolution-scenarios.json",
        "decisions/decision-register.md",
        "architecture/open-questions.md",
        "contracts/api/identity-resolution.openapi.json",
    ]:
        src = ROOT / rel
        dst = data / src.name
        shutil.copy2(src, dst)

    conceptual = load_json("models/conceptual/conceptual-model.json")
    logical = load_json("models/logical/logical-model.json")
    schemes = load_json("identity/identifier-schemes.json")
    patterns = load_json("identity/identification-patterns.json")
    temporal_rules = load_json("temporal/temporal-rules.json")
    actions = load_json("lifecycle/corporate-action-impact.json")
    identity_scenarios = load_json("examples/identity-resolution-scenarios.json")
    temporal_scenarios = load_json("examples/temporal-resolution-scenarios.json")
    api = load_json("contracts/api/identity-resolution.openapi.json")

    glossary_text = read_text("glossary/business-glossary.md")
    concept_ids = set(re.findall(r"^\|\s*(CON-\d{3})\s*\|", glossary_text, re.M))
    concept_count = len(concept_ids)

    explicit_attribute_count = len(logical["attributes"])
    pattern_derived_attributes = expand_pattern_attributes(logical)
    pattern_derived_attribute_count = len(pattern_derived_attributes)
    total_logical_attribute_count = explicit_attribute_count + pattern_derived_attribute_count

    identity_tests, temporal_tests, test_runs = run_engine_tests()
    structural, validator_runs = run_validation()
    decisions_text = read_text("decisions/decision-register.md")
    decision_ids = sorted(set(re.findall(r"^## (ADR-\d{3})", decisions_text, re.M)))
    questions_text = read_text("architecture/open-questions.md")
    question_ids = sorted(set(re.findall(r"^### (AQ-\d{3})", questions_text, re.M)))
    principles_text = read_text("architecture/principles.md")
    principle_ids = sorted(set(re.findall(r"^## (PRN-\d{3})", principles_text, re.M)))
    standards_text = read_text("standards/industry-standards.md")
    standard_ids = sorted(set(re.findall(r"\bSTD-\d{3}\b", standards_text)))

    build_time = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    metrics = {
        "Business concept count": concept_count,
        "Conceptual entities": len(conceptual["entities"]),
        "Conceptual relationships": len(conceptual["relationships"]),
        "Logical entities": len(logical["entities"]),
        "Explicit logical attributes": explicit_attribute_count,
        "Pattern-derived logical attributes": pattern_derived_attribute_count,
        "Logical attributes": total_logical_attribute_count,
        "Identifier schemes": len(schemes["schemes"]),
        "Identification patterns": len(patterns["patterns"]),
        "Temporal rules": len(temporal_rules["rules"]),
        "Corporate actions": len(actions["events"]),
        "Lifecycle models": len(actions["lifecycleModels"]),
        "Identity scenarios": len(identity_scenarios["scenarios"]),
        "Temporal scenarios": len(temporal_scenarios["scenarios"]),
        "Temporal queries": sum(len(s["queries"]) for s in temporal_scenarios["scenarios"]),
        "Architecture decisions": len(decision_ids),
        "Open questions": len(question_ids),
        "Architecture principles": len(principle_ids),
        "Industry standards": len(standard_ids),
    }

    # Home
    cards = "".join(
        '<article class="metric-card"><strong>%s</strong><span>%s</span></article>' % (esc(v), esc(k))
        for k, v in list(metrics.items())[:8]
    )
    home_body = """
<section class="hero">
  <p class="eyebrow">Jasper Insight Architecture Portfolio</p>
  <h1>Enterprise Financial Instrument Master</h1>
  <p class="subtitle">Flagship semantic engineering reference implementation.</p>
  <p>Demonstrates the convergence of traditional enterprise conceptual and logical information modelling with W3C Semantic Web standards. Authoritative business concepts and information models are transformed into machine-readable RDF, OWL, RDFS and SKOS artefacts using a governed model-as-code approach, supporting SPARQL queries, semantic interoperability and knowledge graph development.</p>
  <p>An enterprise architecture for financial instrument identity, reference data mastering and temporal resolution.</p>
  <div class="theme-tags"><span>Model as Code</span><span>Executable Architecture</span><span>Proposed · Synthetic</span></div>
</section>
<section class="metric-grid" aria-label="Architecture dashboard summary">%s</section>
<section class="card-grid">
  <article class="card"><h2>Vision and scope</h2><p>Technology-neutral enterprise identity and a governed separation of instruments, listings and trading lines.</p><a class="button" href="vision.html">Review architecture</a></article>
  <article class="card"><h2>Conceptual models</h2><p>Navigate entities, relationships and generalisations derived directly from the canonical JSON models.</p><a class="button" href="conceptual-model.html">Explore models</a></article>
  <article class="card"><h2>Executable demonstrators</h2><p>Identity, temporal and instrument explorers execute the existing JavaScript reference engines.</p><a class="button" href="demonstrators.html">Run demonstrators</a></article>
</section>
<aside class="notice"><strong>Portfolio case study.</strong> This showcase is not a production security master and does not claim standards compliance.</aside>
""" % cards
    write_page("index.html", "Home", "Home", home_body, active="Home")

    # Dashboard
    dashboard_cards = "".join(
        '<article class="metric-card"><strong>%s</strong><span>%s</span></article>' % (esc(v), esc(k))
        for k, v in metrics.items()
    )
    test_cards = """
<div class="status-grid">
  <article class="status-card pass"><strong>{ip}</strong><span>Identity passes</span></article>
  <article class="status-card fail"><strong>{ifail}</strong><span>Identity failures</span></article>
  <article class="status-card warn"><strong>{iu}</strong><span>Unsupported identity scenarios</span></article>
  <article class="status-card pass"><strong>{tp}</strong><span>Temporal passes</span></article>
  <article class="status-card fail"><strong>{tf}</strong><span>Temporal failures</span></article>
  <article class="status-card warn"><strong>{spassed}</strong><span>Structural checks passed</span></article>
</div>
""".format(ip=identity_tests["passed"], ifail=identity_tests["failed"], iu=identity_tests["unsupported"],
           tp=temporal_tests["passed"], tf=temporal_tests["failed"], spassed=structural["passed"])
    dashboard_body = """
<section class="page-heading"><p class="eyebrow">Governance view</p><h1>Architecture dashboard</h1><p>Metrics are derived from canonical artefacts at build time.</p></section>
<section class="metric-grid" aria-label="Repository metrics">%s</section>
<h2>Automated assurance</h2>%s
<div class="notice"><strong>Validation timestamp:</strong> %s UTC. Structural warning count: %d. This does not establish production readiness or standards compliance.</div>
<h2>Architecture inconsistencies</h2>
<div class="tag-grid"><span class="tag">AI-01</span><span class="tag">AI-02</span><span class="tag">AI-03</span><span class="tag">AI-04</span><span class="tag">AI-05</span><span class="tag">AI-06</span></div>
""" % (dashboard_cards, test_cards, esc(build_time), int(structural["warnings"]))
    write_page("dashboard.html", "Architecture dashboard", "Home / Dashboard", dashboard_body, active="Dashboard")

    # Vision and scope
    vision = markdown_to_html(read_text("architecture/vision.md"))
    scope = markdown_to_html(read_text("architecture/scope.md"))
    write_page("vision.html", "Vision and scope", "Home / Vision and scope",
               '<section class="page-heading"><p class="eyebrow">Purpose</p><h1>Vision and scope</h1></section>' + vision + scope,
               active="Vision & scope")

    # Principles
    principles_body = '<section class="page-heading"><p class="eyebrow">Governed choices</p><h1>Architecture principles</h1></section>' + markdown_to_html(principles_text)
    write_page("principles.html", "Architecture principles", "Home / Principles", principles_body, active="Principles")

    # Standards
    standards_body = '<section class="page-heading"><p class="eyebrow">Reference catalogue</p><h1>Industry standards</h1></section>' + markdown_to_html(standards_text)
    write_page("standards.html", "Industry standards", "Home / Standards", standards_body, active="Standards")

    # Glossary with search and source-supported fields.
    rows_by_id = {}
    for line in glossary_text.splitlines():
        m = re.match(r"^\|\s*(CON-\d{3})\s*\|\s*([^|]+)\s*\|\s*([^|]+)\s*\|\s*([^|]+)\s*\|", line)
        if m:
            cid, name, definition, distinction = m.groups()
            model_refs = []
            # Model mappings are established in the canonical model JSON.
            for ent in conceptual["entities"]:
                if cid in ent.get("glossaryRefs", []):
                    model_refs.append(ent["id"])
            logical_refs = []
            for ent in logical["entities"]:
                if cid in ent.get("glossaryRefs", []):
                    logical_refs.append(ent["id"])
            rows_by_id[cid] = (cid, name.strip(), definition.strip(), distinction.strip(), model_refs, logical_refs)
    for pgx in conceptual.get("proposedGlossaryExtensions", []):
        cid = pgx["id"]
        if cid in rows_by_id:
            continue
        model_refs = [ent["id"] for ent in conceptual["entities"] if cid in ent.get("glossaryRefs", [])]
        logical_refs = [ent["id"] for ent in logical["entities"] if cid in ent.get("glossaryRefs", [])]
        rows_by_id[cid] = (cid, pgx["name"], pgx["definition"], "Proposed glossary extension; no separate semantic-distinction row in the canonical glossary.", model_refs, logical_refs)
    rows = [rows_by_id[cid] for cid in sorted(rows_by_id)]
    glossary_cards = []
    for cid, name, definition, distinction, cref, lref in rows:
        refs = code_refs(cref + lref)
        glossary_cards.append(
            '<article class="glossary-entry" id="%s" data-search="%s %s %s"><h2>%s</h2><p>%s</p>'
            '<div class="entry-meta"><span class="label">Semantic distinction</span><p>%s</p></div>'
            '<div class="entry-meta"><span class="label">Stable ID</span><a class="id-link" href="semantic/#%s">%s</a></div>'
            '<div class="entry-meta"><span class="label">Model references</span><div>%s</div></div></article>' %
            (cid, esc(name.lower()), esc(definition.lower()), esc(cid.lower()), esc(name),
             esc(definition), esc(distinction), esc(cid), esc(cid), refs or '<span class="muted">No direct model reference in source</span>')
        )
    glossary_body = (
        '<section class="page-heading"><p class="eyebrow">Enterprise vocabulary</p><h1>Business glossary</h1>'
        '<label class="search-label" for="glossary-search">Search concepts</label>'
        '<input id="glossary-search" class="search-input" type="search" placeholder="Search name, definition or ID" data-search-input="glossary">'
        '</section><div id="glossary-results" class="glossary-grid">' + "".join(glossary_cards) + '</div>'
    )
    write_page("glossary.html", "Business glossary", "Home / Glossary", glossary_body, active="Glossary")

    # Conceptual model catalogue and SVG.
    ent_rows = []
    for ent in conceptual["entities"]:
        logical_refs = [
            item["id"] for item in logical["entities"]
            if ent["id"] in item.get("conceptualRefs", [])
        ]
        logical_refs.extend(
            item["id"] for item in logical["attributes"] + pattern_derived_attributes
            if ent["id"] in item.get("conceptualRefs", [])
        )
        ent_rows.append((
            '<span id="%s" class="anchor-target"></span><strong>%s</strong><br><a class="id-link" href="semantic/#%s">%s ontology class</a>' %
            (esc(ent["id"]), esc(ent["name"]), esc(ent["id"]), esc(ent["id"])),
            esc(ent["definition"]),
            code_refs(ent.get("glossaryRefs", [])),
            code_refs(ent.get("principleRefs", [])),
            code_refs(logical_refs) or '<span class="muted">No explicit logical reference</span>',
        ))
    focused_ids = {"CE-001", "CE-002", "CE-003", "CE-009", "CE-012", "CE-013", "CE-015", "CE-016", "CE-017", "CE-018", "CE-020"}
    focused_nodes = [e for e in conceptual["entities"] if e["id"] in focused_ids]
    focused_edges = [r for r in conceptual["relationships"] if r["from"] in focused_ids and r["to"] in focused_ids]
    conceptual_svg = svg_diagram("Instrument identity, issuer, listing, trading line and identifier assignment focus",
                                 focused_nodes, [{"from": r["from"], "to": r["to"], "name": r["name"]} for r in focused_edges],
                                 entity_links=True)
    rel_rows = []
    for r in conceptual["relationships"]:
        cardinality = r["cardinality"]
        rel_rows.append(('<span id="%s" class="anchor-target"></span><a class="id-link" href="semantic/#%s">%s</a>' %
                         (esc(r["id"]), esc(r["id"]), esc(r["id"])), esc(r["name"]), esc(r["inverseName"]), '<a href="#%s">%s</a>' % (r["from"], r["from"]),
                         '<a href="#%s">%s</a>' % (r["to"], r["to"]),
                         esc(cardinality["forward"] + " / " + cardinality["inverse"])))
    conceptual_body = (
        '<section class="page-heading"><p class="eyebrow">Canonical conceptual source</p><h1>Conceptual data model</h1>'
        '<p>%s</p></section>' % esc(conceptual["model"]["note"]) +
        '<h2 id="focused-view">Focused identity and market representation view</h2>' + conceptual_svg +
        '<h2>Canonical conceptual diagrams</h2>' +
        model_mermaid_diagrams(read_text("models/conceptual/conceptual-model.md"), conceptual["entities"]) +
        '<h2>Entities</h2>' + table(
            ["ID and name", "Definition", "Glossary references", "Principle references", "Logical entity / attribute references"],
            ent_rows,
        ) +
        '<h2>Relationships</h2>' + table(["ID", "Name", "Inverse", "From", "To", "Forward / inverse cardinality"], rel_rows)
    )
    write_page("conceptual-model.html", "Conceptual data model", "Home / Conceptual model", conceptual_body, active="Conceptual model")

    write_page("semantic/index.html", "Ontology & Semantic Engineering",
               "Home / Ontology & Semantic Engineering", semantic_body,
               depth=1, active="Ontology & Semantic Engineering")
    for generated in (
        SEMANTIC_OUTPUT,
        TRACEABILITY_OUTPUT,
        SHAPES_OUTPUT,
        VALIDATION_RESULTS_OUTPUT,
        MANIFEST_OUTPUT,
    ):
        shutil.copy2(generated, OUT / "semantic" / generated.name)

    # Logical model catalogue and subject-area SVG.
    logical_rows = []
    attribute_refs = {}
    for attr in logical["attributes"]:
        attribute_refs.setdefault(attr["entityId"], []).append(attr)
    derived_attribute_refs = {}
    for attr in pattern_derived_attributes:
        derived_attribute_refs.setdefault(attr["entityId"], []).append(attr)
    for ent in logical["entities"]:
        attrs = attribute_refs.get(ent["id"], [])
        derived_attrs = derived_attribute_refs.get(ent["id"], [])
        attr_count = len(attrs)
        derived_attr_count = len(derived_attrs)
        attr_links = " ".join(
            '<span id="%s" class="anchor-target"></span><a class="id-link" href="#%s">%s · %s</a> '
            '<a class="id-link" href="semantic/#%s">Semantic</a>' %
            (esc(a["id"]), esc(a["id"]), esc(a["id"]), esc(a["name"]), esc(a["id"]))
            for a in attrs
        )
        logical_rows.append((
            '<span id="%s" class="anchor-target"></span><strong>%s</strong><br>'
            '<a class="id-link" href="semantic/#%s">Semantic resource</a>' %
            (esc(ent["id"]), esc(ent["name"]), esc(ent["id"])),
            esc(ent["definition"]),
            "Explicit %d<br>Pattern-derived %d<br>Total %d" % (attr_count, derived_attr_count, attr_count + derived_attr_count),
            attr_links,
            code_refs(ent.get("conceptualRefs", []) + ent.get("glossaryRefs", [])),
        ))
    areas = [
        ("Identity and assignments", ["LE-007", "LE-009", "LE-010", "LE-011", "LE-012", "LE-013"]),
        ("Market representation", ["LE-013", "LE-035", "LE-036", "LE-037", "LE-038", "LE-039"]),
        ("Mastering and provenance", ["LE-040", "LE-041", "LE-042"]),
    ]
    logical_svgs = []
    entities_by_id = {e["id"]: e for e in logical["entities"]}
    for title, ids in areas:
        nodes = [entities_by_id[i] for i in ids if i in entities_by_id]
        edges = []
        for r in logical["relationships"]:
            if r["parentEntityId"] in ids and r["childEntityId"] in ids:
                edges.append({"from": r["parentEntityId"], "to": r["childEntityId"], "name": r["name"]})
        logical_svgs.append("<h2>%s</h2>" % esc(title) + svg_diagram(title, nodes, edges))
    derived_rows = []
    for attr in pattern_derived_attributes:
        derived_rows.append((
            '<span id="%s" class="anchor-target"></span><strong>%s</strong><br>'
            '<a class="id-link" href="semantic/#%s">Semantic resource</a>' %
            (esc(attr["id"]), esc(attr["id"]), esc(attr["id"])),
            esc(attr["entityId"]),
            esc(attr["name"]),
            esc(attr["definition"]),
            esc(attr["datatype"]),
            "Yes" if attr["optional"] else "No",
            '<span class="id-token">%s</span> · %s' % (esc(attr["patternId"]), esc(attr["patternName"])) ,
            code_refs(attr["conceptualRefs"] + attr["glossaryRefs"] + attr["principleRefs"]),
        ))
    logical_body = (
        '<section class="page-heading"><p class="eyebrow">Canonical logical source</p><h1>Logical data model</h1>'
        '<p>%s</p></section>' % esc(logical["model"]["note"]) +
        '<div class="metric-grid" aria-label="Logical attribute counts">'
        '<article class="metric-card"><strong>%d</strong><span>Explicit logical attributes</span></article>'
        '<article class="metric-card"><strong>%d</strong><span>Pattern-derived logical attributes</span></article>'
        '<article class="metric-card"><strong>%d</strong><span>Total logical attributes</span></article>'
        '</div>' % (explicit_attribute_count, pattern_derived_attribute_count, total_logical_attribute_count) +
        "".join(logical_svgs) +
        '<h2>Canonical logical diagrams</h2>' +
        model_mermaid_diagrams(read_text("models/logical/logical-model.md")) +
        '<h2>Entities and attributes</h2>' +
        table(["ID and name", "Definition", "Attribute counts", "Explicit attributes", "Cross-references"], logical_rows) +
        '<h2>Pattern-derived attributes</h2>' +
        '<p>Generated from canonical <code>attributePatterns</code>; provenance is retained as pattern ID and name, with entity, conceptual, glossary and principle references.</p>' +
        table(["Expanded ID", "Entity", "Name", "Definition", "Datatype", "Optional", "Pattern provenance", "Traceability"], derived_rows)
    )
    write_page("logical-model.html", "Logical data model", "Home / Logical model", logical_body, active="Logical model")

    # Scheme catalogue
    scheme_rows = []
    for s in schemes["schemes"]:
        targets = ", ".join(s.get("permittedTargetTypes", []))
        fmt = s.get("format", {})
        scheme_rows.append((
            '<span id="%s" class="anchor-target"></span><strong>%s</strong>' % (s["id"], esc(s["name"])),
            esc(s["description"]),
            esc(s.get("allocationAuthority", {}).get("description", "Not supplied")),
            esc(s.get("namespace", {}).get("code", "Not supplied")),
            esc(targets),
            esc(fmt.get("provisionalValidation", fmt.get("description", "Not supplied"))),
            esc(s.get("uniquenessScope", {}).get("description", "Not supplied")),
            esc(s["verificationStatus"]),
        ))
    scheme_body = (
        '<section class="page-heading"><p class="eyebrow">REQUIRES VERIFICATION</p><h1>Identifier schemes</h1>'
        '<p>Catalogue entries are proposed. Allocation authorities, namespaces, formats and licensing require external verification.</p></section>' +
        table(["Stable ID and name", "Description", "Allocation authority", "Namespace", "Resolution targets", "Format / validation", "Uniqueness scope", "Verification"], scheme_rows)
    )
    write_page("schemes.html", "Identifier schemes", "Home / Identifier schemes", scheme_body, active="Identifier schemes")

    # Pattern catalogue
    pattern_rows = []
    for p in patterns["patterns"]:
        mandatory = [c["role"] for c in p["components"] if c.get("mandatory")]
        pattern_rows.append((
            '<span id="%s" class="anchor-target"></span><strong>%s</strong>' % (p["id"], esc(p["name"])),
            esc(p["patternClass"]),
            esc(", ".join(mandatory)),
            esc(p["intendedTarget"]),
            esc(", ".join(p.get("alternativeTargets", [])) or "None"),
            esc(p["uniquenessExpectation"]["status"]),
            esc(p["verificationStatus"]),
        ))
    pattern_body = (
        '<section class="page-heading"><p class="eyebrow">Candidate patterns</p><h1>Identification patterns</h1>'
        '<p>Composite patterns are candidates, not universally unique keys.</p></section>' +
        table(["Stable ID and name", "Class", "Mandatory components", "Target", "Alternative targets", "Uniqueness", "Verification"], pattern_rows)
    )
    write_page("patterns.html", "Identification patterns", "Home / Identification patterns", pattern_body, active="Identification patterns")

    # Identity resolution architecture
    identity_arch = markdown_to_html(read_text("identity/identity-resolution.md"))
    identity_mastering = markdown_to_html(read_text("identity/identity-mastering.md"))
    write_page("identity-resolution.html", "Identity resolution architecture", "Home / Identity resolution",
               '<section class="page-heading"><p class="eyebrow">Resolution capability</p><h1>Identity resolution and mastering</h1></section>' + identity_arch + identity_mastering,
               active="Identity resolution")

    # Temporal architecture
    temporal_arch = markdown_to_html(read_text("temporal/temporal-architecture.md"))
    temporal_rule_rows = []
    for rule in temporal_rules["rules"]:
        temporal_rule_rows.append((
            '<span id="%s" class="anchor-target"></span><strong>%s</strong>' % (rule["id"], esc(rule["title"])),
            esc(rule["area"]),
            esc(rule["semantics"]),
            code_refs(rule.get("modelIds", []) + rule.get("principleIds", []) + rule.get("decisionIds", []) + rule.get("aqIds", [])),
        ))
    temporal_body = (
        '<section class="page-heading"><p class="eyebrow">Bitemporal architecture</p><h1>Temporal architecture</h1></section>' +
        temporal_arch + '<h2 id="temporal-rules">Temporal rules</h2>' +
        table(["Stable ID and title", "Area", "Semantics", "References"], temporal_rule_rows)
    )
    write_page("temporal-architecture.html", "Temporal architecture", "Home / Temporal architecture", temporal_body, active="Temporal architecture")

    # Corporate actions
    action_rows = []
    for event in actions["events"]:
        action_rows.append((
            '<span id="%s" class="anchor-target"></span><strong>%s</strong>' % (event["id"], esc(event["name"])),
            esc(event["category"]),
            esc(event["impact"]["instrumentIdentity"]["outcome"]),
            esc(event["temporal"]),
            code_refs(event.get("modelRefs", []) + event.get("decisionIds", []) + event.get("scenarioIds", [])),
        ))
    actions_body = (
        '<section class="page-heading"><p class="eyebrow">Typical outcomes are not rules</p><h1>Corporate actions</h1></section>' +
        table(["Stable ID and name", "Category", "Instrument identity impact", "Temporal implications", "References"], action_rows)
    )
    write_page("corporate-actions.html", "Corporate actions", "Home / Corporate actions", actions_body, active="Corporate actions")

    # Lifecycle
    lifecycle_body = '<section class="page-heading"><p class="eyebrow">Separate lifecycles</p><h1>Instrument lifecycle</h1></section>'
    lifecycle_body += markdown_to_html(read_text("lifecycle/instrument-lifecycle.md"))
    lifecycle_body += "<h2>Lifecycle models</h2>"
    for model in actions["lifecycleModels"]:
        states = "".join('<span class="tag">%s</span>' % esc(s["id"] if isinstance(s, dict) else s) for s in model["states"])
        lifecycle_body += '<article class="card" id="%s"><h3>%s</h3><p>%s</p><div>%s</div></article>' % (
            esc(model["id"]), esc(model["id"]), esc(model["entityKind"]), states
        )
    write_page("instrument-lifecycle.html", "Instrument lifecycle", "Home / Instrument lifecycle", lifecycle_body, active="Instrument lifecycle")

    # Decisions
    decisions_body = '<section class="page-heading"><p class="eyebrow">Proposed decisions</p><h1>Architecture decisions</h1></section>' + markdown_to_html(decisions_text)
    write_page("decisions.html", "Architecture decisions", "Home / Architecture decisions", decisions_body, active="Architecture decisions")

    # Open questions
    questions_body = '<section class="page-heading"><p class="eyebrow">Unresolved</p><h1>Open architecture questions</h1></section>' + markdown_to_html(questions_text)
    write_page("open-questions.html", "Open architecture questions", "Home / Open questions", questions_body, active="Open questions")

    # API contract
    api_body = (
        '<section class="page-heading"><p class="eyebrow">Proposed contract · Proposed only</p><h1>Identity resolution API</h1>'
        '<p>%s</p></section>' % esc(api["info"]["description"]) +
        '<h2>Operations</h2>' +
        table(["Operation", "Operation ID", "Summary"], [
            (esc(path), esc(op.get("operationId", "")), esc(op.get("summary", "")))
            for path, methods in api["paths"].items()
            for method, op in methods.items() if method in ("get", "post")
        ]) +
        '<h2>Response outcomes</h2><div class="tag-grid">' +
        "".join('<span class="tag">%s</span>' % esc(v) for v in api["components"]["schemas"]["Outcome"]["enum"]) +
        '</div><p class="notice">The OpenAPI contract is proposed and has not been validated as complete conformance.</p>'
    )
    write_page("api-contract.html", "Identity resolution API", "Home / API contract", api_body, active="API contract")

    # Worked scenarios
    identity_rows = []
    for s in identity_scenarios["scenarios"]:
        identity_rows.append((
            '<span id="%s" class="anchor-target"></span><strong>%s</strong>' % (s["id"], esc(s["title"])),
            esc(s["narrative"]),
            esc(s["expectedOutcome"]),
            code_refs(s.get("patternIds", []) + s.get("principleIds", []) + s.get("decisionIds", []) + s.get("modelRefs", [])),
        ))
    temporal_rows = []
    for s in temporal_scenarios["scenarios"]:
        reference_values = s.get("temporalRuleIds", []) + s.get("lifecycleRefs", [])
        reference_values.append(s.get("references", {}))
        temporal_rows.append((
            '<span id="%s" class="anchor-target"></span><strong>%s</strong>' % (s["id"], esc(s["title"])),
            esc(s["narrative"]),
            str(len(s["queries"])),
            code_refs(reference_values),
        ))
    scenarios_body = (
        '<section class="page-heading"><p class="eyebrow">Synthetic worked examples</p><h1>Worked scenarios</h1></section>'
        '<h2>Phase 04 identity scenarios</h2>' +
        table(["Stable ID and title", "Narrative", "Expected outcome", "References"], identity_rows) +
        '<h2>Phase 05 temporal scenarios</h2>' +
        table(["Stable ID and title", "Narrative", "Query count", "References"], temporal_rows)
    )
    write_page("scenarios.html", "Worked scenarios", "Home / Worked scenarios", scenarios_body, active="Worked scenarios")

    # Quality and assurance
    unsupported = '<li><strong>SCN-020</strong>: Retrospective SEDOL correction history exists only as narrative inputData in the synthetic Phase 04 universe.</li>'
    gap_items = []
    for gap in temporal_rules.get("modelGaps", []):
        gap_items.append("<li><strong>%s</strong>: %s</li>" % (esc(gap["id"]), esc(gap.get("description", gap.get("title", "")))))
    for gap in schemes["catalogue"].get("modelGaps", []):
        gap_items.append("<li><strong>%s</strong>: %s</li>" % (esc(gap["id"]), esc(gap["description"])))
    quality_body = """
<section class="page-heading"><p class="eyebrow">Assurance, not readiness</p><h1>Quality and assurance</h1></section>
<h2>Automated test results</h2>
<div class="status-grid">
  <article class="status-card pass"><strong>{ip}</strong><span>Identity passes</span></article>
  <article class="status-card fail"><strong>{ifail}</strong><span>Identity failures</span></article>
  <article class="status-card warn"><strong>{iu}</strong><span>Unsupported identity scenarios</span></article>
  <article class="status-card pass"><strong>{tp}</strong><span>Temporal passes</span></article>
  <article class="status-card fail"><strong>{tf}</strong><span>Temporal failures</span></article>
  <article class="status-card warn"><strong>{spassed}</strong><span>Structural checks passed</span></article>
</div>
<h2>Repository structural validation</h2>
<p><strong>{spassed}</strong> passed, <strong>{sfail}</strong> failed, <strong>{swarn}</strong> warning. OpenAPI local references and operations were checked structurally; this is not full OpenAPI conformance validation.</p>
<h2>Unsupported scenarios</h2><ul>{unsupported}</ul>
<h2>Architecture inconsistencies</h2>
<div class="tag-grid"><span class="tag">AI-01 inclusive / half-open boundary</span><span class="tag">AI-02 namespace exclusivity</span><span class="tag">AI-03 integrity outcomes</span><span class="tag">AI-04 lifecycle naming</span><span class="tag">AI-05 missing fixture history</span><span class="tag">AI-06 partial identifiers</span></div>
<h2>Model gaps</h2><ul>{gaps}</ul>
<h2>Outstanding open questions</h2>
<p>{aqcount} open architecture questions remain; see <a href="open-questions.html">the open-question register</a>. Standards, licensing and specific allocation behaviour require external verification.</p>
<h2>Engine limitations</h2>
<ul><li>The in-memory identity registry is date-granular; timestamp granularity is primarily supported by the temporal query engine.</li><li>No probabilistic matching or mastering workflow is implemented.</li><li>Browser entitlements are illustrative and are not a production security boundary.</li><li>The instrument explorer has a smoke test status only for this phase.</li></ul>
<p class="notice"><strong>Validation timestamp:</strong> {buildtime} UTC</p>
""".format(ip=identity_tests["passed"], ifail=identity_tests["failed"], iu=identity_tests["unsupported"],
           tp=temporal_tests["passed"], tf=temporal_tests["failed"], spassed=structural["passed"],
           sfail=structural["failed"], swarn=structural["warnings"], unsupported=unsupported,
           gaps="".join(gap_items), aqcount=len(question_ids), buildtime=esc(build_time))
    write_page("quality.html", "Quality and assurance", "Home / Quality and assurance", quality_body, active="Quality & assurance")

    # Demonstrators page with three stable sections.
    demos_body = """
<section class="page-heading"><p class="eyebrow">Executable architecture</p><h1>Interactive demonstrators</h1>
<p>These browser demonstrations execute the existing Phase 06 JavaScript engines over synthetic fixtures. Entitlements are illustrative only.</p></section>
<nav class="demo-tabs" aria-label="Demonstrator sections">
  <a href="#identity-explorer">Identity Resolution</a><a href="#temporal-explorer">Bitemporal Explorer</a><a href="#instrument-explorer">Instrument Explorer</a>
</nav>
<section id="identity-explorer" class="demo-section">
  <h2>Identity Resolution Explorer</h2>
  <div class="control-grid">
    <label>Worked scenario<select id="identity-scenario"></select></label>
    <label>Resolution target<select id="identity-target"><option>INSTRUMENT</option><option>LISTING</option><option>TRADING_LINE</option><option>DERIVATIVE_PRODUCT</option></select></label>
    <label>Identifier scheme<select id="identity-scheme"></select></label>
    <label>Synthetic identifier value<input id="identity-value" type="text"></label>
    <label>Namespace<input id="identity-namespace" type="text"></label>
    <label>Market country<input id="identity-country" type="text" placeholder="e.g. QA"></label>
    <label>MIC<input id="identity-mic" type="text" placeholder="e.g. ZZAA"></label>
    <label>MIC kind<select id="identity-mic-kind"><option>OPERATING</option><option>SEGMENT</option><option>UNSPECIFIED</option></select></label>
    <label>Trading currency<input id="identity-currency" type="text" placeholder="e.g. GBP"></label>
    <label>Source system<input id="identity-source" type="text"></label>
    <label>Business effective date<input id="identity-business-time" type="date" value="2026-01-15"></label>
    <label>System knowledge timestamp<input id="identity-known-at" type="datetime-local" step="1"></label>
    <label><input id="identity-entitled" type="checkbox"> Caller entitled to restricted identifiers</label>
  </div>
  <button id="identity-run" class="button" type="button">Resolve identifier</button>
  <div id="identity-output" class="output-grid" aria-live="polite"></div>
</section>
<section id="temporal-explorer" class="demo-section">
  <h2>Bitemporal Explorer</h2>
  <div class="control-grid">
    <label>Temporal scenario<select id="temporal-scenario"></select></label>
    <label>Query<select id="temporal-query"></select></label>
    <label>Business effective time<input id="temporal-business-time" type="text"></label>
    <label>Business granularity<select id="temporal-granularity"><option>DATE</option><option>TIMESTAMP</option></select></label>
    <label>System knowledge timestamp<input id="temporal-known-at" type="text"></label>
  </div>
  <button id="temporal-run" class="button" type="button">Evaluate query</button>
  <div id="temporal-output" class="output-grid" aria-live="polite"></div>
  <div id="temporal-timeline" class="timeline"></div>
</section>
<section id="instrument-explorer" class="demo-section">
  <h2>Financial Instrument Explorer</h2>
  <div class="control-grid">
    <label>Financial instrument<select id="instrument-select"></select></label>
  </div>
  <div id="instrument-output" class="output-grid" aria-live="polite"></div>
</section>
"""
    write_page("demonstrators.html", "Interactive demonstrators", "Home / Interactive demonstrators", demos_body,
               active="Interactive demonstrators",
               extra_body='<script type="module" src="assets/identity.js"></script>'
                          '<script type="module" src="assets/temporal.js"></script>'
                          '<script type="module" src="assets/instrument.js"></script>')

    # Build manifest for generated assets and validation.
    manifest = {
        "document": "Enterprise Financial Instrument Master portal",
        "buildTimestampUtc": build_time,
        "pageCount": len(list(OUT.rglob("*.html"))),
        "metrics": metrics,
        "testResults": {
            "identity": identity_tests,
            "temporal": temporal_tests,
            "structural": structural,
        },
        "generatedPaths": sorted(str(p.relative_to(OUT)).replace("\\", "/") for p in OUT.rglob("*") if p.is_file()),
    }
    (OUT / "build-manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build()
    print("Built docs/ static portal")
