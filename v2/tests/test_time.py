"""M0 acceptance (docs/02-architecture.md): sunrise within 1 minute for 5 cities, Hindu weekday, tz handling."""
import math
import unittest
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from v2.core.time import (AmbiguousTimeError, NonexistentTimeError, PolarError, from_julian_day, julian_day,
                          sunrise_sunset, to_utc, vaar)
from v2.rules import load_rule


def _sun_alt(jd, lat, lon):
    """Sun centre altitude (deg): Meeus ch.25 low-precision position + GMST. Independent of Swiss Ephemeris."""
    T = (jd - 2451545.0) / 36525.0
    L0 = (280.46646 + 36000.76983 * T + 0.0003032 * T * T) % 360
    M = math.radians((357.52911 + 35999.05029 * T - 0.0001537 * T * T) % 360)
    C = ((1.914602 - 0.004817 * T) * math.sin(M) + 0.019993 * math.sin(2 * M) + 0.000289 * math.sin(3 * M))
    omega = math.radians(125.04 - 1934.136 * T)
    lam = math.radians(L0 + C - 0.00569 - 0.00478 * math.sin(omega))
    eps = math.radians(23.439291 - 0.0130042 * T + 0.00256 * math.cos(omega))
    ra = math.atan2(math.cos(eps) * math.sin(lam), math.cos(lam))
    dec = math.asin(math.sin(eps) * math.sin(lam))
    gmst = (280.46061837 + 360.98564736629 * (jd - 2451545.0) + 0.000387933 * T * T) % 360
    ha = math.radians(gmst + lon) - ra
    return math.degrees(math.asin(math.sin(math.radians(lat)) * math.sin(dec)
                                  + math.cos(math.radians(lat)) * math.cos(dec) * math.cos(ha)))


def reference_sunrise_sunset(d, lat, lon):
    """Reference: bisect for the instants the Sun's centre crosses -0.833 deg (upper limb + refraction).
    Scans the UTC calendar date `d` (+/- half a day margin) and returns (sunrise, sunset) as UTC datetimes."""
    jd0 = julian_day(datetime(d.year, d.month, d.day, tzinfo=timezone.utc))
    out = {}
    step = 1 / 144  # 10 minutes
    t = jd0 - 0.5
    while t < jd0 + 1.5 and len(out) < 2:
        a0, a1 = _sun_alt(t, lat, lon) + 0.833, _sun_alt(t + step, lat, lon) + 0.833
        if a0 * a1 < 0:
            kind = "rise" if a1 > a0 else "set"
            lo, hi = t, t + step
            for _ in range(40):
                mid = (lo + hi) / 2
                if (_sun_alt(mid, lat, lon) + 0.833) * a0 > 0:
                    lo = mid
                else:
                    hi = mid
            if kind not in out and jd0 <= lo < jd0 + 1:
                out[kind] = from_julian_day(lo)
        t += step
    return out["rise"], out["set"]


CITIES = [  # name, lat, lon, tz, UTC calendar date of the event
    ("Prayagraj", 25.4358, 81.8463, "Asia/Kolkata", date(2026, 3, 21)),
    ("Mumbai", 19.0760, 72.8777, "Asia/Kolkata", date(2026, 6, 21)),
    ("Delhi", 28.6139, 77.2090, "Asia/Kolkata", date(2026, 12, 21)),
    ("London", 51.5072, -0.1276, "Europe/London", date(2026, 9, 23)),
    ("Sydney", -33.8688, 151.2093, "Australia/Sydney", date(2026, 1, 15)),
]


class SunriseAccuracy(unittest.TestCase):
    def test_five_cities_within_one_minute_of_reference(self):
        for name, lat, lon, tz, d in CITIES:
            ref_rise, ref_set = reference_sunrise_sunset(d, lat, lon)
            if ref_set < ref_rise:  # east of the date line zones: sunrise is late on the UTC date, its sunset is next day
                ref_set = reference_sunrise_sunset(d + timedelta(days=1), lat, lon)[1]
            probe = ref_rise + timedelta(hours=1)  # an instant just after that sunrise
            got = sunrise_sunset(probe, lat, lon)
            self.assertLess(abs((got["sunrise"] - ref_rise).total_seconds()), 60, f"{name} sunrise")
            self.assertLess(abs((got["sunset"] - ref_set).total_seconds()), 60, f"{name} sunset")

    def test_result_reports_ephemeris_mode(self):
        self.assertEqual(sunrise_sunset(datetime(2026, 3, 21, 6, tzinfo=timezone.utc), 25.4, 81.8)["ephemeris"], "moshier")

    def test_polar_night_raises_instead_of_guessing(self):
        with self.assertRaises(PolarError):
            sunrise_sunset(datetime(2026, 12, 21, 12, tzinfo=timezone.utc), 78.2, 15.6)  # Svalbard


class HinduWeekday(unittest.TestCase):
    PRAYAGRAJ = (25.4358, 81.8463, "Asia/Kolkata")

    def test_before_sunrise_belongs_to_previous_day(self):
        # Tuesday 2026-03-17 04:00 IST: sunrise ~06:15, so still Monday -> Moon
        t = to_utc(date(2026, 3, 17), time(4, 0), "Asia/Kolkata")
        v = vaar(t, *self.PRAYAGRAJ)
        self.assertEqual((v["weekday"], v["lord"]), (0, "Moon"))

    def test_after_sunrise_is_new_day(self):
        t = to_utc(date(2026, 3, 17), time(8, 0), "Asia/Kolkata")
        v = vaar(t, *self.PRAYAGRAJ)
        self.assertEqual((v["weekday"], v["lord"]), (1, "Mars"))

    def test_exactly_at_sunrise_starts_new_day(self):
        t0 = to_utc(date(2026, 3, 17), time(8, 0), "Asia/Kolkata")
        rise = sunrise_sunset(t0, *self.PRAYAGRAJ[:2])["sunrise"]
        self.assertEqual(vaar(rise, *self.PRAYAGRAJ)["lord"], "Mars")
        self.assertEqual(vaar(rise - timedelta(seconds=2), *self.PRAYAGRAJ)["lord"], "Moon")

    def test_day_runs_sunrise_to_next_sunrise(self):
        t = to_utc(date(2026, 3, 17), time(8, 0), "Asia/Kolkata")
        s = sunrise_sunset(t, *self.PRAYAGRAJ[:2])
        self.assertLessEqual(s["sunrise"], t)
        self.assertLess(t, s["sunset"])
        self.assertLess(s["sunset"], s["next_sunrise"])
        self.assertAlmostEqual((s["next_sunrise"] - s["sunrise"]).total_seconds() / 3600, 24, delta=0.1)

    def test_every_weekday_maps_to_its_lord(self):
        lords = load_rule("weekday_lords")["data"]
        self.assertEqual([lords[i] for i in range(7)], ["Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Sun"])


class TimeConversion(unittest.TestCase):
    def test_historical_india_offset_not_fixed_530(self):
        # India used +6:30 summer time in 1942-45 (war time); a fixed +5:30 would be an hour off.
        t = to_utc(date(1943, 6, 1), time(12, 0), "Asia/Kolkata")
        self.assertEqual(t, datetime(1943, 6, 1, 5, 30, tzinfo=timezone.utc))  # 12:00 at +6:30
        t2 = to_utc(date(1990, 1, 15), time(10, 30), "Asia/Kolkata")
        self.assertEqual(t2, datetime(1990, 1, 15, 5, 0, tzinfo=timezone.utc))

    def test_nonexistent_wall_time_raises(self):
        with self.assertRaises(NonexistentTimeError):
            to_utc(date(2026, 3, 29), time(1, 30), "Europe/London")  # clocks 01:00 -> 02:00

    def test_ambiguous_wall_time_requires_fold(self):
        with self.assertRaises(AmbiguousTimeError):
            to_utc(date(2026, 10, 25), time(1, 30), "Europe/London")
        first = to_utc(date(2026, 10, 25), time(1, 30), "Europe/London", fold=0)
        second = to_utc(date(2026, 10, 25), time(1, 30), "Europe/London", fold=1)
        self.assertEqual(second - first, timedelta(hours=1))

    def test_julian_day_of_j2000(self):
        self.assertAlmostEqual(julian_day(datetime(2000, 1, 1, 12, tzinfo=timezone.utc)), 2451545.0, places=6)


class RuleFiles(unittest.TestCase):
    def test_rule_file_without_provenance_is_refused(self):
        from v2.rules import load_rule as lr
        import tempfile, pathlib, v2.rules as r
        with tempfile.TemporaryDirectory() as d:
            (pathlib.Path(d) / "x.yaml").write_text("rule_id: x\ndata: {}\n")
            orig = r.Path
            r.Path = lambda *_: pathlib.Path(d) / "__init__.py"  # make loader read from temp dir
            try:
                with self.assertRaises(ValueError):
                    lr("x")
            finally:
                r.Path = orig


if __name__ == "__main__":
    unittest.main()
