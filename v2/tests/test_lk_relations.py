import unittest
from datetime import datetime, timedelta, timezone

from v2.systems.lal_kitab.relations import RelationError, analyse
from v2.systems.lal_kitab.teva import teva

ALL = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]


def hs(**kw):  # everything parked in house 2 unless given, then Sun..Ketu adjusted by the test
    return {p: 2 for p in ALL} | kw


class Aspects(unittest.TestCase):
    def test_agreed_rows_only_by_default(self):
        r = analyse(hs(Sun=1, Moon=7))
        self.assertEqual([c["to_house"] for c in r["planets"]["Sun"]["aspects_cast"]], [7])
        self.assertEqual(r["planets"]["Sun"]["aspects_cast"][0]["strength"], 100)
        self.assertEqual(r["planets"]["Sun"]["aspects_cast"][0]["on"], ["Moon"])
        # house 2 (Conflict row 2->6) and house 8 (Conflict row 8->2) cast nothing by default
        self.assertEqual(r["planets"]["Mars"]["aspects_cast"], [])
        self.assertTrue(analyse(hs(Mars=8), include_conflict=True)["planets"]["Mars"]["aspects_cast"])
        self.assertEqual(analyse(hs(Mars=8))["planets"]["Mars"]["aspects_cast"], [])

    def test_every_agreed_row(self):
        rows = {1: ([7], 100), 4: ([10], 100), 3: ([9, 11], 50), 5: ([9], 50), 6: ([12], 25)}
        for h, (to, strength) in rows.items():
            c = analyse(hs(Sun=h))["planets"]["Sun"]["aspects_cast"]
            self.assertEqual([x["to_house"] for x in c], to, h)
            self.assertTrue(all(x["strength"] == strength for x in c))

    def test_aspects_are_one_way(self):
        r = analyse(hs(Sun=1, Moon=7))
        self.assertEqual(r["planets"]["Moon"]["aspects_cast"], [])  # 7 -> 1 does not exist
        r = analyse(hs(Sun=4, Moon=10))
        self.assertEqual(r["planets"]["Moon"]["aspects_cast"], [])  # 10 -> 4 does not exist

    def test_v1_extra_aspects_absent(self):
        for h in (9, 11, 12):  # v1 had 9->3/5, 11->3/5, 12->6/8; 5->11 also
            self.assertEqual(analyse(hs(Sun=h))["planets"]["Sun"]["aspects_cast"], [], h)
        self.assertEqual([c["to_house"] for c in analyse(hs(Sun=5))["planets"]["Sun"]["aspects_cast"]], [9])


class Sleeping(unittest.TestCase):
    def test_planet_sleeps_when_every_target_empty(self):
        r = analyse(hs(Sun=1))  # aspects house 7, which is empty
        self.assertTrue(r["planets"]["Sun"]["sleeping"] is False)  # Sun in house 1 is its pakka ghar
        r = analyse(hs(Mars=1))  # Mars not pakka in 1; house 7 empty
        self.assertTrue(r["planets"]["Mars"]["sleeping"])
        self.assertEqual(r["planets"]["Mars"]["reason"], "aspected_houses_empty")

    def test_planet_wakes_when_aspect_hits_a_planet(self):
        r = analyse(hs(Mars=1, Saturn=7))
        self.assertFalse(r["planets"]["Mars"]["sleeping"])
        self.assertEqual(r["planets"]["Mars"]["reason"], "aspects_occupied_house")
        self.assertEqual(r["planets"]["Mars"]["aspected_occupied_houses"], [7])

    def test_pakka_ghar_keeps_planet_awake(self):
        r = analyse(hs(Moon=4))  # pakka, house 10 empty
        self.assertFalse(r["planets"]["Moon"]["sleeping"])
        self.assertEqual(r["planets"]["Moon"]["reason"], "in_pakka_ghar")

    def test_documented_consequence_planets_in_7_9_10_11_12_sleep_unless_pakka(self):
        for h in (7, 9, 10, 11, 12):
            for p in ALL:
                if p in ("Rahu", "Ketu"):
                    continue
                r = analyse({q: 2 for q in ALL} | {p: h})
                pakka = h in {"Sun": [1], "Moon": [4], "Mars": [3, 8], "Mercury": [6, 7], "Jupiter": [2, 5, 9, 12],
                              "Venus": [7], "Saturn": [8, 10, 11]}[p]
                self.assertEqual(r["planets"][p]["sleeping"], not pakka, (p, h))
                if not pakka:
                    self.assertEqual(r["planets"][p]["reason"], "casts_no_aspect")

    def test_sleeping_house(self):
        r = analyse(hs(Sun=1, Moon=7))
        self.assertFalse(r["houses"][7]["sleeping"])      # occupied
        self.assertFalse(r["houses"][2]["sleeping"])      # occupied by the parked planets
        self.assertIn(5, r["sleeping_houses"])            # empty and nothing aspects it
        r = analyse(hs(Sun=1))
        self.assertFalse(r["houses"][7]["sleeping"])      # empty but aspected by Sun in 1
        self.assertEqual(r["houses"][7]["aspects_received"][0]["from"], "Sun")


class Masnui(unittest.TestCase):
    def test_each_listed_pair(self):
        cases = {("Sun", "Venus"): "Jupiter", ("Mercury", "Venus"): "Sun", ("Sun", "Jupiter"): "Moon",
                 ("Jupiter", "Rahu"): "Mercury", ("Venus", "Jupiter"): "Saturn"}
        for (a, b), want in cases.items():
            r = analyse(hs(**{a: 5, b: 5}))
            self.assertIn({"house": 5, "planets": sorted([a, b], key=ALL.index), "acts_as": want, "possible": True},
                          r["masnui"], (a, b))

    def test_three_planets_pairwise_no_chaining(self):
        r = analyse(hs(Sun=5, Venus=5, Jupiter=5))
        pairs = sorted((m["planets"][0], m["planets"][1], m["acts_as"]) for m in r["masnui"] if m["house"] == 5)
        # Sun+Venus -> Jupiter, Sun+Jupiter -> Moon, Venus+Jupiter -> Saturn; none combine again with a third
        self.assertEqual(pairs, sorted([("Sun", "Jupiter", "Moon"), ("Sun", "Venus", "Jupiter"),
                                        ("Jupiter", "Venus", "Saturn")]))
        self.assertEqual(len([m for m in r["masnui"] if m["house"] == 5]), 3)
        # the parked Rahu + Ketu pair (impossible in a real chart) is reported but flagged
        self.assertEqual([m["possible"] for m in r["masnui"] if m["house"] == 2], [False])

    def test_different_houses_form_nothing(self):
        self.assertEqual([m for m in analyse(hs(Sun=5, Venus=6))["masnui"] if {"Sun", "Venus"} == set(m["planets"])], [])

    def test_rahu_ketu_pair_never_occurs_in_real_charts(self):
        t0 = datetime(1990, 1, 1, tzinfo=timezone.utc)
        for k in range(0, 400, 7):
            tv = teva(t0 + timedelta(days=k * 13, hours=k), 25.4, 81.8)
            r = analyse({p: v["house"] for p, v in tv["planets"].items()})
            self.assertFalse([m for m in r["masnui"] if set(m["planets"]) == {"Rahu", "Ketu"}])


class Guards(unittest.TestCase):
    def test_input_validation_and_provenance(self):
        with self.assertRaises(RelationError):
            analyse({"Sun": 1})
        with self.assertRaises(RelationError):
            analyse(hs(Sun=0))
        r = analyse(hs(Sun=1))
        self.assertEqual(r["rules"]["aspects"][0], "lal_kitab.aspects")

    def test_sensitivity(self):
        a, b = analyse(hs(Mars=1, Saturn=7)), analyse(hs(Mars=1, Saturn=6))
        self.assertNotEqual(a["sleeping_planets"], b["sleeping_planets"])


if __name__ == "__main__":
    unittest.main()
