#!/usr/bin/env python3
"""Build the logbook dashboard as one self-contained HTML page.

  dashboard.py LOGBOOK [--graddage CSV] [--today YYYY-MM-DD] [--out FILE] [--json]

Every number on the page comes from logbog.py (forbrug, silo, status, prognose,
fejl), copied field by field. This script computes nothing itself. Only figures
go into the page: no Note column, no installation record, no address, no
grid-square id, no file paths. The page loads nothing from the network.

With --json it prints the rows the page is built from instead of writing HTML.
Exit code 1 when the logbook has errors (as logbog.py validate).
"""

import argparse
import contextlib
import csv
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import logbog  # noqa: E402

TEMPLATE = os.path.join(HERE, "..", "templates", "dashboard.html")
NAMES = ["kpis", "silo_forecast", "silo_levels", "kg_steps", "burner_steps", "fits",
         "service_status", "fault_frequency", "fault_timeline", "degree_days",
         "degree_days_forecast", "silo_weather", "silo_weather_series"]


class LogbookError(Exception):
    pass


def _run(cmd, logbook, *extra, today=None):
    argv = [cmd, logbook, *extra, "--json"] + (["--today", today] if today else [])
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = logbog.main(argv)
    if code:
        raise LogbookError(out.getvalue())
    return json.loads(out.getvalue())


def pick(d, keys):
    return {k: d.get(k) for k in keys}


def collect(logbook, graddage=None, today=None, forecast_csv=None):
    """Return (rows per section, source lines). Fields are copied, never computed."""
    gd = ["--graddage", graddage] if graddage and os.path.exists(graddage) else []
    forbrug = _run("forbrug", logbook, "--per", "interval", *gd, today=today)
    fc = ["--graddage-prognose", forecast_csv] if gd and forecast_csv and os.path.exists(forecast_csv) else []
    silo = _run("silo", logbook, *gd, *fc, today=today)
    status = _run("status", logbook, today=today)
    prognose = _run("prognose", logbook, today=today)
    fejl = _run("fejl", logbook, today=today)

    rate = silo.get("rate") or {}
    last = silo.get("last_level") or {}
    ash = prognose.get("ash_counter") or {}
    mtbf = fejl.get("mtbf") or {}
    d = {
        "kg_steps": [pick(s, ("from", "to", "days", "kg", "kg_per_day", "burner_hours",
                              "kg_per_burner_hour", "degree_days", "kg_per_degree_day"))
                     for s in forbrug.get("steps") or []],
        "burner_steps": [pick(s, ("from", "to", "days", "burner_hours", "burner_hours_per_day",
                                  "degree_days", "burner_hours_per_degree_day", "preliminary_weather"))
                         for s in forbrug.get("burner_steps") or []],
        "fits": [{"metric": k, "slope": v.get("slope"), "n_points": v.get("n_points")}
                 for k, v in (forbrug.get("fit") or {}).items() if isinstance(v, dict)],
        "silo_levels": [pick(l, ("t", "sacks", "fill")) for l in silo.get("levels") or []],
        "silo_forecast": [{
            "last_level_t": last.get("t"), "last_level_sacks": last.get("sacks"),
            "kg_per_day": rate.get("kg_per_day"), "sacks_per_day": rate.get("sacks_per_day"),
            "window_from": rate.get("from"), "window_to": rate.get("to"), "window_days": rate.get("days"),
            "threshold_sacks": silo.get("threshold_sacks"),
            "below_threshold_at": silo.get("below_threshold_at"),
            "empty_at": silo.get("empty_at"), "days_left": silo.get("days_left")}],
        "service_status": [pick(t, ("id", "task", "state", "interval", "last_done", "due_date", "days_left",
                                    "counter_value_h", "hours_to_message", "hours_to_F20", "counter_read_on"))
                           for t in status.get("tasks") or []],
        "kpis": [{
            "kg_per_day": rate.get("kg_per_day"), "window_days": rate.get("days"),
            "mtbf_days": mtbf.get("mtbf_days"), "mtbf_intervals": mtbf.get("n_intervals"),
            "faults_12m": mtbf.get("faults"), "days_since_last_fault": mtbf.get("days_since_last"),
            "days_to_refill": silo.get("days_to_threshold_from_today"),
            "threshold_sacks": silo.get("threshold_sacks"),
            "days_to_ash": ash.get("days_to_message_from_today"),
            "ash_message_date": ash.get("estimated_message_date"),
            "ash_rate_h_per_day": ash.get("counter_h_per_day_median"),
            "as_of": fejl.get("today")}],
        "fault_timeline": [pick(f, ("date", "fcode", "name")) for f in fejl.get("timeline") or []],
        "fault_frequency": [pick(f, ("fcode", "name", "count", "last")) for f in fejl.get("frequency") or []],
        "degree_days": [],
        "degree_days_forecast": [],
        "silo_weather": [],
        "silo_weather_series": [],
    }
    w = silo.get("weather")
    if w:
        d["silo_weather"] = [pick(w, ("kg_per_degree_day", "n_points", "below_threshold_at", "empty_at",
                                      "horizon_end", "forecast_source", "forecast_fetched", "forecast_stale",
                                      "forecast_first_day", "forecast_last_day", "verdict"))]
        d["silo_weather_series"] = [pick(p, ("t", "sacks", "basis")) for p in w.get("series") or []]
    src = ["logbog.py forbrug, silo, status, prognose, fejl (pellet-expert)"]
    if gd:
        with open(graddage, encoding="utf-8") as fh:
            for row in csv.DictReader(l for l in fh if not l.startswith("#")):
                d["degree_days"].append({"date": row["date"], "degree_days": float(row["degree_days"]),
                                         "preliminary": row.get("qc_status") == "none"})
        src.append("DMI Climate Data API, acc_heating_degree_days_17 (graddage.py)")
    if fc:
        with open(forecast_csv, encoding="utf-8") as fh:
            for row in csv.DictReader(l for l in fh if not l.startswith("#")):
                d["degree_days_forecast"].append({"date": row["date"], "degree_days": float(row["degree_days"])})
        src.append("graddageprognose: Open-Meteo dmi_seamless (graddage.py prognose)")
    return d, src


def render(data, src):
    with open(TEMPLATE, encoding="utf-8") as fh:
        html = fh.read()
    # "</" inside a JSON string would close the <script> element.
    enc = lambda o: json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
    return html.replace("__DATA__", enc(data)).replace("__SRC__", enc(src))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="dashboard.py", description=__doc__.split("\n\n")[0])
    ap.add_argument("logbook")
    ap.add_argument("--graddage", metavar="CSV", help="local degree-day file from graddage.py hent")
    ap.add_argument("--graddage-prognose", dest="prognose", metavar="CSV",
                    help="local forecast CSV from graddage.py prognose; with --graddage adds the weather-based forecast")
    ap.add_argument("--today", help="YYYY-MM-DD; default is the system date")
    ap.add_argument("--out", metavar="FILE", help="HTML file to write (default dashboard.html)")
    ap.add_argument("--json", action="store_true", help="print the rows instead of writing HTML")
    a = ap.parse_args(argv)
    try:
        data, src = collect(a.logbook, a.graddage, a.today, a.prognose)
    except LogbookError as e:
        sys.stdout.write(str(e))
        return 1
    if a.json:
        print(json.dumps({"rows": data, "sources": src}, ensure_ascii=False, indent=1))
        return 0
    out = a.out or "dashboard.html"
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(render(data, src))
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
