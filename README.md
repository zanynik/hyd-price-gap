# Hyderabad Price Gap Tracker

A public, daily-updated page comparing what Hyderabad households pay for staples (retail)
with what the same goods sell for at Hyderabad-area mandis (wholesale). Each item shows
the share of the retail price that never reaches the mandi.

A project of [Zero Margin Food Systems Foundation](https://www.zeroprofit.food/).

## How it works

| Piece | What it does |
|---|---|
| `tracker/fetch_mandi.py` | Pulls Agmarknet daily mandi prices for Telangana from the data.gov.in API and keeps Hyderabad, Ranga Reddy, Medchal and Sangareddy markets for basket items. Appends to `data/mandi_prices.csv`. |
| `data/retail_prices.csv` | Retail prices, entered by hand from shop visits (kirana, D-Mart, Blinkit, Rythu Bazaar). Hyderabad entries take priority over national averages. |
| `data/commodities.json` | The basket and how each item maps to Agmarknet commodity names. |
| `tracker/build_site.py` | Builds `docs/index.html` and `docs/data.json`. |
| `.github/workflows/update.yml` | Runs daily on GitHub Actions: test, fetch, build, commit. |

Standard library only, no dependencies.

## Setup (one time)

1. Get a free API key at https://data.gov.in (sign up, then "My Account" → API key).
2. In this repo: **Settings → Secrets and variables → Actions → New repository secret**,
   name `DATA_GOV_IN_API_KEY`.
3. **Settings → Pages**: deploy from branch `main`, folder `/docs`.
4. **Actions → Update prices → Run workflow** to fetch the first data.

## Logging a retail price

Add one row per item per shop to `data/retail_prices.csv` (editable on GitHub from a phone):

```
date,item,location,source,price_per_kg,notes
2026-12-02,onion,Nagol kirana (Road 3),shop visit,68,loose
```

`item` must be an `id` from `commodities.json`. Use a location containing "Hyderabad",
"Nagol", "Uppal", "Secunderabad" or "Telangana" so it counts as local.

## Caveats

- Mandi modal price is for raw produce; dal and atta include milling, packing and transport.
- Not all of the gap is profit: transport, storage, wastage and shop wages are real costs.
  The aim is to make the gap visible, not to claim it is all removable.
- The seed rows (national averages and one NaPanta onion figure from 3 Nov 2026) are placeholders
  until the first API fetch and local shop checks arrive.

## Local run

```
python -m unittest discover -s tests -v
DATA_GOV_IN_API_KEY=... python tracker/fetch_mandi.py
python tracker/build_site.py
```
