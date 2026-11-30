import unittest
from datetime import datetime, timedelta, timezone

from v2.core import ephemeris
from v2.systems.kp.coordinates import kp_coordinate
from v2.systems.kp.timing import (TimingError, dba_windows, fruitful_significators, moon_transits, timing)
from v2.systems.parashari.vimshottari import timeline as dasha_timeline

UTC = timezone.utc
AYAN = "KRISHNAMURTI"
T0 = datetime(2026, 12, 1, tzinfo=UTC)
ALL = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
RP = [{"planet": p, "rank": i + 1, "roles": []} for i, p in enumerate(ALL)]
RP_RESULT = {"ruling_planets": RP, "profile": "ksk5"}
PROMISED = {"event": "marriage", "verdict": "promised"}
# House significators for a made-up 3-house group; planets are real names, structure is what M7 returns.
HOUSE_SIG = {7: {"A": ["Venus"], "B": ["Mars"], "C": ["Jupiter"], "D": ["Venus"]},
             2: {"A": [], "B": [], "C": ["Moon"], "D": ["Venus"]},
             11: {"A": ["Mercury"], "B": [], "C": [], "D": ["Saturn"]}}


def hand_timeline(lords, start, end):
    """One mahadasha > bhukti > antara chain, lords given, all spanning [start, end] (test data)."""
    d = lambda l, sub=None: {"lord": l, "start": start, "end": end, **({"sub": [sub]} if sub else {})}
    return [d(lords[0], d(lords[1], d(lords[2])))]


class Fruitful(unittest.TestCase):
    def test_intersection_with_rps_in_rp_order(self):
        rp = [{"planet": "Saturn", "rank": 1}, {"planet": "Venus", "rank": 2}, {"planet": "Sun", "rank": 3}]
        f = fruitful_significators([2, 7, 11], HOUSE_SIG, rp)
        self.assertEqual(f["planets"], ["Saturn", "Venus"])  # Mars, Jupiter, Moon, Mercury are not RPs
        self.assertEqual(f["evidence"]["Venus"], ["D2", "A7", "D7"])

    def test_empty_when_no_overlap(self):
        self.assertEqual(fruitful_significators([7], HOUSE_SIG, [{"planet": "Sun", "rank": 1}])["planets"], [])


class DbaWindows(unittest.TestCase):
    def test_all_three_lords_must_be_fruitful_and_window_is_clipped(self):
        tl = hand_timeline(["Venus", "Venus", "Mars"], T0, T0 + timedelta(days=100))
        w = dba_windows(tl, {"Venus", "Mars"}, T0 + timedelta(days=10), T0 + timedelta(days=40))
        self.assertEqual(w, [{"dasha": "Venus", "bhukti": "Venus", "antara": "Mars", "from": T0 + timedelta(days=10),
                              "to": T0 + timedelta(days=40)}])
        self.assertEqual(dba_windows(tl, {"Venus"}, T0, T0 + timedelta(days=100)), [])  # Mars missing

    def test_needs_three_levels(self):
        with self.assertRaises(TimingError):
            dba_windows([{"lord": "Venus", "start": T0, "end": T0, "sub": [{"lord": "Sun", "start": T0, "end": T0}]}],
                        {"Venus"}, T0, T0 + timedelta(days=1))

    def test_real_dasha_boundaries_are_preserved(self):
        birth = datetime(1990, 1, 15, 5, 0, tzinfo=UTC)
        tl = dasha_timeline(birth, 123.456, 3)["mahadashas"]
        lords = {p["lord"] for p in tl}  # all nine -> every antara qualifies
        q0, q1 = datetime(2026, 1, 1, tzinfo=UTC), datetime(2027, 1, 1, tzinfo=UTC)
        wins = dba_windows(tl, lords, q0, q1)
        self.assertGreater(len(wins), 3)
        for a, b in zip(wins, wins[1:]):
            self.assertEqual(a["to"], b["from"])  # antara windows tile the query span exactly
        self.assertEqual(wins[0]["from"], q0)
        self.assertEqual(wins[-1]["to"], q1)


class MoonTransits(unittest.TestCase):
    F = ["Venus", "Mars", "Mercury"]
    t1 = T0 + timedelta(days=15)
    R = moon_transits(T0, t1, F, RP, AYAN)

    def test_qualifying_rule_holds_inside_every_interval(self):
        S, SR = set(self.F), set(ALL)
        self.assertGreater(len(self.R["ranked"]), 0)
        for it in self.R["ranked"]:
            mid = it["from"] + (it["to"] - it["from"]) / 2
            c = kp_coordinate(ephemeris.longitude(mid, "Moon", AYAN))
            self.assertEqual((c["sign_lord"], c["star_lord"], c["sub_lord"]),
                             (it["sign_lord"], it["star_lord"], it["sub_lord"]))
            self.assertIn(it["star_lord"], S)
            self.assertIn(it["sub_lord"], SR)

    def test_interval_edges_are_lord_changes_within_a_second(self):
        for it in self.R["ranked"][:6]:
            eps = timedelta(seconds=2)
            if it["from"] > T0 + eps:
                before = kp_coordinate(ephemeris.longitude(it["from"] - eps, "Moon", AYAN))
                after = kp_coordinate(ephemeris.longitude(it["from"] + eps, "Moon", AYAN))
                self.assertNotEqual((before["sign_lord"], before["star_lord"], before["sub_lord"]),
                                    (after["sign_lord"], after["star_lord"], after["sub_lord"]))

    def test_ranking_order_and_exclusions(self):
        keys = [(not i["sub_lord_is_rp"], -i["matches"], i["sub_lord_rp_rank"] or 99) for i in self.R["ranked"]]
        self.assertEqual(keys, sorted(keys))
        for w in self.R["weak"]:  # sign-only matches never rank and never satisfy the star rule
            self.assertNotIn(w["star_lord"], self.F)

    def test_rp_rank_breaks_ties(self):
        rp_swapped = [{"planet": p, "rank": i + 1} for i, p in enumerate(reversed(ALL))]
        a = [i["sub_lord"] for i in self.R["ranked"]]
        b = [i["sub_lord"] for i in moon_transits(T0, self.t1, self.F, rp_swapped, AYAN)["ranked"]]
        self.assertEqual(sorted(a), sorted(b))   # same intervals
        self.assertNotEqual(a, b)                # different order


class Cascade(unittest.TestCase):
    TL = hand_timeline(["Venus", "Mars", "Mercury"], T0, T0 + timedelta(days=120))

    def run_timing(self, **kw):
        return timing(PROMISED, HOUSE_SIG, [2, 7, 11], RP_RESULT, self.TL, T0, T0 + timedelta(days=120),
                      AYAN, **kw)

    def test_dba_to_sun_to_moon(self):
        r = self.run_timing()
        self.assertEqual(r["fruitful_significators"], ["Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"])
        self.assertEqual(len(r["windows"]), 1)
        w = r["windows"][0]
        self.assertEqual((w["dasha"], w["bhukti"], w["antara"]), ("Venus", "Mars", "Mercury"))
        self.assertEqual(w["from"], T0)
        self.assertIn(w["narrowed_to"], ("sun", "moon"))
        for sw in w["sun_windows"]:
            self.assertGreaterEqual(sw["from"], w["from"])
            self.assertLessEqual(sw["to"], w["to"])
        for m in w["moon_transits"]:  # every Moon interval lies inside a Sun window
            self.assertTrue(any(s["from"] <= m["from"] and m["to"] <= s["to"] for s in w["sun_windows"]))
        self.assertEqual(r["narrowed_to"], w["narrowed_to"])
        self.assertIn("kp.moon_transit.v1", r["rule_ids"])

    def test_cascade_stops_when_dba_misses(self):
        tl = hand_timeline(["Sun", "Sun", "Sun"], T0, T0 + timedelta(days=120))  # Sun is not fruitful
        r = timing(PROMISED, HOUSE_SIG, [2, 7, 11], RP_RESULT, tl, T0, T0 + timedelta(days=120), AYAN)
        self.assertEqual(r["windows"], [])
        self.assertIsNone(r["narrowed_to"])

    def test_no_fruitful_planet_stops_immediately(self):
        r = timing(PROMISED, HOUSE_SIG, [2, 7, 11], {"ruling_planets": [{"planet": "Sun", "rank": 1}], "profile": "ksk5"},
                   self.TL, T0, T0 + timedelta(days=120), AYAN)
        self.assertEqual((r["windows"], r["narrowed_to"]), ([], None))
        self.assertEqual(r["reason"], "no_fruitful_significator")

    def test_lagna_step_is_optional_and_nested(self):
        r = self.run_timing(lagna_place={"lat": 25.4358, "lon": 81.8463})
        for m in r["windows"][0]["moon_transits"]:
            self.assertIn("lagna_windows", m)
            for lw in m["lagna_windows"]:
                self.assertGreaterEqual(lw["from"], m["from"])
                self.assertLessEqual(lw["to"], m["to"])

    def test_sensitivity_different_window_different_result(self):
        a = self.run_timing()["windows"][0]["moon_transits"]
        tl2 = hand_timeline(["Venus", "Mars", "Mercury"], T0 + timedelta(days=200), T0 + timedelta(days=320))
        b = timing(PROMISED, HOUSE_SIG, [2, 7, 11], RP_RESULT, tl2, T0 + timedelta(days=200),
                   T0 + timedelta(days=320), AYAN)["windows"][0]["moon_transits"]
        self.assertNotEqual([x["from"] for x in a], [x["from"] for x in b])


class Guards(unittest.TestCase):
    TL = hand_timeline(["Venus", "Mars", "Mercury"], T0, T0 + timedelta(days=10))

    def call(self, promise=PROMISED, s=T0, e=T0 + timedelta(days=10), **kw):
        return timing(promise, HOUSE_SIG, [7], RP_RESULT, self.TL, s, e, AYAN, **kw)

    def test_unpromised_event_has_no_timing(self):
        for v in ("denied", "not_promised"):
            with self.assertRaises(TimingError):
                self.call({"event": "marriage", "verdict": v})
        self.call({"event": "marriage", "verdict": "mixed"})  # mixed is allowed

    def test_bad_window_and_unimplemented_option(self):
        with self.assertRaises(TimingError):
            self.call(s=datetime(2026, 12, 1), e=datetime(2026, 12, 5))
        with self.assertRaises(TimingError):
            self.call(e=T0)
        with self.assertRaises(TimingError):
            self.call(deprioritise_retro=True)


if __name__ == "__main__":
    unittest.main()
