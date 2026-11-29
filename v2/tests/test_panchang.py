import json
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from v2.core import ephemeris
from v2.systems.parashari.panchang import _karana_name, _tithi, panchang

REF = json.loads((Path(__file__).parent / "horizons_reference.json").read_text())
PLACE = (25.4358, 81.8463, "Asia/Kolkata")


def utc(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)


class HorizonsGolden(unittest.TestCase):
    """Tithi, yoga, nakshatra from JPL Horizons Sun/Moon longitudes (independent of Swiss Ephemeris)."""

    def test_limbs_match_horizons(self):
        for t, b in REF.items():
            sun, moon = b["Sun"][0], b["Moon"][0]
            ayan = ephemeris.ayanamsha(utc(t), "LAHIRI")
            want_tithi = int(((moon - sun) % 360) // 12) + 1
            want_yoga = int((((moon - ayan) + (sun - ayan)) % 360) * 27 // 360) + 1
            want_nak = int(((moon - ayan) % 360) * 27 // 360) + 1
            p = panchang(utc(t), *PLACE)
            with self.subTest(t=t):
                self.assertEqual(p["tithi"]["number"], want_tithi)
                self.assertEqual(p["yoga"]["number"], want_yoga)
                self.assertEqual(p["nakshatra"]["index"], want_nak)


class NamesAndKarana(unittest.TestCase):
    def test_karana_cycle(self):
        names = [_karana_name(k) for k in range(1, 61)]
        self.assertEqual(names[0], "Kimstughna")
        self.assertEqual(names[1:8], ["Bava", "Balava", "Kaulava", "Taitila", "Gara", "Vanija", "Vishti"])
        self.assertEqual(names[8], "Bava")
        self.assertEqual(names[56], "Vishti")  # the 57th is the last Vishti (bhadra) of the month
        self.assertEqual(names[57:], ["Shakuni", "Chatushpada", "Naga"])
        self.assertEqual(names.count("Vishti"), 8)

    def test_tithi_names_and_paksha(self):
        self.assertEqual(_tithi(0.0)["name"], "Pratipada")
        self.assertEqual(_tithi(179.9)["name"], "Purnima")
        self.assertEqual(_tithi(179.9)["paksha"], "shukla")
        self.assertEqual(_tithi(180.0)["name"], "Pratipada")
        self.assertEqual(_tithi(180.0)["paksha"], "krishna")
        self.assertEqual(_tithi(359.9)["name"], "Amavasya")


class EndTimes(unittest.TestCase):
    def test_end_time_is_the_boundary(self):
        for t in ("1990-01-15 05:00", "2026-11-28 04:30", "1947-08-15 00:00"):
            dt = utc(t)
            p = panchang(dt, *PLACE)
            eps = timedelta(seconds=2)
            for limb, unit_key in (("tithi", "number"), ("nakshatra", "index"), ("yoga", "number")):
                end = p[limb]["ends"]
                self.assertGreater(end, dt)
                self.assertLess(end - dt, timedelta(days=1.2))
                before, after = panchang(end - eps, *PLACE), panchang(end + eps, *PLACE)
                with self.subTest(t=t, limb=limb):
                    self.assertEqual(before[limb][unit_key], p[limb][unit_key])
                    self.assertNotEqual(after[limb][unit_key], p[limb][unit_key])
            kend = p["karana"]["ends"]
            self.assertEqual(panchang(kend - eps, *PLACE)["karana"]["number"], p["karana"]["number"])
            self.assertNotEqual(panchang(kend + eps, *PLACE)["karana"]["number"], p["karana"]["number"])

    def test_karana_ends_no_later_than_tithi(self):
        p = panchang(utc("1990-01-15 05:00"), *PLACE)
        self.assertLessEqual(p["karana"]["ends"], p["tithi"]["ends"])


class Vara(unittest.TestCase):
    def test_before_sunrise_belongs_to_previous_day(self):
        # 2026-11-30 is a Monday; 02:00 IST that day is before sunrise, so the Hindu day is still Sunday.
        self.assertEqual(panchang(utc("2026-11-29 20:30"), *PLACE)["vara"]["lord"], "Sun")
        self.assertEqual(panchang(utc("2026-11-30 06:30"), *PLACE)["vara"]["lord"], "Moon")

    def test_sensitivity_and_provenance(self):
        a, b = panchang(utc("1990-01-15 05:00"), *PLACE), panchang(utc("1990-01-17 05:00"), *PLACE)
        self.assertNotEqual(a["tithi"]["number"], b["tithi"]["number"])
        self.assertEqual(a["rule"][2], "Agreed")
        self.assertEqual(a["ephemeris"], "moshier")


if __name__ == "__main__":
    unittest.main()
