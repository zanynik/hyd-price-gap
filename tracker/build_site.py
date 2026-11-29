"""Build docs/index.html (GitHub Pages) and docs/data.json from the CSVs.

For each basket item it takes the latest Hyderabad mandi modal price and the
latest retail price (local Hyderabad entries preferred over national averages)
and shows the gap: how much of what a shopper pays never reaches the mandi.
"""
from __future__ import annotations

import csv
import html
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DOCS = ROOT / "docs"


def parse_date(s: str) -> datetime:
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(s.strip(), fmt)
        except ValueError:
            pass
    raise ValueError(f"Unrecognised date: {s!r}")


def load_items() -> list[dict]:
    return json.loads((DATA / "commodities.json").read_text())["items"]


def read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open() as f:
        return list(csv.DictReader(f))


def latest_mandi(rows: list[dict], names: list[str]) -> dict | None:
    """Average modal price (₹/quintal) across markets on the latest date."""
    wanted = {n.lower() for n in names}
    rows = [r for r in rows if r["commodity"].lower() in wanted and r["modal_price"]]
    if not rows:
        return None
    last = max(parse_date(r["arrival_date"]) for r in rows)
    day = [r for r in rows if parse_date(r["arrival_date"]) == last]
    prices = [float(r["modal_price"]) for r in day]
    return {
        "date": last.strftime("%Y-%m-%d"),
        "per_kg": round(sum(prices) / len(prices) / 100, 2),
        "markets": sorted({r["market"] for r in day}),
    }


def is_local(location: str) -> bool:
    loc = location.lower()
    return any(k in loc for k in ("hyderabad", "nagol", "uppal", "secunderabad", "telangana"))


def latest_retail(rows: list[dict], item_id: str) -> dict | None:
    rows = [r for r in rows if r["item"] == item_id and r["price_per_kg"]]
    if not rows:
        return None
    local = [r for r in rows if is_local(r["location"])]
    pool = local or rows
    last = max(parse_date(r["date"]) for r in pool)
    day = [r for r in pool if parse_date(r["date"]) == last]
    prices = [float(r["price_per_kg"]) for r in day]
    return {
        "date": last.strftime("%Y-%m-%d"),
        "per_kg": round(sum(prices) / len(prices), 2),
        "location": "; ".join(sorted({r["location"] for r in day})),
        "source": "; ".join(sorted({r["source"] for r in day})),
        "local": bool(local),
    }


def build_rows() -> list[dict]:
    mandi_rows = read_csv(DATA / "mandi_prices.csv")
    retail_rows = read_csv(DATA / "retail_prices.csv")
    out = []
    for item in load_items():
        m = latest_mandi(mandi_rows, item["agmarknet"])
        r = latest_retail(retail_rows, item["id"])
        gap = None
        if m and r and r["per_kg"] > 0:
            gap = round((r["per_kg"] - m["per_kg"]) / r["per_kg"] * 100, 1)
        out.append({"id": item["id"], "label": item["label"], "note": item["processing_note"],
                    "mandi": m, "retail": r, "gap_pct": gap})
    return out


def render(rows: list[dict], generated: str) -> str:
    def cell_price(p):
        return f"₹{p['per_kg']:.2f}" if p else "—"

    cards = []
    for row in rows:
        m, r, gap = row["mandi"], row["retail"], row["gap_pct"]
        width = max(0, min(100, gap)) if gap is not None else 0
        gap_txt = f"{gap:.0f}%" if gap is not None else "not enough data yet"
        caveats = []
        if r and not r["local"]:
            caveats.append(f"Retail figure is {html.escape(r['location'])}, not a Hyderabad shop price yet.")
        if row["note"]:
            caveats.append(html.escape(row["note"]))
        detail = []
        if m:
            detail.append(f"Mandi {m['date']}: {html.escape(', '.join(m['markets']))}")
        if r:
            detail.append(f"Retail {r['date']}: {html.escape(r['source'])}")
        cards.append(f"""
      <section class="card">
        <div class="head"><h2>{html.escape(row['label'])}</h2><span class="gap{'' if gap is not None else ' empty'}">{gap_txt}</span></div>
        <div class="bar"><span style="width:{width}%"></span></div>
        <div class="nums"><div><small>Mandi (wholesale)</small><b>{cell_price(m)}</b></div>
        <div><small>Retail</small><b>{cell_price(r)}</b></div></div>
        {''.join(f'<p class="caveat">{c}</p>' for c in caveats)}
        {''.join(f'<p class="src">{d}</p>' for d in detail)}
      </section>""")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Hyderabad Price Gap Tracker</title>
<style>
  :root {{ --ink:#1d1d1b; --muted:#6b6b66; --line:#e4e2dc; --bg:#faf9f6; --accent:#b3462f; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font:16px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif; color:var(--ink); background:var(--bg); }}
  main {{ max-width:720px; margin:0 auto; padding:32px 20px 64px; }}
  h1 {{ font-size:1.7rem; margin:0 0 6px; }}
  .lede {{ color:var(--muted); margin:0 0 24px; }}
  .card {{ background:#fff; border:1px solid var(--line); border-radius:12px; padding:16px 18px; margin-bottom:14px; }}
  .head {{ display:flex; justify-content:space-between; align-items:baseline; gap:12px; }}
  h2 {{ font-size:1.1rem; margin:0; }}
  .gap {{ color:var(--accent); font-weight:700; font-variant-numeric:tabular-nums; }}
  .gap.empty {{ color:var(--muted); font-weight:400; font-size:.85rem; }}
  .bar {{ height:8px; background:#f0eee8; border-radius:4px; margin:10px 0 12px; overflow:hidden; }}
  .bar span {{ display:block; height:100%; background:var(--accent); }}
  .nums {{ display:flex; gap:32px; }}
  .nums small {{ display:block; color:var(--muted); font-size:.8rem; }}
  .nums b {{ font-size:1.2rem; font-variant-numeric:tabular-nums; }}
  .caveat {{ font-size:.85rem; color:#7a5a12; margin:10px 0 0; }}
  .src {{ font-size:.78rem; color:var(--muted); margin:4px 0 0; }}
  footer {{ color:var(--muted); font-size:.85rem; margin-top:28px; }}
  a {{ color:var(--accent); }}
</style>
</head>
<body>
<main>
  <h1>Hyderabad Price Gap Tracker</h1>
  <p class="lede">How much of what a Hyderabad household pays for staples is added between the mandi and the shop.
  The red figure is the share of the retail price that does not reach the wholesale market.</p>
  {''.join(cards)}
  <footer>
    <p>Mandi prices: Agmarknet via data.gov.in (modal price, averaged across Hyderabad-area markets on the latest day).
    Retail prices: shop checks logged in <code>data/retail_prices.csv</code>, plus Department of Consumer Affairs averages where no local check exists yet.
    Some gap is real cost: transport, storage, wastage, milling and the shopkeeper's wage.</p>
    <p>A project of <a href="https://www.zeroprofit.food/">Zero Margin Food Systems Foundation</a>. Updated {generated}.</p>
  </footer>
</main>
</body>
</html>
"""


def main() -> None:
    rows = build_rows()
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    DOCS.mkdir(exist_ok=True)
    (DOCS / "data.json").write_text(json.dumps({"generated": generated, "items": rows}, indent=2, ensure_ascii=False))
    (DOCS / "index.html").write_text(render(rows, generated))
    print(f"Built site with {len(rows)} items.")


if __name__ == "__main__":
    main()
