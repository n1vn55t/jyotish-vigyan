import unittest
from datetime import datetime, timezone

from v2.systems.kp.ruling_planets import RulingPlanetError, compute, ruling_planets

# Hand-worked moment (test data). Positions chosen so every star/sub below was derived by hand:
#   asc 100.0: Cancer (sign lord Moon), Pushya (star Saturn), sub Venus (400' into Pushya: Sa 126.7, Me 113.3,
#              Ke 46.7 -> 286.7, Ve 133.3 -> 420 > 400)
#   moon 10.0: Aries (sign lord Mars), Ashwini (star Ketu), sub Saturn (600' into Ashwini; Saturn spans 453.3-560?
#              order Ke 46.7, Ve 133.3, Su 40, Mo 66.7, Ma 46.7, Ra 120, Ju 106.7, Sa 126.7 -> ends 686.7 > 600)
LON = {"Sun": 100.0, "Moon": 10.0, "Mars": 205.0, "Mercury": 70.0, "Jupiter": 255.0, "Venus": 300.0,
       "Saturn": 330.0, "Rahu": 160.0, "Ketu": 340.0}
RETRO = {p: False for p in LON} | {"Saturn": True, "Rahu": True, "Ketu": True}


class HandWorkedMoments(unittest.TestCase):
    def test_moment_1_ksk5(self):
        r = compute(100.0, 10.0, "Mercury", LON, RETRO, "ksk5", "star_or_sub")
        self.assertEqual((r["lagna"]["star_lord"], r["lagna"]["sign_lord"], r["lagna"]["sub_lord"]),
                         ("Saturn", "Moon", "Venus"))
        self.assertEqual((r["moon"]["star_lord"], r["moon"]["sign_lord"], r["moon"]["sub_lord"]),
                         ("Ketu", "Mars", "Saturn"))
        # Base order: Saturn, Moon, Ketu, Mars, Mercury.
        # Rahu (Virgo, lord Mercury=RP; aspected by Saturn=RP) joins directly after its best-ranked RP, Saturn.
        # Moon: its star lord Ketu is a node (never counted retrograde) but its SUB lord Saturn is retrograde -> rejected.
        # Ketu sits in the star of retrograde Saturn -> rejected.
        self.assertEqual([x["planet"] for x in r["ruling_planets"]], ["Saturn", "Rahu", "Mars", "Mercury"])
        self.assertEqual([x["rank"] for x in r["ruling_planets"]], [1, 2, 3, 4])
        self.assertEqual(r["rejected"], [{"planet": "Moon", "code": "lord_retrograde", "position": "sub", "lord": "Saturn"},
                                         {"planet": "Ketu", "code": "lord_retrograde", "position": "star", "lord": "Saturn"}])
        star_only = compute(100.0, 10.0, "Mercury", LON, RETRO, "ksk5", "star")
        self.assertIn("Moon", [x["planet"] for x in star_only["ruling_planets"]])  # star rule ignores the sub
        rahu = r["ruling_planets"][1]
        self.assertEqual(rahu["roles"], [])
        self.assertEqual(rahu["added_by_node_rule"], [{"code": "sign_owned_by", "rp": "Mercury"},
                                                     {"code": "aspected_by", "rp": "Saturn"}])

    def test_moment_2_ext7_merges_roles(self):
        r = compute(100.0, 10.0, "Mercury", LON, RETRO, "ext7", "star_or_sub")
        # Order: asc_sub Venus, asc_star Saturn, moon_star Ketu, asc_sign Moon, moon_sign Mars, moon_sub Saturn
        # (duplicate, merged), day Mercury.
        names = [x["planet"] for x in r["ruling_planets"]]
        self.assertEqual(names[:2], ["Venus", "Saturn"])
        saturn = next(x for x in r["ruling_planets"] if x["planet"] == "Saturn")
        self.assertEqual(saturn["roles"], ["asc_star", "moon_sub"])
        self.assertEqual(names.count("Saturn"), 1)

    def test_moment_3_retro_rules(self):
        base = compute(100.0, 10.0, "Mercury", LON, RETRO, "ksk5", "off")
        self.assertEqual(base["rejected"], [])
        self.assertIn("Ketu", [x["planet"] for x in base["ruling_planets"]])
        # Venus (Dhanishta, star Mars; Dhanishta sub?) -> with Mars retrograde and star_or_sub the star rule fires
        retro = RETRO | {"Mars": True}
        r = compute(100.0, 10.0, "Venus", LON, retro, "ksk5", "star")
        self.assertIn({"planet": "Venus", "code": "lord_retrograde", "position": "star", "lord": "Mars"}, r["rejected"])

    def test_nodes_never_count_as_retrograde_planets(self):
        # Mercury sits in Rahu's star (Ardra) and Rahu is "retrograde": Mercury must NOT be rejected.
        r = compute(100.0, 10.0, "Mercury", LON, RETRO, "ksk5", "star_or_sub")
        self.assertIn("Mercury", [x["planet"] for x in r["ruling_planets"]])


class Wrapper(unittest.TestCase):
    PLACE = {"lat": 28.6139, "lon": 77.2090, "tz": "Asia/Kolkata"}
    T = datetime(2026, 11, 28, 4, 30, tzinfo=timezone.utc)

    def test_place_required_no_birthplace_fallback(self):
        for bad in (None, {}, {"lat": 28.6, "lon": 77.2}):
            with self.assertRaises(RulingPlanetError):
                ruling_planets(self.T, bad)

    def test_real_moment_is_consistent(self):
        r = ruling_planets(self.T, self.PLACE)
        self.assertEqual(r["profile"], "ksk5")
        self.assertEqual(r["ephemeris"], "moshier")
        self.assertEqual(r["ayanamsha"]["name"], "KRISHNAMURTI")
        top = [x["planet"] for x in r["ruling_planets"]]
        self.assertEqual(len(top), len(set(top)))
        self.assertIn(r["day_lord"], top + [x["planet"] for x in r["rejected"]])
        self.assertEqual(r["lagna"]["sign_lord"] in top or r["lagna"]["sign_lord"] in
                         [x["planet"] for x in r["rejected"]], True)

    def test_sensitivity_to_moment_and_place(self):
        a = ruling_planets(self.T, self.PLACE)
        b = ruling_planets(datetime(2026, 11, 28, 10, 30, tzinfo=timezone.utc), self.PLACE)
        c = ruling_planets(self.T, {"lat": 51.5, "lon": -0.12, "tz": "Europe/London"})
        self.assertNotEqual(a["lagna"]["lon"], b["lagna"]["lon"])
        self.assertNotEqual(a["lagna"]["lon"], c["lagna"]["lon"])

    def test_bad_options_error(self):
        with self.assertRaises(RulingPlanetError):
            ruling_planets(self.T, self.PLACE, profile="ksk9")
        with self.assertRaises(RulingPlanetError):
            ruling_planets(self.T, self.PLACE, retro_rule="sometimes")


if __name__ == "__main__":
    unittest.main()
