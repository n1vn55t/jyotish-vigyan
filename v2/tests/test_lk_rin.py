import unittest

from v2.rules import load_rule
from v2.systems.lal_kitab.rin import RinError, rins

ALL = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
# (key, planet, house) that must fire the rin, written by hand from docs/05 section 5.7.
POSITIVE = {"pitru": ("Venus", 2), "matru": ("Ketu", 4), "stri": ("Sun", 7), "swa": ("Saturn", 5),
            "bhai": ("Mercury", 8), "behen": ("Moon", 3), "nirdayi": ("Mars", 11), "ajanma": ("Sun", 12),
            "kudrati": ("Moon", 6)}
RULE = load_rule("lk_rin")["data"]


def parked(**kw):
    """All planets in house 3 (Kaal Purush Gemini) except the given ones; house 3 only fires 'behen' with the Moon."""
    base = {p: 3 for p in ALL}
    base["Moon"] = 1  # keep the Moon away from house 3 by default
    return base | kw


class OnePerRin(unittest.TestCase):
    def test_nine_rins_exist(self):
        self.assertEqual(set(RULE), set(POSITIVE))
        self.assertEqual(len(RULE), 9)

    def test_positive_case_fires_with_evidence(self):
        for key, (planet, house) in POSITIVE.items():
            r = rins(parked(**{planet: house}))
            hit = [x for x in r["rins"] if x["rin"] == key]
            self.assertEqual(len(hit), 1, key)
            self.assertIn({"planet": planet, "house": house}, hit[0]["triggers"], key)
            self.assertEqual(hit[0]["rule_id"], f"lal_kitab.rin.{key}")
            self.assertEqual(hit[0]["remedy_kind"], "family")

    def test_negative_case_does_not_fire(self):
        # Move the trigger planet to a house outside the rin's houses (and not 3 for 'behen').
        for key, (planet, house) in POSITIVE.items():
            safe = next(h for h in (1, 3, 4, 8, 9, 12) if h not in RULE[key]["houses"] and h != 0)
            r = rins(parked(**{planet: safe}))
            self.assertNotIn(key, [x["rin"] for x in r["rins"]], (key, planet, safe))

    def test_trigger_planet_must_be_in_the_listed_houses_not_just_any_house(self):
        # Ketu in 2 is Astroshastra's Stri-rin variant; it fits no row here and must not create Stri rin.
        r = rins(parked(Ketu=2))
        self.assertNotIn("stri", [x["rin"] for x in r["rins"]])

    def test_wrong_planet_in_right_house_does_not_fire(self):
        r = rins(parked(Jupiter=2))  # Jupiter is the significator itself, not an enemy trigger
        self.assertNotIn("pitru", [x["rin"] for x in r["rins"]])


class Combinations(unittest.TestCase):
    def test_multiple_triggers_listed(self):
        r = rins(parked(Venus=5, Saturn=5, Rahu=5, Ketu=5))
        swa = next(x for x in r["rins"] if x["rin"] == "swa")
        self.assertEqual([t["planet"] for t in swa["triggers"]], ["Venus", "Saturn", "Rahu", "Ketu"])
        self.assertEqual({x["rin"] for x in r["rins"]} >= {"swa", "pitru"}, True)  # Venus/Rahu in 5 also Pitru

    def test_one_planet_can_start_two_rins(self):
        r = {x["rin"] for x in rins(parked(Rahu=2))["rins"]}
        self.assertTrue({"pitru", "stri"} <= r)

    def test_no_rin_when_nothing_fires(self):
        self.assertEqual(rins({p: 3 for p in ALL} | {"Moon": 1})["rins"], [])

    def test_sensitivity_and_validation(self):
        self.assertNotEqual(rins(parked(Ketu=4))["rins"], rins(parked(Ketu=5))["rins"])
        with self.assertRaises(RinError):
            rins({"Sun": 1})
        with self.assertRaises(RinError):
            rins(parked(Sun=13))

    def test_provenance_carries_support_tag(self):
        r = rins(parked(Mars=11))
        self.assertEqual(next(x for x in r["rins"] if x["rin"] == "nirdayi")["support"], "Conflict")
        self.assertEqual(r["rules"][0], "lal_kitab.rin")


if __name__ == "__main__":
    unittest.main()
