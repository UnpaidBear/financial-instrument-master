#!/usr/bin/env python3
"""Structural validator for the canonical machine-readable artefacts (Phase 06).

Standard library only; compatible with Python 3.8+. Validates explicit scopes, not every repository file.
It checks structure and reference integrity, not semantic correctness, and not full OpenAPI conformance.

Usage: python tools/validate_repository.py [--json] [--root PATH]
Exit code 0 when no errors are found, 1 otherwise. Warnings do not fail the run.
"""
import json
import os
import re
import sys

SCOPES = {
    "conceptual-model": "models/conceptual/conceptual-model.json",
    "logical-model": "models/logical/logical-model.json",
    "identifier-schemes": "identity/identifier-schemes.json",
    "identification-patterns": "identity/identification-patterns.json",
    "temporal-rules": "temporal/temporal-rules.json",
    "corporate-action-impact": "lifecycle/corporate-action-impact.json",
    "identity-scenarios": "examples/identity-resolution-scenarios.json",
    "temporal-scenarios": "examples/temporal-resolution-scenarios.json",
    "openapi": "contracts/api/identity-resolution.openapi.json",
}
MARKDOWN_SOURCES = {
    "PRN": ("architecture/principles.md", re.compile(r"^#{2,3}\s+(PRN-\d{3})\b", re.M)),
    "ADR": ("decisions/decision-register.md", re.compile(r"^#{2,3}\s+(ADR-\d{3})\b", re.M)),
    "AQ": ("architecture/open-questions.md", re.compile(r"^#{2,4}\s+(AQ-\d{3})\b", re.M)),
}
CHECKED_PREFIXES = ["PRN", "ADR", "AQ", "TMP", "CAE", "TSC", "SCN", "SCH", "IDP", "RUL", "EVD", "LCM", "LCT", "GAP"]
TOKEN = re.compile(r"\b(PRN|ADR|AQ|TMP|CAE|TSC|SCN|SCH|IDP|RUL|EVD|LCM|LCT|GAP)-([A-Z]?\d{1,3})\b")
MODEL_TOKEN = re.compile(r"^(CE|LE|LA|CL|PAT)-[0-9A-Z-]+$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def form(v):
    if not isinstance(v, str):
        return None
    if DATE_RE.match(v):
        return "DATE"
    if TS_RE.match(v):
        return "TIMESTAMP"
    return None


class Report:
    def __init__(self):
        self.checks = []

    def add(self, scope, name, errors, warnings=None, detail=None):
        status = "FAIL" if errors else ("WARN" if warnings else "PASS")
        self.checks.append({
            "scope": scope, "check": name, "status": status,
            "errors": errors[:25], "errorCount": len(errors),
            "warnings": (warnings or [])[:25], "warningCount": len(warnings or []),
            "detail": detail,
        })

    def summary(self):
        s = {"passed": 0, "failed": 0, "warnings": 0}
        for c in self.checks:
            if c["status"] == "PASS":
                s["passed"] += 1
            elif c["status"] == "FAIL":
                s["failed"] += 1
            else:
                s["warnings"] += 1
        return s


def walk(node, path=""):
    """Yields (path, string) for every string value in a JSON structure."""
    if isinstance(node, dict):
        for k, v in node.items():
            for item in walk(v, path + "/" + str(k)):
                yield item
    elif isinstance(node, list):
        for i, v in enumerate(node):
            for item in walk(v, path + "/" + str(i)):
                yield item
    elif isinstance(node, str):
        yield path, node


def collect_ids(node, out):
    if isinstance(node, dict):
        if isinstance(node.get("id"), str):
            out.append(node["id"])
        for v in node.values():
            collect_ids(v, out)
    elif isinstance(node, list):
        for v in node:
            collect_ids(v, out)


def dupes(items):
    seen, d = set(), []
    for i in items:
        if i in seen and i not in d:
            d.append(i)
        seen.add(i)
    return d


def run(root):
    rep = Report()
    docs = {}

    for scope, rel in SCOPES.items():
        p = os.path.join(root, rel.replace("/", os.sep))
        try:
            with open(p, "r", encoding="utf-8") as f:
                docs[scope] = json.load(f)
            rep.add(scope, "json-parse", [])
        except (OSError, ValueError) as e:
            rep.add(scope, "json-parse", ["%s: %s" % (rel, e)])

    def have(*names):
        return all(n in docs for n in names)

    reg = {}
    for prefix, (rel, rx) in MARKDOWN_SOURCES.items():
        p = os.path.join(root, rel.replace("/", os.sep))
        try:
            with open(p, "r", encoding="utf-8") as f:
                reg[prefix] = set(rx.findall(f.read()))
            rep.add("registers", "%s-ids-loaded" % prefix, [] if reg[prefix] else ["no %s headings found in %s" % (prefix, rel)],
                    detail={"count": len(reg[prefix])})
        except OSError as e:
            reg[prefix] = set()
            rep.add("registers", "%s-ids-loaded" % prefix, [str(e)])

    def ids_of(scope, key):
        d = docs.get(scope, {})
        return [x["id"] for x in d.get(key, []) if isinstance(x, dict) and "id" in x]

    registry_lists = [
        ("SCH", "identifier-schemes", "schemes"), ("IDP", "identification-patterns", "patterns"),
        ("TMP", "temporal-rules", "rules"), ("GAP", "temporal-rules", "modelGaps"),
        ("CAE", "corporate-action-impact", "events"), ("EVD", "corporate-action-impact", "evidenceTypes"),
        ("LCM", "corporate-action-impact", "lifecycleModels"), ("SCN", "identity-scenarios", "scenarios"),
        ("TSC", "temporal-scenarios", "scenarios"),
    ]
    for prefix, scope, key in registry_lists:
        if scope not in docs:
            continue
        ids = ids_of(scope, key)
        reg.setdefault(prefix, set()).update(ids)
        rep.add(scope, "unique-%s-ids" % prefix, ["duplicate: %s" % d for d in dupes(ids)], detail={"count": len(ids)})
    if "identifier-schemes" in docs:
        gaps = [g.get("id") for g in docs["identifier-schemes"].get("catalogue", {}).get("modelGaps", []) if isinstance(g, dict)]
        reg.setdefault("GAP", set()).update(gaps)
        rep.add("identifier-schemes", "unique-GAP-ids", ["duplicate: %s" % d for d in dupes(gaps)], detail={"count": len(gaps)})
    if "identification-patterns" in docs:
        rules = [r.get("id") for r in docs["identification-patterns"].get("catalogue", {}).get("commonRules", []) if isinstance(r, dict)]
        reg["RUL"] = set(rules)
        rep.add("identification-patterns", "unique-RUL-ids", ["duplicate: %s" % d for d in dupes(rules)], detail={"count": len(rules)})
    if "corporate-action-impact" in docs:
        lct = []
        for m in docs["corporate-action-impact"].get("lifecycleModels", []):
            lct.extend(t["id"] for t in m.get("transitions", []) if "id" in t)
        reg["LCT"] = set(lct)
        rep.add("corporate-action-impact", "unique-LCT-ids", ["duplicate: %s" % d for d in dupes(lct)], detail={"count": len(lct)})

    model_ids = set()
    for scope in ("conceptual-model", "logical-model"):
        if scope in docs:
            found = []
            collect_ids(docs[scope], found)
            rep.add(scope, "unique-entity-ids", ["duplicate: %s" % d for d in dupes([i for i in found if re.match(r"^(CE|LE)-", i)])],
                    detail={"idCount": len(found)})
            model_ids.update(found)
            for _, s in walk(docs[scope]):
                if MODEL_TOKEN.match(s):
                    model_ids.add(s)

    def check_refs(root_node):
        errors, scanned = [], 0
        for path, s in walk(root_node):
            for m in TOKEN.finditer(s):
                pre = m.group(1)
                if pre not in CHECKED_PREFIXES or not reg.get(pre):
                    continue
                scanned += 1
                tok = "%s-%s" % (pre, m.group(2))
                if tok not in reg[pre]:
                    errors.append("%s: unknown %s" % (path, tok))
        return errors, scanned

    artefact_scopes = ("identifier-schemes", "identification-patterns", "temporal-rules", "corporate-action-impact",
                       "identity-scenarios", "temporal-scenarios")
    for scope in artefact_scopes:
        if scope in docs:
            errs, n = check_refs(docs[scope])
            rep.add(scope, "cross-reference-integrity", errs, detail={"referencesChecked": n})

    def check_model_refs(scope, key_names):
        errors, counter = [], [0]

        def visit(node, path):
            if isinstance(node, dict):
                for k, v in node.items():
                    if k in key_names and isinstance(v, list):
                        for x in v:
                            if isinstance(x, str) and MODEL_TOKEN.match(x):
                                counter[0] += 1
                                if x not in model_ids:
                                    errors.append("%s/%s: unknown model ID %s" % (path, k, x))
                    visit(v, path + "/" + k)
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    visit(v, path + "/" + str(i))
        visit(docs[scope], "")
        return errors, counter[0]

    for scope in artefact_scopes:
        if scope in docs and model_ids:
            errs, n = check_model_refs(scope, {"modelRefs", "modelIds", "relatedModelIds", "modelReferences"})
            rep.add(scope, "model-reference-integrity", errs, detail={"referencesChecked": n})

    if have("corporate-action-impact", "temporal-scenarios"):
        ev_to_sc = {e["id"]: set(e.get("scenarioIds", [])) for e in docs["corporate-action-impact"].get("events", [])}
        sc_to_ev = {s["id"]: set(s.get("eventIds", [])) for s in docs["temporal-scenarios"].get("scenarios", [])}
        errs = []
        for ev, scs in ev_to_sc.items():
            for sc in scs:
                if sc not in sc_to_ev:
                    errs.append("%s lists unknown scenario %s" % (ev, sc))
                elif ev not in sc_to_ev[sc]:
                    errs.append("%s -> %s is not reciprocated" % (ev, sc))
        for sc, evs in sc_to_ev.items():
            for ev in evs:
                if ev not in ev_to_sc:
                    errs.append("%s lists unknown event %s" % (sc, ev))
                elif sc not in ev_to_sc[ev]:
                    errs.append("%s -> %s is not reciprocated" % (sc, ev))
        rep.add("events-scenarios", "reciprocal-references", errs)

    if "corporate-action-impact" in docs:
        errs = []
        for m in docs["corporate-action-impact"].get("lifecycleModels", []):
            states = set(s["id"] if isinstance(s, dict) else s for s in m.get("states", []))
            for t in m.get("transitions", []):
                frm = t.get("from")
                for f in (frm if isinstance(frm, list) else [frm]):
                    if f not in states:
                        errs.append("%s %s: unknown from-state %s" % (m["id"], t.get("id"), f))
                if t.get("to") not in states:
                    errs.append("%s %s: unknown to-state %s" % (m["id"], t.get("id"), t.get("to")))
        known = reg.get("LCT", set())
        for e in docs["corporate-action-impact"].get("events", []):
            for t in e.get("lifecycleTransitions", []):
                if isinstance(t, str) and t.startswith("LCT-") and t not in known:
                    errs.append("%s: unknown transition %s" % (e["id"], t))
        rep.add("corporate-action-impact", "lifecycle-transition-references", errs)

    if have("temporal-scenarios", "temporal-rules"):
        errs = []
        for s in docs["temporal-scenarios"].get("scenarios", []):
            for r in s.get("temporalRuleIds", []):
                if r not in reg.get("TMP", set()):
                    errs.append("%s: unknown temporal rule %s" % (s["id"], r))
        rep.add("temporal-scenarios", "scenario-rule-references", errs)
    if have("identity-scenarios", "identification-patterns"):
        errs = []
        for s in docs["identity-scenarios"].get("scenarios", []):
            for p in s.get("patternIds") or []:
                if p not in reg.get("IDP", set()):
                    errs.append("%s: unknown pattern %s" % (s["id"], p))
            for i in s.get("resolutionRequest", {}).get("identifiers", []):
                if i.get("schemeId") and i["schemeId"] not in reg.get("SCH", set()):
                    errs.append("%s: unknown scheme %s" % (s["id"], i["schemeId"]))
        rep.add("identity-scenarios", "scenario-pattern-and-scheme-references", errs)

    def interval_problems(rec, rid, errors):
        for a, b in (("validFrom", "validTo"), ("recordedFrom", "recordedTo")):
            x, y = rec.get(a), rec.get(b)
            if x is None or y is None:
                continue
            if form(x) is None or form(y) is None:
                errors.append("%s: %s/%s not a date or UTC timestamp" % (rid, a, b))
            elif form(x) != form(y):
                errors.append("%s: %s/%s mix date and timestamp forms" % (rid, a, b))
            elif not x < y:
                errors.append("%s: %s >= %s (half-open interval must be non-empty)" % (rid, a, b))

    if "temporal-scenarios" in docs:
        errors, n = [], 0
        for s in docs["temporal-scenarios"].get("scenarios", []):
            for r in s.get("fixture", {}).get("records", []):
                n += 1
                interval_problems(r, "%s/%s" % (s["id"], r.get("id")), errors)
        rep.add("temporal-scenarios", "interval-consistency", errors, detail={"recordsChecked": n})
    if "identity-scenarios" in docs:
        errors, warnings = [], []
        u = docs["identity-scenarios"].get("syntheticUniverse", {})
        for l in u.get("listings", []):
            hist = l.get("tickerHistory", [])
            for i, h in enumerate(hist):
                interval_problems(h, "%s/tickerHistory/%d" % (l["id"], i), errors)
                nxt = hist[i + 1] if i + 1 < len(hist) else None
                if h.get("validTo") and nxt and nxt.get("validFrom") and h["validTo"] != nxt["validFrom"]:
                    warnings.append("%s: validTo %s differs from next validFrom %s (inclusive-style end, AI-01 / TMP-001); not reinterpreted"
                                    % (l["id"], h["validTo"], nxt["validFrom"]))
        rep.add("identity-scenarios", "interval-consistency", errors, warnings)

    if "openapi" in docs:
        spec, errs, n = docs["openapi"], [], 0
        stack = [spec]
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                r = node.get("$ref")
                if isinstance(r, str):
                    n += 1
                    if not r.startswith("#/"):
                        errs.append("non-local $ref %s" % r)
                    else:
                        cur = spec
                        for part in r[2:].split("/"):
                            part = part.replace("~1", "/").replace("~0", "~")
                            if isinstance(cur, dict) and part in cur:
                                cur = cur[part]
                            else:
                                errs.append("unresolved $ref %s" % r)
                                break
                stack.extend(node.values())
            elif isinstance(node, list):
                stack.extend(node)
        ops, op_ids = 0, []
        for item in spec.get("paths", {}).values():
            for m, op in item.items():
                if m in ("get", "post", "put", "patch", "delete") and isinstance(op, dict):
                    ops += 1
                    if "operationId" in op:
                        op_ids.append(op["operationId"])
        errs.extend("duplicate operationId %s" % d for d in dupes(op_ids))
        if not str(spec.get("openapi", "")).startswith("3.1"):
            errs.append("openapi version is not 3.1.x")
        rep.add("openapi", "local-reference-and-operation-integrity", errs,
                detail={"refsChecked": n, "operations": ops, "note": "structural only; not a conformance validation"})
    return rep


def main(argv):
    root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    as_json = "--json" in argv
    if "--root" in argv:
        root = os.path.abspath(argv[argv.index("--root") + 1])
    rep = run(root)
    summary = rep.summary()
    if as_json:
        print(json.dumps({"summary": summary, "checks": rep.checks}, indent=2))
    else:
        for c in rep.checks:
            extra = " " + json.dumps(c["detail"], sort_keys=True) if c["detail"] else ""
            print("%-5s %-26s %-44s%s" % (c["status"], c["scope"], c["check"], extra))
            for e in c["errors"]:
                print("        error: %s" % e)
            for w in c["warnings"]:
                print("        warning: %s" % w)
        print("")
        print("Summary: passed=%d failed=%d warnings=%d" % (summary["passed"], summary["failed"], summary["warnings"]))
        print("VALIDATION_JSON " + json.dumps({"summary": summary, "scopes": sorted(set(c["scope"] for c in rep.checks))}))
    return 1 if summary["failed"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
