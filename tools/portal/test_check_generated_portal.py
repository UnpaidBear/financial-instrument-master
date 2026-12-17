import tempfile
import unittest
from pathlib import Path

import check_generated_portal


class PortalFreshnessTests(unittest.TestCase):
    def test_detects_stale_and_missing_outputs_but_ignores_build_timestamps(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            committed = root / "committed"
            generated = root / "generated"
            committed.mkdir()
            generated.mkdir()
            (committed / "dashboard.html").write_text(
                "Validation timestamp:</strong> 2026-01-01T00:00:00Z UTC", encoding="utf-8"
            )
            (generated / "dashboard.html").write_text(
                "Validation timestamp:</strong> 2026-02-01T00:00:00Z UTC", encoding="utf-8"
            )
            self.assertEqual(check_generated_portal.compare_portals(committed, generated), set())
            (committed / "model.html").write_text("old", encoding="utf-8")
            (generated / "model.html").write_text("new", encoding="utf-8")
            (committed / "missing.json").write_text("{}", encoding="utf-8")
            self.assertEqual(
                check_generated_portal.compare_portals(committed, generated),
                {Path("model.html"), Path("missing.json")},
            )


if __name__ == "__main__":
    unittest.main()
