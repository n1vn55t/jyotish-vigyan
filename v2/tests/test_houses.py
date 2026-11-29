import math
import unittest
from datetime import datetime, timezone

import swisseph as swe

from v2.core.ephemeris import EphemerisError, ayanamsha
from v2.core.houses import (HouseError, PlacidusUndefinedError, cusp_house, placidus, whole_sign,
                            whole_sign_house)
from v2.core.time import julian_day

r = math.radians


def utc(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)


def ref_placidus(dt, lat, lon):
    """Independent Placidus: Meeus GMST and mean obliquity, semi-arc fixed-point iteration."""
    jd = julian_day(dt)
    T = (jd - 2451545.0) / 36525
    ramc = (280.46061837 + 360.98564736629 * (jd - 2451545.0) + 0.000387933 * T * T + lon) % 360
    ee = r(23.439291 - 0.0130042 * T)
    tan_phi = math.tan(r(lat))

    def ecl(ra):  # ecliptic longitude of the ecliptic point with right ascension ra
        return math.degrees(math.atan2(math.sin(r(ra)), math.cos(r(ra)) * math.cos(ee))) % 360

    def semi_arc_cusp(k, sign, ra0):  # sign +1: diurnal semi-arc from RAMC; -1: nocturnal from IC
        ra = (ra0 + sign * 30 * k) % 360
        for _ in range(60):
            dec = math.asin(math.sin(ee) * math.sin(r(ecl(ra))))
            ad = math.asin(tan_phi * math.tan(dec))
            arc_deg = math.degrees(math.pi / 2 + sign * ad)
            new = (ra0 + sign * arc_deg * k) % 360
            if abs((new - ra + 180) % 360 - 180) < 1e-10:
                break
            ra = new
        return ecl(ra)

    c = {10: ecl(ramc),
         1: math.degrees(math.atan2(math.cos(r(ramc)), -(math.sin(r(ramc)) * math.cos(ee) + tan_phi * math.sin(ee)))) % 360,
         11: semi_arc_cusp(1 / 3, 1, ramc), 12: semi_arc_cusp(2 / 3, 1, ramc),
         2: semi_arc_cusp(2 / 3, -1, ramc + 180), 3: semi_arc_cusp(1 / 3, -1, ramc + 180)}
    for a, b in ((4, 10), (5, 11), (6, 12), (7, 1), (8, 2), (9, 3)):
        c[a] = (c[b] + 180) % 360
    return [c[i] for i in range(1, 13)]


def arcmin(a, b):
    return abs((a - b + 180) % 360 - 180) * 60


CHARTS = [("1990-01-15 05:00", 25.4358, 81.8463), ("2026-11-28 04:30", 28.6139, 77.2090),
          ("1975-06-01 06:30", 19.076, 72.8777), ("1947-08-15 00:00", 51.5074, -0.1278),
          ("2000-01-01 12:00", -33.8688, 151.2093)]


class PlacidusGolden(unittest.TestCase):
    def test_cusps_within_one_arcmin_of_independent_solver(self):
        for t, lat, lon in CHARTS:
            dt = utc(t)
            got = placidus(dt, lat, lon, "LAHIRI")["cusps"]
            ref = ref_placidus(dt, lat, lon)
            ayan = ayanamsha(dt, "LAHIRI")
            for i in range(12):
                with self.subTest(t=t, cusp=i + 1):
                    self.assertLess(arcmin(got[i], (ref[i] - ayan) % 360), 1.0, (got[i], ref[i] - ayan))


class Behaviour(unittest.TestCase):
    dt = utc("1990-01-15 05:00")

    def test_kp_ayanamsha_applied_to_cusps_not_ramc(self):
        lah = placidus(self.dt, 25.4358, 81.8463, "LAHIRI")
        kp = placidus(self.dt, 25.4358, 81.8463, "KRISHNAMURTI")
        d = (ayanamsha(self.dt, "LAHIRI") - ayanamsha(self.dt, "KRISHNAMURTI")) * 60
        for a, b in zip(lah["cusps"], kp["cusps"]):
            self.assertAlmostEqual(arcmin(a, b), d, delta=0.05)

    def test_cusps_ascending_and_opposite(self):
        c = placidus(self.dt, 25.4358, 81.8463)["cusps"]
        for i in range(6):
            self.assertAlmostEqual(arcmin(c[i], (c[i + 6] + 180) % 360), 0, places=6)
        self.assertEqual(sorted(cusp_house(x + 0.001, c) for x in c), list(range(1, 13)))

    def test_polar_error_not_fallback(self):
        with self.assertRaises(PlacidusUndefinedError):
            placidus(self.dt, 70.0, 25.0)

    def test_input_errors(self):
        with self.assertRaises(EphemerisError):
            placidus(self.dt, 25, 81, "FAGAN")
        with self.assertRaises(HouseError):
            placidus(datetime(1990, 1, 15, 5), 25, 81)
        with self.assertRaises(HouseError):
            placidus(self.dt, 95, 81)

    def test_cusp_house_wraps_360(self):
        cusps = [350 + 30 * i - (360 if 350 + 30 * i >= 360 else 0) for i in range(12)]
        self.assertEqual(cusp_house(355, cusps), 1)
        self.assertEqual(cusp_house(5, cusps), 1)
        self.assertEqual(cusp_house(20, cusps), 2)
        self.assertEqual(cusp_house(349.9, cusps), 12)

    def test_whole_sign(self):
        self.assertEqual(whole_sign(338.07), [12, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11])
        self.assertEqual(whole_sign_house(5.0, 338.07), 2)
        self.assertEqual(whole_sign_house(337.9, 338.07), 1)
        self.assertEqual(whole_sign_house(300.0, 338.07), 12)
        self.assertEqual(whole_sign_house(280.0, 338.07), 11)

    def test_sensitivity(self):
        a = placidus(self.dt, 25.4358, 81.8463)["ascendant"]
        b = placidus(utc("1990-01-15 07:00"), 25.4358, 81.8463)["ascendant"]
        self.assertGreater(arcmin(a, b), 600)


if __name__ == "__main__":
    unittest.main()
