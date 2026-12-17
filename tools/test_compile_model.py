import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools import compile_model


class CompileModelTests(unittest.TestCase):
    def test_generated_outputs_are_current(self):
        for path, expected in compile_model.build_outputs().items():
            with self.subTest(path=path.name):
                self.assertEqual(path.read_text(encoding="utf-8"), expected)

    def test_rejects_relationships_with_unknown_entities(self):
        model = {
            "entities": [{"id": "CE-001"}],
            "relationships": [
                {"id": "CR-001", "from": "CE-001", "to": "CE-999"}
            ],
            "generalisations": [],
        }
        with self.assertRaisesRegex(ValueError, "CR-001 references unknown entity CE-999"):
            compile_model.validate_references(model)

    def test_check_rejects_missing_or_stale_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "model.json"
            with mock.patch.object(compile_model, "ROOT", root), \
                    mock.patch.object(compile_model, "build_outputs", return_value={output: "new"}), \
                    mock.patch("sys.argv", ["compile_model.py", "--check"]), \
                    contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(compile_model.main(), 1)
                output.write_text("old", encoding="utf-8")
                self.assertEqual(compile_model.main(), 1)

    def test_rejects_concepts_in_sections_missing_from_template(self):
        with self.assertRaisesRegex(ValueError, "Glossary section 6"):
            compile_model.render_glossary("{CONCEPTS_1}", [{"section": 6}])


if __name__ == "__main__":
    unittest.main()
