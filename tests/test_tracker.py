import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tracker"))

import build_site  # noqa: E402
import fetch_mandi  # noqa: E402

SAMPLE = [
    {"State": "Telangana", "District": "Hyderabad", "Market": "Bowenpally", "Commodity": "Onion",
     "Variety": "Onion", "Arrival_Date": "27/11/2026", "Min_Price": "3000", "Max_Price": "4500", "Modal_Price": "4000"},
    {"state": "Telangana", "district": "Warangal", "market": "Warangal", "commodity": "Onion",
     "variety": "Onion", "arrival_date": "27/11/2026", "modal_price": "3500"},
    {"state": "Telangana", "district": "Ranga Reddy", "market": "Saroornagar", "commodity": "Cotton",
     "variety": "x", "arrival_date": "27/11/2026", "modal_price": "7000"},
]


class FetchTests(unittest.TestCase):
    def test_filter_keeps_hyderabad_basket_only(self):
        rows = fetch_mandi.filter_records(SAMPLE, {"onion"})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["market"], "Bowenpally")
        self.assertEqual(rows[0]["modal_price"], "4000")

    def test_append_dedupes(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "m.csv"
            rows = fetch_mandi.filter_records(SAMPLE, {"onion"})
            self.assertEqual(fetch_mandi.append_new(rows, p), 1)
            self.assertEqual(fetch_mandi.append_new(rows, p), 0)
            with p.open() as f:
                self.assertEqual(len(list(csv.DictReader(f))), 1)


class BuildTests(unittest.TestCase):
    def test_gap_prefers_local_retail(self):
        mandi = [{"arrival_date": "27/11/2026", "market": "A", "commodity": "Onion", "modal_price": "4000"},
                 {"arrival_date": "27/11/2026", "market": "B", "commodity": "Onion", "modal_price": "3000"},
                 {"arrival_date": "01/11/2026", "market": "A", "commodity": "Onion", "modal_price": "9000"}]
        m = build_site.latest_mandi(mandi, ["Onion"])
        self.assertEqual(m["per_kg"], 35.0)
        retail = [{"date": "2026-11-28", "item": "onion", "location": "All-India average", "source": "DoCA", "price_per_kg": "53"},
                  {"date": "2026-11-20", "item": "onion", "location": "Nagol kirana", "source": "visit", "price_per_kg": "70"}]
        r = build_site.latest_retail(retail, "onion")
        self.assertTrue(r["local"])
        self.assertEqual(r["per_kg"], 70.0)

    def test_site_builds(self):
        rows = build_site.build_rows()
        html = build_site.render(rows, "now")
        self.assertIn("Hyderabad Price Gap Tracker", html)


if __name__ == "__main__":
    unittest.main()
