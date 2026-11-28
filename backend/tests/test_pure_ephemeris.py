import unittest
from datetime import date, time

from pure_ephemeris import (
    _J2000,
    _moon_tropical_longitude,
    calculate_chart,
    julian_day,
    nutation,
)


class PureEphemerisTests(unittest.TestCase):
    def test_j2000_julian_day_and_lahiri_reference(self) -> None:
        chart = calculate_chart(
            date(2000, 1, 1),
            time(12),
            0,
            0,
            utc_offset_hours=0,
        )
        self.assertEqual(chart["julian_day"], 2451545.0)
        self.assertEqual(chart["julian_centuries"], 0.0)
        self.assertEqual(chart["ayanamsha"], 23.857092)
        self.assertAlmostEqual(chart["tropical_longitudes"]["Sun"], 280.368920, places=5)
        self.assertEqual(
            set(chart["sidereal_longitudes"]),
            {"Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"},
        )
        self.assertAlmostEqual(chart["sidereal_longitudes"]["Sun"], 256.515697, places=5)
        self.assertAlmostEqual(chart["sidereal_longitudes"]["Moon"], 199.470553, places=5)
        self.assertAlmostEqual(chart["sidereal_longitudes"]["Rahu"], 101.187389, places=5)
        self.assertAlmostEqual(chart["sidereal_longitudes"]["Ketu"], 281.187389, places=5)
        self.assertAlmostEqual(chart["nutation_longitude"], -0.0038691, places=6)
        self.assertAlmostEqual(chart["obliquity"], 23.437688, places=6)

    def test_meeus_lunar_longitude_example(self) -> None:
        # Meeus' 1992-04-12 worked example is 133.162655 degrees.
        centuries = (2448724.5 - _J2000) / 36525.0
        self.assertAlmostEqual(
            _moon_tropical_longitude(centuries),
            133.162655,
            delta=0.01,
        )

    def test_jpl_horizons_lunar_boundary_reference(self) -> None:
        # JPL Horizons DE441 geocentric apparent ecliptic longitudes, in UTC.
        references = (
            (date(1990, 12, 26), time(15, 30), 23.7374322),
            (date(1990, 3, 11), time(17), 173.7338755),
            (date(1990, 11, 5), time(19), 83.7619441),
            (date(1990, 5, 10), time(12), 237.0640800),
        )
        for birth_date, birth_time, reference_longitude in references:
            with self.subTest(birth_date=birth_date):
                chart = calculate_chart(
                    birth_date,
                    birth_time,
                    0,
                    0,
                    utc_offset_hours=0,
                )
                self.assertAlmostEqual(
                    chart["tropical_longitudes"]["Moon"],
                    reference_longitude,
                    delta=0.01,
                )

    def test_moon_longitude_at_rashi_and_nakshatra_boundaries(self) -> None:
        cases = (
            (date(1990, 12, 26), time(15, 30), 0.002137),
            (date(1990, 3, 11), time(17), 150.010116),
            (date(1990, 11, 5), time(19), 60.029727),
            (date(1990, 5, 10), time(12), 213.338759),
        )
        for birth_date, birth_time, expected_longitude in cases:
            with self.subTest(birth_date=birth_date):
                chart = calculate_chart(
                    birth_date,
                    birth_time,
                    0,
                    0,
                    utc_offset_hours=0,
                )
                longitude = chart["sidereal_longitudes"]["Moon"]
                rashi_cusp = round(longitude / 30.0) * 30.0 % 360.0
                nakshatra_span = 360.0 / 27.0
                nakshatra_cusp = round(longitude / nakshatra_span) * nakshatra_span
                self.assertLess(
                    min(
                        abs((longitude - rashi_cusp + 180.0) % 360.0 - 180.0),
                        abs((longitude - nakshatra_cusp + 180.0) % 360.0 - 180.0),
                    ),
                    0.2,
                )
                self.assertAlmostEqual(longitude, expected_longitude, places=5)

    def test_lagna_boundaries_in_historical_iana_timezones(self) -> None:
        cases = (
            (
                "Asia/Kolkata",
                date(1880, 1, 1),
                time(22, 11),
                22.5726,
                88.3639,
                150.013401,
                5.352778,
            ),
            (
                "America/New_York",
                date(1880, 1, 1),
                time(1, 11),
                40.7128,
                -74.0060,
                180.007707,
                -4.933889,
            ),
            (
                "Europe/London",
                date(1880, 1, 1),
                time(16, 54),
                51.5074,
                -0.1278,
                90.029892,
                0.0,
            ),
        )
        for (
            zone,
            birth_date,
            birth_time,
            latitude,
            longitude,
            expected,
            expected_offset,
        ) in cases:
            with self.subTest(timezone=zone):
                chart = calculate_chart(
                    birth_date,
                    birth_time,
                    latitude,
                    longitude,
                    timezone_name=zone,
                )
                cusp = round(chart["ascendant"] / 30.0) * 30.0 % 360.0
                self.assertLess(
                    abs((chart["ascendant"] - cusp + 180.0) % 360.0 - 180.0),
                    0.2,
                )
                self.assertAlmostEqual(chart["ascendant"], expected, places=5)
                self.assertAlmostEqual(
                    chart["utc_offset_hours"],
                    expected_offset,
                    places=6,
                )

    def test_local_offset_converts_birth_time_to_the_same_julian_day(self) -> None:
        chart = calculate_chart(
            date(2000, 1, 1),
            time(17, 30),
            0,
            0,
            utc_offset_hours=5.5,
        )
        self.assertEqual(chart["julian_day"], 2451545.0)

    def test_julian_day_requires_an_aware_datetime(self) -> None:
        from datetime import datetime

        with self.assertRaises(ValueError):
            julian_day(datetime(2000, 1, 1, 12))

    def test_iana_timezone_uses_historical_offset_and_rejects_dst_gaps(self) -> None:
        from pure_ephemeris import calculate_chart

        chart = calculate_chart(
            date(2000, 1, 1),
            time(17, 45),
            27.7172,
            85.3240,
            timezone_name="Asia/Kathmandu",
        )
        self.assertEqual(chart["julian_day"], 2451545.0)
        self.assertEqual(chart["utc_offset_hours"], 5.75)
        self.assertAlmostEqual(chart["true_ayanamsha"], 23.853223, places=6)
        self.assertEqual(len(nutation(chart["julian_day"])), 2)

        with self.assertRaisesRegex(ValueError, "does not exist"):
            calculate_chart(
                date(2024, 3, 10),
                time(2, 30),
                40.7128,
                -74.0060,
                timezone_name="America/New_York",
            )

    def test_sunrise_to_sunrise_vaar_and_sunset_helper(self) -> None:
        from datetime import datetime, timezone as dt_tz
        from pure_ephemeris import compute_local_sunrise_sunset

        # Wednesday 2026-11-25 in New Delhi (~06:51 IST sunrise, ~17:24 IST sunset)
        pre_sunrise = calculate_chart(
            date(2026, 11, 25),
            time(5, 30),
            28.6139,
            77.2090,
            timezone_name="Asia/Kolkata",
        )
        post_sunrise = calculate_chart(
            date(2026, 11, 25),
            time(8, 0),
            28.6139,
            77.2090,
            timezone_name="Asia/Kolkata",
        )
        self.assertEqual(pre_sunrise["vaar_basis"], "local_sunrise")
        self.assertEqual(pre_sunrise["panchang"]["weekday"], 1)  # Still Tuesday before sunrise
        self.assertEqual(post_sunrise["panchang"]["weekday"], 2)  # Wednesday after sunrise
        self.assertIsNotNone(post_sunrise["sunrise_utc"])
        self.assertIsNotNone(post_sunrise["sunset_utc"])

        solar = compute_local_sunrise_sunset(
            datetime(2026, 11, 25, 10, 0, tzinfo=dt_tz.utc),
            28.6139,
            77.2090,
        )
        self.assertEqual(solar["engine"], "pyswisseph")
        self.assertTrue(solar["sunrise_utc"] < solar["sunset_utc"] < solar["next_sunrise_utc"])


if __name__ == "__main__":
    unittest.main()


class SwissEphemerisAgreementTests(unittest.TestCase):
    """Regression: positions must track Swiss Ephemeris across birth eras (precession bug gave 8'-150' errors)."""

    def test_planets_match_swiss_ephemeris_within_arcminute(self) -> None:
        swe = __import__("pytest").importorskip("swisseph")
        from pure_ephemeris import planetary_longitudes

        swe.set_sid_mode(swe.SIDM_LAHIRI)
        bodies = {"Sun": 0, "Moon": 1, "Mercury": 2, "Venus": 3, "Mars": 4, "Jupiter": 5, "Saturn": 6}
        for year in (1900, 1930, 1960, 1990, 2025):
            jd = swe.julday(year, 6, 1, 12.0)
            sidereal = planetary_longitudes(jd)[1]
            for name, body in bodies.items():
                expected = swe.calc_ut(jd, body, swe.FLG_SIDEREAL | swe.FLG_MOSEPH)[0][0]
                diff = abs((sidereal[name] - expected + 180.0) % 360.0 - 180.0) * 60.0
                self.assertLess(diff, 1.0, f"{name} {year}: {diff:.2f} arcmin")
