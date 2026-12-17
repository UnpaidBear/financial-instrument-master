#!/usr/bin/env python3
"""Check the committed portal against a fresh build without modifying it."""

import re
import sys
import tempfile
from pathlib import Path

import build_portal


TIMESTAMP = r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z"


def comparable_content(path, relative):
    content = path.read_bytes()
    if relative.as_posix() not in ("build-manifest.json", "dashboard.html", "quality.html"):
        if relative.suffix in (".html", ".json", ".md", ".css", ".js", ".mjs", ".svg"):
            return content.replace(b"\r\n", b"\n")
        return content
    text = content.decode("utf-8").replace("\r\n", "\n")
    if relative.as_posix() == "build-manifest.json":
        text = re.sub(r'("buildTimestampUtc":\s*")' + TIMESTAMP, r"\1<TIMESTAMP>", text)
    else:
        text = re.sub(r"(Validation timestamp:</strong> )" + TIMESTAMP, r"\1<TIMESTAMP>", text)
    return text.encode("utf-8")


def compare_portals(committed, generated):
    committed_files = {path.relative_to(committed) for path in committed.rglob("*") if path.is_file()}
    generated_files = {path.relative_to(generated) for path in generated.rglob("*") if path.is_file()}
    different = committed_files ^ generated_files
    for relative in committed_files & generated_files:
        if comparable_content(committed / relative, relative) != comparable_content(
            generated / relative, relative
        ):
            different.add(relative)
    return different


def main():
    committed = build_portal.OUT
    with tempfile.TemporaryDirectory(prefix="fim-portal-check-") as directory:
        generated = Path(directory) / "docs"
        build_portal.OUT = generated
        build_portal.ASSETS = generated / "assets"
        build_portal.build()
        different = compare_portals(committed, generated)
        if different:
            for path in sorted(different):
                print("Stale portal output: {}".format(path.as_posix()), file=sys.stderr)
            return 1
    print("Generated portal is current (excluding build timestamps).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
