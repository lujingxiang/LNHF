"""Download DKASC PV generation + on-site weather data.

The Desert Knowledge Australia Solar Centre (https://dkasolarcentre.com.au)
serves historical data through its "Download Data" page. The real CSV export
endpoint discovered from the page JS is:

    https://solarcentre.spinifexvalley.com.au/weather/export-data-query
        ?start=<YYYY-MM-DD>&finish=<YYYY-MM-DD>
        &source=<system_id>&interval=<Measurement|Measurement_Hourly|Measurement_Daily>

IMPORTANT — two practical blockers for fully-automated download:
  1. The website wraps this endpoint in a **reCAPTCHA** "before download" modal
     (collecting name/email/role before revealing the export URL). We do NOT
     bypass that access control.
  2. The export endpoint currently returns HTTP 500 for direct programmatic
     requests (works from the browser flow). It may be a server-side issue or
     require a session established by the captcha step.

RECOMMENDED: download manually from the browser (one CSV per site), then place
the files at code/data_raw/dkasc_<site>.csv. preprocess.py fuzzy-matches the
timestamp/power/weather column headers, so the portal's default CSV works.

The function below implements the discovered endpoint for the case where it
becomes directly reachable (e.g. server fixed, or run with a valid session
cookie via --cookie). It is wired but expects the endpoint to return CSV.

Site -> DKASC location slug and on-site reference PV system id (from the
download page's <select name="source"> option values):
    alice_springs : location 'alice-springs', e.g. source 91 (system "1A")
    yulara        : location 'yulara'
NOTE: DKASC does NOT host a "Tennant Creek" site (available locations are
alice-springs, yulara, dkp-microgrid, nt-solar-resource) — see project notes.

Usage:
    python download_dkasc.py --site alice_springs --source 91 \
        --start 2018-01-01 --finish 2022-12-31
"""
from __future__ import annotations

import argparse
import os
import sys

import requests

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from utils.config import SITES, YEAR_START, YEAR_END  # noqa: E402

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "data_raw")
EXPORT_URL = ("https://solarcentre.spinifexvalley.com.au"
              "/weather/export-data-query")

# DKASC location slugs (site -> portal location)
SITE_LOCATION = {
    "alice_springs": "alice-springs",
    "yulara": "yulara",
    # tennant_creek not hosted on DKASC
}


def download_site(site: str, source: str, start: str, finish: str,
                  interval: str = "Measurement_Hourly",
                  cookie: str | None = None) -> str:
    os.makedirs(RAW_DIR, exist_ok=True)
    out = os.path.join(RAW_DIR, f"dkasc_{site}.csv")
    loc = SITE_LOCATION.get(site, site)
    params = {"start": start, "finish": finish,
              "source": source, "interval": interval}
    headers = {
        "Referer": f"https://dkasolarcentre.com.au/download?location={loc}",
        "User-Agent": "Mozilla/5.0",
    }
    if cookie:
        headers["Cookie"] = cookie
    print(f"[dkasc] {site}: GET export source={source} {start}..{finish} "
          f"interval={interval}")
    try:
        r = requests.get(EXPORT_URL, params=params, headers=headers,
                         timeout=180)
        if r.status_code != 200 or r.text.lstrip().startswith("<!DOCTYPE"):
            raise RuntimeError(
                f"endpoint returned {r.status_code} / non-CSV body. "
                f"This endpoint is captcha-gated and currently 500s for "
                f"direct requests — download manually (see module docstring) "
                f"and save to {out}")
        with open(out, "w") as f:
            f.write(r.text)
        print(f"[dkasc] {site}: saved -> {out} "
              f"({os.path.getsize(out)/1e6:.2f} MB)")
    except Exception as e:  # noqa: BLE001
        print(f"[dkasc] {site}: FAILED ({e})", file=sys.stderr)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", choices=list(SITES), required=True)
    ap.add_argument("--source", required=True, help="DKASC system id")
    ap.add_argument("--start", default=f"{YEAR_START}-01-01")
    ap.add_argument("--finish", default=f"{YEAR_END}-12-31")
    ap.add_argument("--interval", default="Measurement_Hourly",
                    choices=["Measurement", "Measurement_Hourly",
                             "Measurement_Daily"])
    ap.add_argument("--cookie", default=None,
                    help="session cookie from a browser download, if needed")
    args = ap.parse_args()
    download_site(args.site, args.source, args.start, args.finish,
                  args.interval, args.cookie)


if __name__ == "__main__":
    main()
