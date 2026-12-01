"""Unit tests for the degree-day forecast: graddage.py prognose (offline parts)
and logbog.py's weather-based store projection. No network.

  python3 -m unittest discover -s evals/unit
"""

import datetime as dt
import io
import contextlib
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "plugins/pellet-expert/skills/logbog/scripts"))
import graddage  # noqa: E402
import logbog  # noqa: E402


class Graddage(unittest.TestCase):
    def test_cell_centre_round_trips(self):
        for lat, lon in [(55.68, 12.57), (56.15, 10.2), (57.05, 9.92), (55.1, 14.7), (54.9, 8.6)]:
            cell = graddage.cell_id(lat, lon)
            self.assertEqual(graddage.cell_id(*graddage.cell_centre(cell)), cell)

    def test_degree_days_like_dmi(self):
        self.assertEqual(graddage.degree_days_of(4.7), 12.3)
        self.assertEqual(graddage.degree_days_of(-1.3), 18.3)
        self.assertEqual(graddage.degree_days_of(18.2), 0.0)

    def test_forecast_csv_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "f.csv"
            graddage.write_forecast_csv(str(p), "10km_617_72", {dt.date(2026, 12, 1): 4.7, dt.date(2026, 12, 2): 18.0},
                                        "2026-12-01T21:30")
            fc, meta = logbog.read_degree_day_forecast(str(p))
            self.assertEqual(fc, {dt.date(2026, 12, 1): 12.3, dt.date(2026, 12, 2): 0.0})
            self.assertEqual(meta["fetched"], "2026-12-01T21:30")

    def test_forecast_refuses_without_yes(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = pathlib.Path(d) / "graddage.json"
            cfg.write_text(json.dumps({"cell": "10km_617_72"}), encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()):
                code = graddage.main(["--config", str(cfg), "prognose", "--ud", str(pathlib.Path(d) / "f.csv")])
            self.assertEqual(code, 4)
            self.assertNotIn("forecast", json.loads(cfg.read_text(encoding="utf-8")))


class WeatherProjection(unittest.TestCase):
    T0 = dt.datetime(2026, 12, 1, 12, 0)

    def pts(self):
        # cumulative kg at 2 kg per degree day, 10 degree days a day
        return [{"t": self.T0 - dt.timedelta(days=i), "kg": 20.0 * (3 - i)} for i in (3, 2, 1, 0)]

    def dd(self):
        return {(self.T0 - dt.timedelta(days=i)).date(): (10.0, "manual") for i in range(1, 5)}

    def test_level_falls_with_forecast_degree_days(self):
        fc = {self.T0.date() + dt.timedelta(days=i): 15.0 for i in range(0, 15)}
        w = logbog.weather_projection(self.pts(), 15.0, self.T0, 10.0, 5.0, self.dd(), fc,
                                      {"fetched": "2026-12-01T08:00"}, self.T0.date())
        self.assertAlmostEqual(w["kg_per_degree_day"], 2.0)
        # 2 kg/degree day x 15 degree days = 30 kg = 2 sacks a day; half a day left on day 0
        self.assertEqual(w["series"][1], {"t": "2026-12-02T00:00", "sacks": 9.0, "basis": "forecast"})
        self.assertEqual(w["below_threshold_at"], "2026-12-04T00:00")
        self.assertEqual(w["empty_at"], "2026-12-06T12:00")
        self.assertFalse(w["forecast_stale"])

    def test_beyond_horizon_has_no_date(self):
        fc = {self.T0.date() + dt.timedelta(days=i): 0.5 for i in range(0, 3)}
        w = logbog.weather_projection(self.pts(), 15.0, self.T0, 10.0, 5.0, self.dd(), fc, {}, self.T0.date())
        self.assertIsNone(w["below_threshold_at"])
        self.assertIsNone(w["empty_at"])
        self.assertIn("verdict", w)

    def test_too_few_points(self):
        w = logbog.weather_projection(self.pts()[:2], 15.0, self.T0, 10.0, 5.0, self.dd(), {}, {}, self.T0.date())
        self.assertIsNone(w["kg_per_degree_day"])
        self.assertIn("verdict", w)


if __name__ == "__main__":
    unittest.main()
