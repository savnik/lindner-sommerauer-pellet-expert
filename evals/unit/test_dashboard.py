"""Unit tests for skills/logbog/scripts/dashboard.py, on the fictional fixture.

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
import logbog  # noqa: E402

FIXTURE = ROOT / "evals/fixtures/logbog-example.md"
TODAY = "2025-11-15"


def logbog_json(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        logbog.main([argv[0], str(FIXTURE), *argv[1:], "--today", TODAY, "--json"])
    return json.loads(out.getvalue())


class Dashboard(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = pathlib.Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_rows_are_copied_not_computed(self):
        rows, _ = dashboard.collect(str(FIXTURE), today=TODAY)
        silo = logbog_json("silo")
        fejl = logbog_json("fejl")
        forbrug = logbog_json("forbrug", "--per", "interval")
        self.assertEqual(set(rows), set(dashboard.NAMES))
        self.assertEqual(rows["silo_forecast"][0]["below_threshold_at"], silo.get("below_threshold_at"))
        self.assertEqual(rows["kpis"][0]["mtbf_intervals"], fejl["mtbf"].get("n_intervals"))
        self.assertEqual([s["burner_hours_per_day"] for s in rows["burner_steps"]],
                         [s.get("burner_hours_per_day") for s in forbrug.get("burner_steps") or []])

    def test_html_has_no_notes_or_paths(self):
        out = self.tmp / "d.html"
        with contextlib.redirect_stdout(io.StringIO()):
            code = dashboard.main([str(FIXTURE), "--today", TODAY, "--out", str(out)])
        self.assertEqual(code, 0)
        html = out.read_text(encoding="utf-8")
        self.assertNotIn("__DATA__", html)
        self.assertNotIn("__SRC__", html)
        for note in ("ash emptied", "counter not read before the reset", str(FIXTURE.parent)):
            self.assertNotIn(note, html)
        self.assertIn("Den officielle manual og en autoriseret tekniker går forud.", html)
        self.assertIn('RAUCHROHR: "Kontrollér røgrøret"', html)
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)

    def test_logbook_errors_refuse(self):
        bad = self.tmp / "bad.md"
        bad.write_text(FIXTURE.read_text(encoding="utf-8").replace("| 2025-01-19 | 10100h00", "| 2025-13-45 | 10100h00"),
                       encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            code = dashboard.main([str(bad), "--today", TODAY, "--out", str(self.tmp / "x.html")])
        self.assertEqual(code, 1)
        self.assertFalse((self.tmp / "x.html").exists())


if __name__ == "__main__":
    unittest.main()
