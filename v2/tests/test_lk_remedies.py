import unittest
from datetime import datetime, timezone

from v2.systems.lal_kitab.remedies import remedies
from v2.systems.lal_kitab.rin import rins
from v2.systems.lal_kitab.teva import teva_from_houses

ALL = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
NOW = datetime(2026, 11, 30, 6, 0, tzinfo=timezone.utc)
DELHI = {"lat": 28.6139, "lon": 77.209, "tz": "Asia/Kolkata"}


def run(**houses):
    ph = {p: 3 for p in ALL} | {"Moon": 1} | houses
    return remedies(teva_from_houses(ph), rins(ph), NOW, DELHI)


class Fires(unittest.TestCase):
    def test_only_when_condition_fires(self):
        r = run()
        self.assertEqual(r["personal"], [])
        self.assertEqual(r["family"], [])  # parked chart has no rin and no debilitated planet

    def test_each_debilitated_placement(self):
        for p, h in {"Sun": 7, "Moon": 8, "Mars": 4, "Mercury": 12, "Jupiter": 10, "Venus": 6, "Saturn": 1}.items():
            r = run(**{p: h})
            hit = [x for x in r["personal"] if x["planet"] == p]
            self.assertEqual(len(hit), 1, p)
            self.assertEqual(hit[0]["rule_id"], f"lal_kitab.remedy.debilitated.{p}")
            self.assertTrue(hit[0]["en"] and len(hit[0]["en"]) == len(hit[0]["hi"]), p)
            self.assertTrue(hit[0]["provisional"])
            self.assertEqual(hit[0]["days"], 43)

    def test_rin_gives_family_act(self):
        r = run(Ketu=4)  # Matru rin
        self.assertEqual([x["rin"] for x in r["family"]], ["matru"])
        self.assertTrue(r["family"][0]["one_time"])
        self.assertIn("silver", r["family"][0]["en"])

    def test_no_medical_item(self):
        r = run(Venus=6)
        text = " ".join(next(x for x in r["personal"] if x["planet"] == "Venus")["en"]).lower()
        self.assertNotIn("medicine", text)


class Daytime(unittest.TestCase):
    def test_window_is_at_current_place(self):
        r = run(Sun=7)
        self.assertLess(r["daytime"]["from"], r["daytime"]["to"])
        self.assertEqual(r["daytime"]["place"], DELHI)
        london = remedies(teva_from_houses({p: 3 for p in ALL} | {"Moon": 1}), {"rins": []}, NOW,
                          {"lat": 51.5, "lon": -0.12, "tz": "Europe/London"})
        self.assertNotEqual(london["daytime"]["from"], r["daytime"]["from"])

    def test_without_place_says_so(self):
        ph = {p: 3 for p in ALL} | {"Moon": 1}
        r = remedies(teva_from_houses(ph), rins(ph))
        self.assertIsNone(r["daytime"])
        self.assertEqual(r["daytime_reason"], "current_place_required")


if __name__ == "__main__":
    unittest.main()
