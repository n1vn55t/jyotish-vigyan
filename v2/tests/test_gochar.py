import unittest
from datetime import datetime, timedelta, timezone

from v2.core import ephemeris
from v2.systems.parashari.gochar import (GocharError, chandra_gochar, chandra_gochar_timeline, evaluate,
                                         moon_sign_interval)

ALL = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
UTC = timezone.utc


def signs(**kw):
    base = {p: 1 for p in ALL}  # everyone in the natal sign unless moved; natal Moon sign is 1 (Aries) below
    base.update(kw)
    return base


class Houses(unittest.TestCase):
    """Natal Moon in Aries (1). Transit Moon sign n is the n-th house. Hand-written expectations."""

    def test_favourable_and_unfavourable_houses(self):
        for sign, want in {1: True, 2: False, 3: True, 4: False, 5: False, 6: True, 7: True, 8: False,
                           9: False, 10: True, 11: True, 12: False}.items():
            r = evaluate(1, signs(Moon=sign))
            self.assertEqual(r["favourable_house"], want, sign)
            self.assertEqual(r["moon_house"], sign)

    def test_house_counted_from_natal_moon_not_from_aries(self):
        r = evaluate(5, signs(Moon=7))  # natal Leo, transit Libra = 3rd
        self.assertEqual(r["moon_house"], 3)
        self.assertTrue(r["favourable_house"])
        self.assertEqual(evaluate(12, signs(Moon=1))["moon_house"], 2)  # wrap


class Vedha(unittest.TestCase):
    def test_each_pair(self):
        for h, v in {1: 5, 3: 9, 6: 12, 7: 2, 10: 4, 11: 8}.items():
            # every other graha is moved off the vedha house so the unobstructed case is clean
            far = {p: ((h + 2) % 12) + 1 for p in ALL}
            far["Moon"] = h
            far = {p: s if s != v else (v % 12) + 1 for p, s in far.items()}
            self.assertEqual(evaluate(1, far)["result"], "favourable", h)
            blocked = dict(far, Jupiter=v)
            r = evaluate(1, blocked)
            self.assertEqual(r["result"], "favourable_cancelled_by_vedha", h)
            self.assertEqual(r["vedha"], {"house": v, "blocked_by": ["Jupiter"], "cancelled": True})

    def test_mercury_does_not_cause_vedha(self):
        far = {p: 12 for p in ALL}
        far.update(Moon=3, Mercury=9)  # house 3 favourable, vedha house 9 holds only Mercury
        self.assertEqual(evaluate(1, far)["result"], "favourable")
        self.assertEqual(evaluate(1, dict(far, Mars=9))["result"], "favourable_cancelled_by_vedha")

    def test_nodes_can_cause_vedha(self):
        far = {p: 12 for p in ALL}
        far.update(Moon=3, Rahu=9)
        self.assertEqual(evaluate(1, far)["result"], "favourable_cancelled_by_vedha")

    def test_vedha_not_checked_for_unfavourable_house(self):
        self.assertIsNone(evaluate(1, signs(Moon=2))["vedha"])


class Chandrashtama(unittest.TestCase):
    def test_eighth_house(self):
        r = evaluate(1, signs(Moon=8))
        self.assertTrue(r["chandrashtama"])
        self.assertEqual(r["result"], "chandrashtama")
        self.assertFalse(evaluate(1, signs(Moon=7))["chandrashtama"])

    def test_softening_is_an_explicit_error_until_decided(self):
        with self.assertRaises(GocharError):
            evaluate(1, signs(Moon=8), krishna_softening=True)


class Intervals(unittest.TestCase):
    T = datetime(2026, 11, 28, 4, 30, tzinfo=UTC)

    def test_ingress_and_egress_are_exact(self):
        iv = moon_sign_interval(self.T)
        eps = timedelta(seconds=2)
        sign_at = lambda t: int(ephemeris.longitude(t, "Moon", "LAHIRI") // 30) + 1
        self.assertEqual(sign_at(iv["from"] - eps), (iv["sign"] - 2) % 12 + 1)
        self.assertEqual(sign_at(iv["from"] + eps), iv["sign"])
        self.assertEqual(sign_at(iv["to"] - eps), iv["sign"])
        self.assertEqual(sign_at(iv["to"] + eps), iv["sign"] % 12 + 1)
        self.assertTrue(timedelta(days=1.9) < iv["to"] - iv["from"] < timedelta(days=2.8))  # Moon: about 2.25 d

    def test_instant_inside_its_own_interval(self):
        iv = moon_sign_interval(self.T)
        self.assertTrue(iv["from"] <= self.T < iv["to"])


class Live(unittest.TestCase):
    T = datetime(2026, 11, 28, 4, 30, tzinfo=UTC)

    def test_house_follows_the_real_moon(self):
        natal_lon = 130.0  # natal Leo (test input)
        r = chandra_gochar(natal_lon, self.T)
        moon_sign = int(ephemeris.longitude(self.T, "Moon", "LAHIRI") // 30) + 1
        self.assertEqual(r["moon_house"], (moon_sign - 5) % 12 + 1)
        self.assertEqual(r["ayanamsha"], "LAHIRI")
        self.assertEqual(len(r["transits"]), 9)
        self.assertLessEqual(r["moon_in_sign_from"], self.T)
        self.assertGreater(r["moon_in_sign_to"], self.T)

    def test_sensitivity_to_natal_moon_and_time(self):
        a = chandra_gochar(130.0, self.T)["moon_house"]
        b = chandra_gochar(250.0, self.T)["moon_house"]
        c = chandra_gochar(130.0, self.T + timedelta(days=5))["moon_house"]
        self.assertTrue(len({a, b}) == 2 and a != c)

    def test_timeline_tiles_the_span_and_cycles_all_houses(self):
        t0, t1 = self.T, self.T + timedelta(days=28)
        tl = chandra_gochar_timeline(130.0, t0, t1)
        self.assertEqual(tl[0]["from"], t0)
        self.assertEqual(tl[-1]["to"], t1)
        for a, b in zip(tl, tl[1:]):
            self.assertLess(abs(b["from"] - a["to"]), timedelta(seconds=2))
        self.assertEqual({i["house"] for i in tl}, set(range(1, 13)))  # one sidereal month visits every house
        self.assertEqual(sum(i["chandrashtama"] for i in tl), 1)

    def test_errors(self):
        with self.assertRaises(GocharError):
            chandra_gochar(130.0, datetime(2026, 11, 28))
        with self.assertRaises(GocharError):
            chandra_gochar_timeline(130.0, self.T, self.T)


if __name__ == "__main__":
    unittest.main()
