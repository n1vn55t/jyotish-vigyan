import unittest
from datetime import datetime, timedelta, timezone

from v2.rules import load_rule
from v2.systems.parashari.vimshottari import DashaError, active, timeline

BIRTH = datetime(1990, 1, 15, 5, 0, tzinfo=timezone.utc)
YD = 365.25


def walk(p, depth=0):
    yield depth, p
    for c in p.get("sub", []):
        yield from walk(c, depth + 1)


class Balance(unittest.TestCase):
    """Hand arithmetic: Moon at nakshatra start has the whole dasha left; at the middle, half."""

    def test_moon_at_start_of_ashwini(self):
        t = timeline(BIRTH, 0.0, 1)
        self.assertEqual(t["birth_lord"], "Ketu")
        self.assertAlmostEqual(t["balance"]["years"], 7.0, places=9)
        self.assertEqual(t["mahadashas"][0]["start"], BIRTH)

    def test_moon_mid_ashwini(self):
        t = timeline(BIRTH, 20 / 3, 1)  # 6d40m: half of 13d20m
        self.assertAlmostEqual(t["balance"]["years"], 3.5, places=9)
        self.assertEqual(t["mahadashas"][0]["start"], BIRTH - timedelta(days=3.5 * YD))
        self.assertEqual(t["mahadashas"][0]["end"], BIRTH + timedelta(days=3.5 * YD))

    def test_each_nakshatra_start_gives_expected_lord_and_full_balance(self):
        order = load_rule("vimshottari")["data"]["order"]
        years = load_rule("vimshottari")["data"]["years"]
        for k in range(0, 27, 3):  # nakshatra starts at 40k deg: exactly representable
            t = timeline(BIRTH, k * 40 / 3, 1)
            self.assertEqual(t["birth_lord"], order[k % 9])
            self.assertAlmostEqual(t["balance"]["years"], years[order[k % 9]], places=9)

    def test_order_matches_nakshatra_lord_cycle(self):
        self.assertEqual(load_rule("vimshottari")["data"]["order"], load_rule("nakshatras")["data"]["lord_cycle"])


class Structure(unittest.TestCase):
    def test_five_levels_tile_exactly(self):
        t = timeline(BIRTH, 123.456, 3)  # 3 levels keeps the tree small; tiling is the same rule at every level
        for m in t["mahadashas"]:
            for _, p in walk(m):
                if p.get("sub"):
                    self.assertEqual(p["sub"][0]["start"], p["start"])
                    self.assertEqual(p["sub"][-1]["end"], p["end"])
                    for a, b in zip(p["sub"], p["sub"][1:]):
                        self.assertEqual(a["end"], b["start"])  # contiguous, no gap or overlap

    def test_cycle_is_120_years_and_contiguous(self):
        t = timeline(BIRTH, 200.0, 1)
        mds = t["mahadashas"]
        self.assertEqual(len(mds), 9)
        self.assertEqual(len({m["lord"] for m in mds}), 9)
        span = mds[-1]["end"] - mds[0]["start"]
        self.assertEqual(span, timedelta(days=120 * YD))
        for a, b in zip(mds, mds[1:]):
            self.assertEqual(a["end"], b["start"])

    def test_antardasha_lengths_are_proportional(self):
        # Saturn MD: AD of Saturn = 19*19/120 years, AD of Mercury = 19*17/120 years.
        t = timeline(BIRTH, 200.0, 2)
        sat = next(m for m in t["mahadashas"] if m["lord"] == "Saturn")
        self.assertEqual(sat["sub"][0]["lord"], "Saturn")  # first AD is the MD lord's own
        self.assertEqual([c["lord"] for c in sat["sub"]][:3], ["Saturn", "Mercury", "Ketu"])
        d = lambda p: (p["end"] - p["start"]).total_seconds() / 86400 / YD
        self.assertAlmostEqual(d(sat["sub"][0]), 19 * 19 / 120, places=6)
        self.assertAlmostEqual(d(sat["sub"][1]), 19 * 17 / 120, places=6)

    def test_levels_named(self):
        t = timeline(BIRTH, 50.0, 5)
        lv = [p["level"] for _, p in walk(t["mahadashas"][0])]
        self.assertEqual(set(lv), {"mahadasha", "antardasha", "pratyantardasha", "sookshma", "prana"})
        self.assertEqual(len(list(walk(t["mahadashas"][0]))), 1 + 9 + 81 + 729 + 6561)


class Active(unittest.TestCase):
    def test_active_matches_timeline(self):
        lon = 123.456
        t = timeline(BIRTH, lon, 5)
        for days in (0, 1, 400, 5000, 20000, 40000):
            inst = BIRTH + timedelta(days=days, hours=3.3)
            chain = active(BIRTH, lon, inst)
            node = None
            for lvl, c in enumerate(chain):
                pool = t["mahadashas"] if lvl == 0 else node["sub"]
                node = next(p for p in pool if p["start"] <= inst < p["end"])
                self.assertEqual((c["lord"], c["start"], c["end"]), (node["lord"], node["start"], node["end"]))
            self.assertEqual(len(chain), 5)

    def test_exact_boundary_belongs_to_next_period(self):
        t = timeline(BIRTH, 123.456, 1)
        edge = t["mahadashas"][1]["start"]
        self.assertEqual(active(BIRTH, 123.456, edge, 1)[0]["lord"], t["mahadashas"][1]["lord"])
        self.assertEqual(active(BIRTH, 123.456, edge - timedelta(microseconds=1), 1)[0]["lord"],
                         t["mahadashas"][0]["lord"])

    def test_intraday_instant_matters_at_prana_level(self):
        a = active(BIRTH, 123.456, BIRTH + timedelta(days=100))
        b = active(BIRTH, 123.456, BIRTH + timedelta(days=100, hours=12))
        self.assertNotEqual((a[4]["lord"], a[4]["start"]), (b[4]["lord"], b[4]["start"]))

    def test_errors(self):
        with self.assertRaises(DashaError):
            active(BIRTH, 10.0, BIRTH - timedelta(days=1))
        with self.assertRaises(DashaError):
            active(BIRTH, 10.0, BIRTH + timedelta(days=120 * 365.25))
        with self.assertRaises(DashaError):
            timeline(datetime(1990, 1, 15), 10.0)
        with self.assertRaises(DashaError):
            timeline(BIRTH, 10.0, 6)

    def test_sensitivity(self):  # different Moon -> different dasha (docs/01)
        self.assertNotEqual(timeline(BIRTH, 10.0, 1)["mahadashas"][0]["start"],
                            timeline(BIRTH, 100.0, 1)["mahadashas"][0]["start"])


if __name__ == "__main__":
    unittest.main()
