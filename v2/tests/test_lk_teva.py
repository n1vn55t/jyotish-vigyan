import unittest
from datetime import datetime, timezone

from v2.core import ephemeris, houses
from v2.systems.lal_kitab.teva import TevaError, teva, teva_from_houses

ALL = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]


def hs(**kw):
    return {p: 1 for p in ALL} | kw


class Tables(unittest.TestCase):
    def test_kaal_purush_house_signs_and_lords(self):
        r = teva_from_houses(hs(Sun=1, Moon=2, Mars=3, Mercury=4, Jupiter=5, Venus=6, Saturn=7, Rahu=8, Ketu=9))
        want = [("Sun", "Aries", "Mars"), ("Moon", "Taurus", "Venus"), ("Mars", "Gemini", "Mercury"),
                ("Mercury", "Cancer", "Moon"), ("Jupiter", "Leo", "Sun"), ("Venus", "Virgo", "Mercury"),
                ("Saturn", "Libra", "Venus"), ("Rahu", "Scorpio", "Mars"), ("Ketu", "Sagittarius", "Jupiter")]
        for p, sign, lord in want:
            self.assertEqual((r["planets"][p]["kaal_purush_sign"], r["planets"][p]["house_lord"]), (sign, lord), p)
        self.assertEqual([teva_from_houses(hs(Sun=h))["planets"]["Sun"]["house_lord"] for h in (10, 11, 12)],
                         ["Saturn", "Saturn", "Jupiter"])

    def test_pakka_ghar_flags(self):
        r = teva_from_houses(hs(Sun=1, Moon=4, Mars=8, Mercury=7, Jupiter=12, Venus=7, Saturn=11, Rahu=12, Ketu=6))
        for p in ALL:
            self.assertTrue(r["planets"][p]["in_pakka_ghar"], p)
        r = teva_from_houses(hs(Mercury=1, Sun=2))  # v1 treated Mercury-in-1 as pakka; no source supports it
        self.assertFalse(r["planets"]["Mercury"]["in_pakka_ghar"])
        self.assertFalse(r["planets"]["Sun"]["in_pakka_ghar"])
        self.assertEqual(r["planets"]["Jupiter"]["pakka_ghar"], [2, 5, 9, 12])
        self.assertNotIn(11, r["planets"]["Jupiter"]["pakka_ghar"])

    def test_exalted_and_debilitated(self):
        ex = {"Sun": 1, "Moon": 2, "Mars": 10, "Mercury": 6, "Jupiter": 4, "Venus": 12, "Saturn": 7}
        de = {"Sun": 7, "Moon": 8, "Mars": 4, "Mercury": 12, "Jupiter": 10, "Venus": 6, "Saturn": 1}
        for p, h in ex.items():
            self.assertEqual(teva_from_houses(hs(**{p: h}))["planets"][p]["status"], "exalted", p)
        for p, h in de.items():
            self.assertEqual(teva_from_houses(hs(**{p: h}))["planets"][p]["status"], "debilitated", p)
        self.assertEqual(teva_from_houses(hs(Sun=5))["planets"]["Sun"]["status"], "neutral")

    def test_nodes_have_no_exaltation_until_sourced(self):
        for h in range(1, 13):
            self.assertEqual(teva_from_houses(hs(Rahu=h, Ketu=h))["planets"]["Rahu"]["status"], "neutral")

    def test_occupants_and_validation(self):
        r = teva_from_houses(hs(Sun=5, Moon=5))
        self.assertEqual(r["occupants"][5], ["Sun", "Moon"])
        self.assertEqual(sum(len(v) for v in r["occupants"].values()), 9)
        with self.assertRaises(TevaError):
            teva_from_houses(hs(Sun=13))
        with self.assertRaises(TevaError):
            teva_from_houses({"Sun": 1})


class FromBirth(unittest.TestCase):
    DT = datetime(1990, 1, 15, 5, 0, tzinfo=timezone.utc)

    def test_house_is_from_ascendant_not_from_aries(self):
        r = teva(self.DT, 25.4358, 81.8463)
        asc_sign = r["ascendant_sign"]
        eph = ephemeris.positions(self.DT, "LAHIRI")["grahas"]
        for p in ALL:
            sign = int(eph[p]["lon_sidereal"] // 30) + 1
            self.assertEqual(r["planets"][p]["house"], (sign - asc_sign) % 12 + 1, p)
        self.assertEqual(r["planets"]["Ketu"]["house"], (r["planets"]["Rahu"]["house"] + 5) % 12 + 1)
        self.assertEqual(r["ayanamsha"]["name"], "LAHIRI")

    def test_same_planets_different_ascendant_different_teva(self):
        a, b = teva(self.DT, 25.4358, 81.8463), teva(datetime(1990, 1, 15, 11, 0, tzinfo=timezone.utc), 25.4358, 81.8463)
        self.assertNotEqual(a["ascendant_sign"], b["ascendant_sign"])
        self.assertNotEqual({p: v["house"] for p, v in a["planets"].items()},
                            {p: v["house"] for p, v in b["planets"].items()})

    def test_provenance(self):
        r = teva(self.DT, 25.4358, 81.8463)
        self.assertEqual(r["rules"]["pakka_ghar"][2], "Resolved")
        self.assertEqual(r["rules"]["kaal_purush"][2], "Majority")


if __name__ == "__main__":
    unittest.main()
