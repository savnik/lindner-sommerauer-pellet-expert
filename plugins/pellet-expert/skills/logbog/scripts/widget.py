#!/usr/bin/env python3
"""Write the phone widget's data file from the logbook.

  widget.py LOGBOOK --out DIR [--graddage CSV] [--graddage-prognose CSV]
            [--dashboard-url URL] [--today YYYY-MM-DD]

Writes DIR/data.json, and copies widget.js and widget.json from the templates
into DIR. The figures come from dashboard.collect(), which copies them from
logbog.py. This script only selects among them; it computes no figure. No Note
column, no installation record, no address, no grid-square id, no file paths.

Exit code 1 when the logbook has errors (as logbog.py validate).
"""

import argparse
import datetime
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dashboard  # noqa: E402

TEMPLATES = os.path.join(HERE, "..", "templates", "widget")

# Short Danish names that fit one line of the widget. An unknown id keeps the
# logbook's own task text.
TASK_DA = {
    "SICHT": "Ugentlig kontrol",
    "ASCHE": "Askeskuffe",
    "BRENNRAUM": "Rens brændkammer",
    "PUTZMECH": "Rensemekanisme",
    "SAUGZUG": "Rens røgsuger",
    "WT": "Varmeveksler",
    "ZAHNRAD": "Tandhjul",
    "RAUCHROHR": "Røgrør",
    "TRVB-MON": "Månedlig kontrol",
    "WARTUNG": "Service",
    "LAMBDA": "Lambdasonde",
}


def day(t):
    return t[:10] if t else ""


def pick_date(weather, flat, horizon, last_sacks, threshold):
    """(date, earliest). The weather-based date when there is one, else the flat
    average's. When the weather forecast ends with the event still ahead, and
    the flat date lies inside the forecast or the store is already below the
    refill level there, only "not before the forecast's end" is known."""
    if weather:
        return day(weather), False
    if horizon and (last_sacks is not None and last_sacks < threshold or flat and flat < horizon):
        return day(horizon), True
    return day(flat), False


def build(rows, at, dashboard_url=""):
    f = rows["silo_forecast"][0]
    k = rows["kpis"][0]
    w = (rows["silo_weather"] or [{}])[0]
    threshold = f["threshold_sacks"] or 0
    series = [[p["t"], p["sacks"]] for p in rows["silo_weather_series"]]
    if not series and f["last_level_t"]:
        # The flat forecast as logbog.py gives it: last level, refill level, empty.
        series = [[f["last_level_t"], f["last_level_sacks"]]]
        if f["below_threshold_at"] and f["below_threshold_at"] > f["last_level_t"]:
            series.append([f["below_threshold_at"], threshold])
        if f["empty_at"] and f["empty_at"] > series[-1][0]:
            series.append([f["empty_at"], 0])
    end = series[-1][1] if w and series else None
    refill, refill_min = pick_date(w.get("below_threshold_at"), f["below_threshold_at"],
                                   w.get("horizon_end"), None, threshold)
    empty, empty_min = pick_date(w.get("empty_at"), f["empty_at"], w.get("horizon_end"), end, threshold)

    tasks = []
    ash = {"hours": None, "left": None, "on": ""}
    for t in rows["service_status"]:
        if t["id"] == "ASCHE" and t["hours_to_message"] is not None:
            ash = {"hours": t["counter_value_h"], "left": t["hours_to_message"],
                   "on": day(k["ash_message_date"])}
        elif t["due_date"]:
            tasks.append({"name": TASK_DA.get(t["id"], t["task"])[:40], "due": day(t["due_date"])})
    tasks.sort(key=lambda t: t["due"])
    faults = rows["fault_timeline"]
    last = faults[-1] if faults else {}
    return {
        "at": at,
        "reading": day(f["last_level_t"]),
        "full": max([l["sacks"] for l in rows["silo_levels"]] + [threshold]),
        "refillAt": threshold,
        "refill": refill, "refillEarliest": refill_min,
        "empty": empty, "emptyEarliest": empty_min,
        "kgPerDay": f["kg_per_day"],
        "level": series[:20],
        "ash": ash,
        "tasks": tasks[:12],
        "fault": {"code": last.get("fcode") or "", "on": day(last.get("date"))},
        "dashboard": dashboard_url,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(prog="widget.py", description=__doc__.split("\n\n")[0])
    ap.add_argument("logbook")
    ap.add_argument("--out", required=True, metavar="DIR", help="folder for the widget's files")
    ap.add_argument("--graddage", metavar="CSV", help="local degree-day file from graddage.py hent")
    ap.add_argument("--graddage-prognose", dest="prognose", metavar="CSV",
                    help="local forecast CSV from graddage.py prognose; used only with --graddage")
    ap.add_argument("--dashboard-url", default="", help="the saved dashboard link; a tap on the widget opens it")
    ap.add_argument("--today", help="YYYY-MM-DD; default is the system date")
    a = ap.parse_args(argv)
    if a.dashboard_url and not a.dashboard_url.startswith("https://claude.ai/"):
        ap.error("--dashboard-url must start with https://claude.ai/")
    try:
        rows, _ = dashboard.collect(a.logbook, a.graddage, a.today, a.prognose)
    except dashboard.LogbookError as e:
        sys.stdout.write(str(e))
        return 1
    at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    os.makedirs(a.out, exist_ok=True)
    for name in ("widget.js", "widget.json"):
        shutil.copyfile(os.path.join(TEMPLATES, name), os.path.join(a.out, name))
    out = os.path.join(a.out, "data.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(build(rows, at, a.dashboard_url), fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
