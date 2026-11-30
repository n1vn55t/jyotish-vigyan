import unittest

from v2.systems.kp.coordinates import kp_coordinate
from v2.systems.kp.nadi import nadi_promise, scripts
from unittest.mock import patch

from v2.systems.kp.promise import _R, NotApprovedError

CUSPS = [30.0 * i for i in range(12)]  # house n = sign n, owner = lord of sign n (test data)
LON = {"Sun": 100.0, "Moon": 10.0, "Mars": 205.0, "Mercury": 70.0, "Jupiter": 255.0, "Venus": 300.0,
       "Saturn": 330.0, "Rahu": 160.0, "Ketu": 340.0}


class Scripts(unittest.TestCase):
    def test_hand_worked_script(self):
        s = scripts(LON, CUSPS)["Moon"]
        # Moon at 10: Ashwini (star Ketu), sub Saturn (worked in test_kp_ruling_planets).
        self.assertEqual((s["star_lord"], s["sub_lord"]), ("Ketu", "Saturn"))
        self.assertEqual(s["P"], [1, 4])          # Moon in 1, owns Cancer = 4
        self.assertEqual(s["NL"], [12])           # Ketu in Pisces = 12, owns nothing
        self.assertEqual(s["SL"], [10, 11, 12])   # Saturn in 12, owns Capricorn 10 and Aquarius 11


class Promise(unittest.TestCase):
    def verdict_for(self, cusp7):
        cusps = list(CUSPS)
        cusps[6] = cusp7
        return nadi_promise("marriage", LON, cusps)

    def test_not_indicated_overrides_sub_lord(self):
        # find a cusp-7 position whose CSL's star lord signifies none of 2, 7, 11
        for k in range(180, 210):
            r = self.verdict_for(float(k) + 0.5)
            if not r["nl_indicates"]:
                self.assertEqual(r["verdict"], "not_promised")
                self.assertEqual(r["reason"], "star_lord_does_not_indicate")
                return
        self.skipTest("no non-indicating position in range")

    def test_verdict_follows_sub_lord_when_indicated(self):
        seen = set()
        for k in range(0, 360, 2):
            r = self.verdict_for(float(k) + 0.3)
            csl = kp_coordinate(float(k) + 0.3)["sub_lord"]
            self.assertEqual(r["csl"], csl)
            if r["nl_indicates"]:
                sl = set(r["script"]["SL"])
                g, n = sl & {2, 7, 11}, sl & {1, 6, 10}
                want = "promised" if g and not n else "denied" if n and not g else "mixed" if g and n else "not_promised"
                self.assertEqual(r["verdict"], want)
                seen.add(r["verdict"])
        self.assertTrue(seen)

    def test_event_with_neither_flag_refused(self):
        with patch.dict(_R["data"]["foreign_travel"], {"served": False}):
            with self.assertRaises(NotApprovedError):
                nadi_promise("foreign_travel", LON, CUSPS)
        self.assertTrue(nadi_promise("foreign_travel", LON, CUSPS)["verdict"])  # served (provisional) by default

    def test_no_scores(self):
        r = nadi_promise("job", LON, CUSPS)
        self.assertFalse(any(k in r for k in ("score", "percent", "probability")))


if __name__ == "__main__":
    unittest.main()
