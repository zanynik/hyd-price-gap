"""Fetch daily mandi (wholesale) prices for Hyderabad-area markets from Agmarknet
via the data.gov.in open API, and append new rows to data/mandi_prices.csv.

Needs a free API key from https://data.gov.in (env var DATA_GOV_IN_API_KEY).
Uses only the Python standard library.
"""
from __future__ import annotations

import csv
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
MANDI_CSV = DATA / "mandi_prices.csv"

# "Current Daily Price of Various Commodities from Various Markets (Mandi)"
RESOURCE_ID = os.environ.get("AGMARKNET_RESOURCE_ID", "9ef84268-d588-465a-a308-a864a43d0070")
API_URL = f"https://api.data.gov.in/resource/{RESOURCE_ID}"

STATE = "Telangana"
# Districts that make up greater Hyderabad.
DISTRICTS = {"hyderabad", "ranga reddy", "rangareddy", "medchal", "medchal malkajgiri", "sangareddy"}

FIELDS = ["arrival_date", "state", "district", "market", "commodity", "variety",
          "min_price", "max_price", "modal_price"]


def load_commodity_names() -> set[str]:
    cfg = json.loads((DATA / "commodities.json").read_text())
    return {name.lower() for item in cfg["items"] for name in item["agmarknet"]}


def fetch_page(api_key: str, offset: int, limit: int = 500) -> list[dict]:
    params = {
        "api-key": api_key,
        "format": "json",
        "offset": offset,
        "limit": limit,
        "filters[state.keyword]": STATE,
    }
    url = API_URL + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=60) as resp:
        payload = json.load(resp)
    return payload.get("records", [])


def fetch_all(api_key: str) -> list[dict]:
    records, offset = [], 0
    while True:
        page = fetch_page(api_key, offset)
        records.extend(page)
        if len(page) < 500:
            return records
        offset += 500


def normalise(rec: dict) -> dict:
    # The API has used both lower-case and Title_Case keys over time.
    lower = {k.lower(): v for k, v in rec.items()}
    return {f: str(lower.get(f, "")).strip() for f in FIELDS}


def filter_records(records: list[dict], commodities: set[str]) -> list[dict]:
    out = []
    for rec in map(normalise, records):
        if rec["state"].lower() != STATE.lower():
            continue
        if rec["district"].lower() not in DISTRICTS:
            continue
        if rec["commodity"].lower() not in commodities:
            continue
        if not rec["modal_price"]:
            continue
        out.append(rec)
    return out


def append_new(rows: list[dict], path: Path = MANDI_CSV) -> int:
    existing = set()
    if path.exists():
        with path.open() as f:
            for r in csv.DictReader(f):
                existing.add((r["arrival_date"], r["market"], r["commodity"], r["variety"]))
    new = [r for r in rows if (r["arrival_date"], r["market"], r["commodity"], r["variety"]) not in existing]
    write_header = not path.exists()
    with path.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if write_header:
            w.writeheader()
        w.writerows(new)
    return len(new)


def main() -> int:
    api_key = os.environ.get("DATA_GOV_IN_API_KEY")
    if not api_key:
        print("DATA_GOV_IN_API_KEY is not set; skipping mandi fetch.", file=sys.stderr)
        return 0
    try:
        records = fetch_all(api_key)
    except OSError as exc:  # URLError subclasses OSError
        # data.gov.in appears to refuse connections from outside India
        # (e.g. GitHub-hosted runners). Don't fail the whole update.
        print(f"::warning::Could not reach data.gov.in ({exc}). "
              "Run this step from an Indian IP (self-hosted runner).", file=sys.stderr)
        return 0
    rows = filter_records(records, load_commodity_names())
    added = append_new(rows)
    print(f"Fetched {len(records)} Telangana records, {len(rows)} matched, {added} new rows saved.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
