#!/usr/bin/env python3
"""Compile authoritative granular YAML sources into the existing model views."""

import argparse
import json
import re
import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]


def load_yaml_files(directory, prefix):
    files = sorted(directory.glob("*.yaml"), key=lambda path: path.name)
    records = []
    seen = set()
    pattern = re.compile(r"{}-\d{{3}}".format(prefix))
    for path in files:
        record = yaml.safe_load(path.read_text(encoding="utf-8"))
        if not isinstance(record, dict) or not pattern.fullmatch(record.get("id", "")):
            raise ValueError("Invalid {} record in {}".format(prefix, path))
        if path.stem != record["id"]:
            raise ValueError("File name and ID differ: {}".format(path))
        if record["id"] in seen:
            raise ValueError("Duplicate ID: {}".format(record["id"]))
        seen.add(record["id"])
        records.append(record)
    return records


def validate_references(model):
    entity_ids = {item["id"] for item in model["entities"]}
    for relationship in model["relationships"]:
        for endpoint in ("from", "to"):
            if relationship[endpoint] not in entity_ids:
                raise ValueError(
                    "{} references unknown entity {}".format(
                        relationship["id"], relationship[endpoint]
                    )
                )
    for generalisation in model["generalisations"]:
        referenced = [generalisation["parent"]] + generalisation["children"]
        missing = sorted(set(referenced) - entity_ids)
        if missing:
            raise ValueError(
                "{} references unknown entities {}".format(
                    generalisation["id"], ", ".join(missing)
                )
            )


def compact_json(value):
    return json.dumps(value, ensure_ascii=False, separators=(", ", ": "))


def render_json(model):
    lines = ["{"]
    items = list(model.items())
    for index, (key, value) in enumerate(items):
        prefix = "  " + json.dumps(key) + ": "
        suffix = "," if index < len(items) - 1 else ""
        if key == "model":
            rendered = json.dumps(value, ensure_ascii=False, indent=2)
            lines.extend(
                [prefix + rendered.splitlines()[0]]
                + ["  " + line for line in rendered.splitlines()[1:-1]]
                + ["  " + rendered.splitlines()[-1] + suffix]
            )
        elif isinstance(value, list):
            lines.append(prefix + "[")
            for record_index, record in enumerate(value):
                record_suffix = "," if record_index < len(value) - 1 else ""
                lines.append("    " + compact_json(record) + record_suffix)
            lines.append("  ]" + suffix)
        else:
            lines.append(prefix + json.dumps(value, ensure_ascii=False) + suffix)
    lines.append("}")
    return "\n".join(lines) + "\n"


def table_cell(value):
    return str(value).replace("|", r"\|")


def render_conceptual_markdown(template, model):
    entity_names = {item["id"]: item["name"] for item in model["entities"]}
    entities = []
    for entity in model["entities"]:
        refs = entity.get("glossaryRefs", [])
        note = entity.get("documentationNote", "")
        entities.append(
            "| {} | {} | {} | {} |".format(
                entity["id"],
                table_cell(entity["name"]),
                ", ".join(refs),
                table_cell(note),
            )
        )
    generalisations = []
    for item in model["generalisations"]:
        generalisations.append(
            "| {} | {} | {} | {} / {} |".format(
                item["id"],
                entity_names[item["parent"]],
                ", ".join(entity_names[child] for child in item["children"]),
                item["disjointness"],
                item["completeness"],
            )
        )
    extensions = ", ".join(
        "{} {}".format(item["id"], item["name"])
        for item in model["proposedGlossaryExtensions"]
    )
    counts = (
        "{} entities, {} relationships, {} generalisations, {} constraints, "
        "{} proposed glossary extensions"
    ).format(
        len(model["entities"]),
        len(model["relationships"]),
        len(model["generalisations"]),
        len(model["constraints"]),
        len(model["proposedGlossaryExtensions"]),
    )
    result = template.replace("{{COUNTS}}", counts)
    result = result.replace("{{ENTITY_INDEX}}", "\n".join(entities))
    result = result.replace("{{GENERALISATIONS}}", "\n".join(generalisations))
    result = result.replace("{{EXTENSIONS}}", "Proposed glossary extensions: " + extensions)
    return result


def render_glossary(template, concepts):
    result = template
    for section in sorted({item["section"] for item in concepts}):
        placeholder = "{{CONCEPTS_{}}}".format(section)
        if result.count(placeholder) != 1:
            raise ValueError("Glossary section {} requires one template placeholder".format(section))
        rows = [
            "| ID | Concept | Proposed definition | Semantic distinctions |",
            "| --- | --- | --- | --- |",
        ]
        for concept in concepts:
            if concept["section"] == section:
                rows.append(
                    "| {} | {} | {} | {} |".format(
                        concept["id"],
                        table_cell(concept["name"]),
                        table_cell(concept["definition"]),
                        table_cell(concept["semanticDistinctions"]),
                    )
                )
        result = result.replace(placeholder, "\n".join(rows))
    if re.search(r"\{CONCEPTS_\d+\}", result):
        raise ValueError("Glossary template contains an unfilled concept section")
    return "<!-- Generated by tools/compile_model.py; do not edit. -->\n\n" + result


def build_outputs():
    model_metadata = yaml.safe_load(
        (ROOT / "models/conceptual/model.yaml").read_text(encoding="utf-8")
    )
    entity_sources = load_yaml_files(ROOT / "models/conceptual/entities", "CE")
    entities = [
        {key: value for key, value in item.items() if key != "documentationNote"}
        for item in entity_sources
    ]
    relationships = load_yaml_files(ROOT / "models/conceptual/relationships", "CR")
    generalisations = load_yaml_files(ROOT / "models/conceptual/generalisations", "CG")
    constraints = load_yaml_files(ROOT / "models/conceptual/constraints", "CC")
    traceability = load_yaml_files(ROOT / "models/conceptual/traceability", "TR")
    concepts = load_yaml_files(ROOT / "glossary/concepts", "CON")
    extensions = load_yaml_files(ROOT / "glossary/extensions", "PGX")
    for extension in extensions:
        extension.pop("status", None)
    model = {
        "model": model_metadata,
        "proposedGlossaryExtensions": extensions,
        "entities": entities,
        "relationships": relationships,
        "generalisations": generalisations,
        "constraints": constraints,
        "traceability": traceability,
    }
    validate_references(model)
    conceptual_template = (
        ROOT / "tools/templates/conceptual-model.md"
    ).read_text(encoding="utf-8")
    glossary_template = (
        ROOT / "tools/templates/business-glossary.md"
    ).read_text(encoding="utf-8")
    outputs = {
        ROOT / "models/conceptual/conceptual-model.json": render_json(model),
        ROOT / "models/conceptual/conceptual-model.md": render_conceptual_markdown(
            conceptual_template, dict(model, entities=entity_sources)
        ),
        ROOT / "glossary/business-glossary.md": render_glossary(
            glossary_template, concepts
        ),
    }
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="fail if any generated model or glossary output is stale",
    )
    args = parser.parse_args()
    outputs = build_outputs()
    stale = []
    for path, content in outputs.items():
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                stale.append(path.relative_to(ROOT).as_posix())
        else:
            with path.open("w", encoding="utf-8", newline="\n") as output:
                output.write(content)
    if stale:
        print("Generated outputs are stale: " + ", ".join(stale), file=sys.stderr)
        return 1
    if args.check:
        print("Generated model and glossary outputs are current.")
    else:
        print("Generated conceptual model and business glossary.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
