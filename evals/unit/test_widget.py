"""Unit tests for skills/logbog/scripts/widget.py, on the fictional fixture.

  python3 -m unittest discover -s evals/unit
"""

import contextlib
import io
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "plugins/pellet-expert/skills/logbog/scripts"))
import dashboard  # noqa: E402
import widget  # noqa: E402

FIXTURE = ROOT / "evals/fixtures/logbog-example.md"
TODAY = "2025-11-15"
AT = "2025-11-15T12:00:00Z"


class Widget(unittest.TestCase):
    def setUp(self):
        self.rows, _ = dashboard.collect(str(FIXTURE), today=TODAY)

    def test_figures_are_copied(self):
        d = widget.build(self.rows, AT)
        f = self.rows["silo_forecast"][0]
        self.assertEqual(d["kgPerDay"], f["kg_per_day"])
        self.assertEqual(d["refill"], widget.day(f["below_threshold_at"]))
        self.assertEqual(d["empty"], widget.day(f["empty_at"]))
        self.assertEqual([t["due"] for t in d["tasks"]], sorted(t["due"] for t in d["tasks"]))

    def test_pick_date(self):
        self.assertEqual(widget.pick_date("2027-01-09T01:13", "2027-01-12T07:46", "2027-01-12T00:00", None, 5),
                         ("2027-01-09", False))
        # Nearly out where the forecast ends: only "not before" is known.
        self.assertEqual(widget.pick_date(None, "2027-01-16T09:20", "2027-01-12T00:00", 0.1, 5),
                         ("2027-01-12", True))
        # The flat date lies inside a forecast that says otherwise.
        self.assertEqual(widget.pick_date(None, "2027-01-10T00:00", "2027-01-12T00:00", 9.0, 5),
                         ("2027-01-12", True))
        self.assertEqual(widget.pick_date(None, "2027-02-10T00:00", "2027-01-12T00:00", 18.0, 5),
                         ("2027-02-10", False))
        self.assertEqual(widget.pick_date(None, None, None, None, 5), ("", False))

    def test_files_hold_no_notes_or_paths(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(widget.main([str(FIXTURE), "--out", tmp, "--today", TODAY]), 0)
            files = {p.name for p in pathlib.Path(tmp).iterdir()}
            text = (pathlib.Path(tmp) / "data.json").read_text(encoding="utf-8")
        self.assertEqual(files, {"data.json", "widget.js", "widget.json"})
        self.assertLess(len(text.encode()), 16 * 1024)
        self.assertNotIn(str(ROOT), text)
        self.assertEqual(set(json.loads(text)), {
            "at", "reading", "full", "refillAt", "refill", "refillEarliest", "empty", "emptyEarliest",
            "kgPerDay", "level", "ash", "tasks", "fault", "dashboard"})

    def test_other_links_are_refused(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            widget.main([str(FIXTURE), "--out", "x", "--dashboard-url", "https://example.com/"])


if __name__ == "__main__":
    unittest.main()
