#!/usr/bin/env python3
"""Heating degree days from DMI's open Climate Data API, saved to a local CSV.

The only script in the plugin that reaches the network, and only when the owner
runs it. It sends one 10 km grid cell id and a date range, nothing else: no
logbook content, no coordinates. Coordinates given with --lat/--lon are turned
into a cell id here, offline. logbog.py never reaches the network; it reads the
CSV this script writes (logbog.py forbrug --graddage FILE).

  graddage.py opsæt --adresse "Vejnavn 1, 2800 By"   # once: save the 10 km cell
  graddage.py opsæt --lat 55.68 --lon 12.57           # or from coordinates, offline
  graddage.py hent [--fra YYYY-MM-DD] [--til YYYY-MM-DD]
  graddage.py prognose [--ja]                         # 15-day forecast, see below
  graddage.py historik [--fra-aar 2011] [--til-aar Y]  # past years, for a normal year

First run: with no config, "hent" asks for the address when run in a terminal,
or tells you to run "opsæt". From an address only the four-digit postal code
is used: it is looked up in OpenStreetMap's Nominatim (the postal code and the
country, nothing else) to get the centre of the postal area, which is turned
into the 10 km cell id. The street, the house number and the town are not sent
and not stored. Only the cell id is saved (pellet-installations/graddage.json),
and only the cell id is sent to DMI. A large rural postal area may land in a
neighbouring 10 km cell; use --lat/--lon for an exact cell. "hent" continues from the first day
DMI had not yet quality controlled, or else the day after the last one in the CSV (default pellet-installations/logbog/graddage.csv) up to yesterday.

Data: parameter acc_heating_degree_days_17 (17 °C minus the daily mean
temperature, days below 17 °C only), daily, collection 10kmGridValue, DMI Climate
Data API v2 [opendataapi.dmi.dk]. DMI's terms of use apply; cite DMI as the source.
Values with qcStatus "none" are not yet quality controlled and may change; a
later run replaces them.

Forecast ("prognose"): DMI's open data has no forecast that long, so the daily
mean temperature for today and the next 14 days comes from Open-Meteo
(api.open-meteo.com, model dmi_seamless: DMI HARMONIE for about 2.5 days, then
ECMWF IFS). It sends the centre of the saved 10 km cell, rounded to two
decimals, nothing else. Degree days are 17 minus the daily mean, on days below
17 °C, as DMI defines acc_heating_degree_days_17. The forecast goes in its own
CSV (default pellet-installations/logbog/graddage-prognose.csv), never into the
observed one. The owner says yes once (--ja), which is saved in the config as
"forecast": true; without it the command refuses.
"""

import argparse
import csv
import datetime as dt
import json
import math
import os
import re
import sys
import urllib.parse
import urllib.request

API = "https://opendataapi.dmi.dk/v2/climateData/collections/10kmGridValue/items"
PARAM = "acc_heating_degree_days_17"
CELL_RE = re.compile(r"10km_\d{3}_\d{2,3}")
CONFIG = os.path.join("pellet-installations", "graddage.json")
CSV_DEFAULT = os.path.join("pellet-installations", "logbog", "graddage.csv")
DK = (54.4, 57.9, 7.9, 15.3)   # rough bounding box of Denmark incl. Bornholm
HISTORY_CSV = os.path.join("pellet-installations", "logbog", "graddage-historik.csv")
FIRST_GRID_YEAR = 2011       # DMI's 10 km grid values start in 2011
FORECAST_API = "https://api.open-meteo.com/v1/forecast"
FORECAST_MODEL = "dmi_seamless"
FORECAST_CSV = os.path.join("pellet-installations", "logbog", "graddage-prognose.csv")
BASE_C = 17.0


def utm32(lat, lon):
    """WGS84/ETRS89 latitude, longitude -> UTM zone 32N easting, northing (m)."""
    a, f, k0 = 6378137.0, 1 / 298.257223563, 0.9996
    e2 = f * (2 - f)
    ep2 = e2 / (1 - e2)
    phi, lam, lam0 = math.radians(lat), math.radians(lon), math.radians(9.0)
    n = a / math.sqrt(1 - e2 * math.sin(phi) ** 2)
    t, c = math.tan(phi) ** 2, ep2 * math.cos(phi) ** 2
    A = math.cos(phi) * (lam - lam0)
    m = a * ((1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * phi
             - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * math.sin(2 * phi)
             + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * math.sin(4 * phi)
             - (35 * e2 ** 3 / 3072) * math.sin(6 * phi))
    east = k0 * n * (A + (1 - t + c) * A ** 3 / 6 + (5 - 18 * t + t * t + 72 * c - 58 * ep2) * A ** 5 / 120) + 500000
    north = k0 * (m + n * math.tan(phi) * (A * A / 2 + (5 - t + 9 * c + 4 * c * c) * A ** 4 / 24
                                           + (61 - 58 * t + t * t + 600 * c - 330 * ep2) * A ** 6 / 720))
    return east, north


def utm32_inverse(east, north):
    """UTM zone 32N easting, northing (m) -> WGS84/ETRS89 latitude, longitude."""
    a, f, k0 = 6378137.0, 1 / 298.257223563, 0.9996
    e2 = f * (2 - f)
    ep2 = e2 / (1 - e2)
    e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))
    m = north / k0
    mu = m / (a * (1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256))
    phi1 = (mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * math.sin(2 * mu)
            + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * math.sin(4 * mu)
            + (151 * e1 ** 3 / 96) * math.sin(6 * mu) + (1097 * e1 ** 4 / 512) * math.sin(8 * mu))
    n1 = a / math.sqrt(1 - e2 * math.sin(phi1) ** 2)
    t1, c1 = math.tan(phi1) ** 2, ep2 * math.cos(phi1) ** 2
    r1 = a * (1 - e2) / (1 - e2 * math.sin(phi1) ** 2) ** 1.5
    d = (east - 500000) / (n1 * k0)
    lat = phi1 - (n1 * math.tan(phi1) / r1) * (d * d / 2 - (5 + 3 * t1 + 10 * c1 - 4 * c1 * c1 - 9 * ep2) * d ** 4 / 24
                                              + (61 + 90 * t1 + 298 * c1 + 45 * t1 * t1 - 252 * ep2 - 3 * c1 * c1) * d ** 6 / 720)
    lon = (d - (1 + 2 * t1 + c1) * d ** 3 / 6
           + (5 - 2 * c1 + 28 * t1 - 3 * c1 * c1 + 8 * ep2 + 24 * t1 * t1) * d ** 5 / 120) / math.cos(phi1)
    return math.degrees(lat), 9.0 + math.degrees(lon)


def cell_centre(cell):
    """Centre of a 10 km cell id, rounded to two decimals (about 1 km)."""
    _, n, e = cell.split("_")
    lat, lon = utm32_inverse((int(e) + 0.5) * 10000, (int(n) + 0.5) * 10000)
    return round(lat, 2), round(lon, 2)


def degree_days_of(t_mean):
    """DMI's acc_heating_degree_days_17 for one day: 17 minus the daily mean, days below 17 only."""
    return round(max(0.0, BASE_C - t_mean), 1)


def fetch_forecast(lat, lon):
    """Daily mean temperature, today and the next 14 days, from Open-Meteo. Sends lat, lon only."""
    q = {"latitude": f"{lat:.2f}", "longitude": f"{lon:.2f}", "daily": "temperature_2m_mean",
         "timezone": "Europe/Copenhagen", "forecast_days": "16", "models": FORECAST_MODEL}
    req = urllib.request.Request(FORECAST_API + "?" + urllib.parse.urlencode(q),
                                 headers={"User-Agent": "pellet-expert-graddage"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    days = data.get("daily", {})
    return {dt.date.fromisoformat(d): t for d, t in zip(days.get("time", []), days.get("temperature_2m_mean", []))
            if t is not None}


def write_forecast_csv(path, cell, temps, fetched):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(f"# source: Open-Meteo {FORECAST_MODEL} forecast (DMI HARMONIE, then ECMWF IFS); "
                 f"degree days = {BASE_C:g} minus the daily mean, days below {BASE_C:g} only\n")
        fh.write(f"# cell: {cell} (centre sent, rounded to two decimals)\n")
        fh.write(f"# fetched: {fetched}\n")
        w = csv.writer(fh)
        w.writerow(["date", "degree_days", "temperature_mean"])
        for d in sorted(temps):
            w.writerow([d.isoformat(), f"{degree_days_of(temps[d]):g}", f"{temps[d]:g}"])


def cell_id(lat, lon):
    e, n = utm32(lat, lon)
    return f"10km_{int(n // 10000)}_{int(e // 10000)}"


def parse_position(text):
    m = re.fullmatch(r"\s*(-?\d+(?:[.,]\d+)?)\s*[,; ]\s*(-?\d+(?:[.,]\d+)?)\s*", text)
    if not m:
        raise ValueError("write the position as latitude, longitude, e.g. 55.68, 12.57")
    lat, lon = (float(x.replace(",", ".")) for x in m.groups())
    if not (DK[0] <= lat <= DK[1] and DK[2] <= lon <= DK[3]):
        raise ValueError("the position is not in Denmark; DMI's grid covers Denmark only")
    return lat, lon


POSTCODE_RE = re.compile(r"(?<!\d)([1-9]\d{3})(?!\d)")
NOMINATIM = "https://nominatim.openstreetmap.org/search"


def postcode_of(address):
    """The Danish postal code in an address, found locally; None if absent."""
    codes = POSTCODE_RE.findall(address)
    return codes[-1] if codes else None


def postcode_centre(code):
    """Centre of a Danish postal area from OpenStreetMap. Sends the code only."""
    q = urllib.parse.urlencode({"postalcode": code, "countrycodes": "dk", "format": "jsonv2", "limit": "1"})
    req = urllib.request.Request(NOMINATIM + "?" + q, headers={"User-Agent": "pellet-expert-graddage"})
    with urllib.request.urlopen(req, timeout=30) as r:
        hits = json.load(r)
    if not hits:
        raise ValueError(f"postal code {code} not found")
    return float(hits[0]["lat"]), float(hits[0]["lon"])


def cell_from_address(address):
    code = postcode_of(address)
    if code is None:
        raise ValueError("no four-digit postal code found in the address")
    lat, lon = postcode_centre(code)
    parse_position(f"{lat},{lon}")   # inside Denmark
    return cell_id(lat, lon), code


def save_config(path, cell):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"cell": cell, "csv": CSV_DEFAULT,
                   "note": "10 km DMI grid cell for degree days. The address or position it was made "
                           "from is not stored."},
                  fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def load_config(path):
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        cfg = json.load(fh)
    if not CELL_RE.fullmatch(cfg.get("cell", "")):
        raise SystemExit(f"{path}: 'cell' is not a 10 km cell id")
    return cfg


def fetch(cell, d0, d1):
    q = {"parameterId": PARAM, "timeResolution": "day", "cellId": cell,
         "datetime": f"{d0 - dt.timedelta(days=1)}T00:00:00Z/{d1 + dt.timedelta(days=1)}T00:00:00Z",
         "limit": "1000"}
    url = API + "?" + urllib.parse.urlencode(q)
    req = urllib.request.Request(url, headers={"User-Agent": "pellet-expert-graddage"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    out = {}
    for f in data.get("features", []):
        p = f["properties"]
        day = dt.date.fromisoformat(p["from"][:10])   # DMI's local day
        if d0 <= day <= d1 and day < dt.date.today():  # today is not complete yet
            out[day] = (p["value"], p.get("qcStatus") or "")
    return out


def read_csv(path):
    rows, meta = {}, {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("#"):
                    k, _, v = line[1:].strip().partition(":")
                    meta[k.strip()] = v.strip()
                    continue
                break
        with open(path, encoding="utf-8") as fh:
            for r in csv.DictReader(l for l in fh if not l.startswith("#")):
                rows[dt.date.fromisoformat(r["date"])] = (float(r["degree_days"]), r.get("qc_status", ""))
    return rows, meta


def write_csv(path, cell, rows):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(f"# source: DMI Climate Data API, {PARAM}, 10kmGridValue, daily\n")
        fh.write(f"# cell: {cell}\n")
        w = csv.writer(fh)
        w.writerow(["date", "degree_days", "qc_status"])
        for d in sorted(rows):
            w.writerow([d.isoformat(), f"{rows[d][0]:g}", rows[d][1]])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=CONFIG)
    sub = ap.add_subparsers(dest="cmd", required=True)
    o = sub.add_parser("opsæt", aliases=["setup"], help="save the 10 km cell for an address or position")
    o.add_argument("--adresse", "--address", help="address; only its postal code is used and sent")
    o.add_argument("--lat", type=float)
    o.add_argument("--lon", type=float)
    h = sub.add_parser("hent", aliases=["fetch"], help="fetch daily degree days into the local CSV")
    h.add_argument("--fra", type=dt.date.fromisoformat, help="first day; default: day after the CSV's last")
    h.add_argument("--til", type=dt.date.fromisoformat, default=dt.date.today() - dt.timedelta(days=1))
    h.add_argument("--ud", help="CSV file (default from the config)")
    pr = sub.add_parser("prognose", aliases=["forecast"],
                        help="15-day degree-day forecast from Open-Meteo into its own CSV")
    pr.add_argument("--ud", default=FORECAST_CSV, help=f"forecast CSV (default {FORECAST_CSV})")
    pr.add_argument("--ja", "--yes", action="store_true",
                    help="the owner has said yes to sending the cell centre to Open-Meteo; saved in the config")
    hi = sub.add_parser("historik", aliases=["history"],
                        help="whole past years of daily degree days into their own CSV, for a normal year")
    hi.add_argument("--fra-aar", "--from-year", dest="fra_aar", type=int, default=FIRST_GRID_YEAR)
    hi.add_argument("--til-aar", "--to-year", dest="til_aar", type=int, default=dt.date.today().year - 1)
    hi.add_argument("--ud", default=HISTORY_CSV, help=f"CSV file (default {HISTORY_CSV})")
    a = ap.parse_args(argv)

    if a.cmd in ("historik", "history"):
        cfg = load_config(a.config)
        if cfg is None:
            print(f"No location configured ({a.config}). Run once: graddage.py opsæt", file=sys.stderr)
            return 3
        rows, meta = read_csv(a.ud)
        if meta.get("cell") and meta["cell"] != cfg["cell"]:
            print(f"{a.ud} holds cell {meta['cell']}, not {cfg['cell']}; use another file", file=sys.stderr)
            return 2
        fetched = 0
        for y in range(max(a.fra_aar, FIRST_GRID_YEAR), a.til_aar + 1):
            days = [dt.date(y, 1, 1) + dt.timedelta(days=i) for i in range((dt.date(y + 1, 1, 1) - dt.date(y, 1, 1)).days)]
            if all(d in rows and rows[d][1] != "none" for d in days):
                continue
            try:
                new = fetch(cfg["cell"], days[0], days[-1])
            except OSError as e:
                print(f"{y}: not fetched: {e}", file=sys.stderr)
                continue
            rows.update(new)
            fetched += len(new)
        write_csv(a.ud, cfg["cell"], rows)
        years = sorted({d.year for d in rows})
        print(f"{fetched} days fetched for {cfg['cell']} into {a.ud}; years {years[0]}-{years[-1]}" if years
              else f"nothing in {a.ud}")
        return 0

    if a.cmd in ("prognose", "forecast"):
        cfg = load_config(a.config)
        if cfg is None:
            print(f"No location configured ({a.config}). Run once: graddage.py opsæt", file=sys.stderr)
            return 3
        if not cfg.get("forecast"):
            if not a.ja:
                print("The forecast sends the centre of the 10 km cell to Open-Meteo. "
                      "Run with --ja once the owner has said yes.", file=sys.stderr)
                return 4
            cfg["forecast"] = True
            with open(a.config, "w", encoding="utf-8") as fh:
                json.dump(cfg, fh, indent=2, ensure_ascii=False)
                fh.write("\n")
        lat, lon = cell_centre(cfg["cell"])
        try:
            temps = fetch_forecast(lat, lon)
        except OSError as e:
            print(f"forecast not fetched: {e}", file=sys.stderr)
            return 5
        temps = {d: t for d, t in temps.items() if d >= dt.date.today()}
        if not temps:
            print("Open-Meteo returned no days", file=sys.stderr)
            return 5
        fetched = dt.datetime.now().isoformat(timespec="minutes")
        write_forecast_csv(a.ud, cfg["cell"], temps, fetched)
        print(f"{len(temps)} forecast days ({min(temps)} to {max(temps)}) for {cfg['cell']} into {a.ud}")
        return 0

    if a.cmd in ("opsæt", "setup"):
        try:
            if a.adresse:
                cell, code = cell_from_address(a.adresse)
                how = f"from postal code {code} (only the postal code was sent, to OpenStreetMap)"
            elif a.lat is not None and a.lon is not None:
                cell = cell_id(*parse_position(f"{a.lat},{a.lon}"))
                how = "from the position, offline"
            else:
                print("give --adresse, or --lat and --lon", file=sys.stderr)
                return 2
        except (ValueError, OSError) as e:
            print(e, file=sys.stderr)
            return 2
        save_config(a.config, cell)
        print(f"Saved cell {cell} in {a.config}, {how}. The address or position was not stored.")
        return 0

    cfg = load_config(a.config)
    if cfg is None:
        if not sys.stdin.isatty():
            print(f"No location configured ({a.config}). Run once: graddage.py opsæt --adresse \"<address>\"",
                  file=sys.stderr)
            return 3
        print("Degree days come from DMI for the 10 km square your home is in.\n"
              "Type your address once. Only its postal code is used: it is sent to OpenStreetMap\n"
              "to find the area's centre. Only the 10 km cell id is saved, and sent to DMI.")
        while True:
            try:
                cell, _ = cell_from_address(input("Address: "))
                break
            except (ValueError, OSError) as e:
                print(e)
            except EOFError:
                return 3
        save_config(a.config, cell)
        cfg = load_config(a.config)
        print(f"Saved cell {cfg['cell']} in {a.config}.")
    cell, out = cfg["cell"], a.ud or cfg.get("csv", CSV_DEFAULT)
    rows, meta = read_csv(out)
    if meta.get("cell") and meta["cell"] != cell:
        print(f"{out} holds cell {meta['cell']}, not {cell}; use another file", file=sys.stderr)
        return 2
    prelim_days = [d for d in rows if rows[d][1] == "none"]
    d0 = a.fra or (min(prelim_days) if prelim_days else max(rows) + dt.timedelta(days=1) if rows else None)
    if d0 is None:
        print("The CSV is empty: give --fra YYYY-MM-DD for the first day", file=sys.stderr)
        return 2
    if d0 > a.til:
        print(f"{out} is up to date (last day {max(rows)})")
        return 0
    new = fetch(cell, d0, a.til)
    rows.update(new)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    write_csv(out, cell, rows)
    prelim = sum(1 for d in new if new[d][1] == "none")
    last = min(a.til, dt.date.today() - dt.timedelta(days=1))
    missing = [d for d in (d0 + dt.timedelta(days=i) for i in range((last - d0).days + 1)) if d not in rows]
    print(f"{len(new)} days fetched for {cell} into {out}; {prelim} not yet quality controlled"
          + (f"; missing: {', '.join(map(str, missing))}" if missing else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
