import unittest
from datetime import date, datetime, timezone

from dasha_engine import (
    DASHA_YEAR_DAYS,
    MAHADASHA_YEARS,
    NAKSHATRA_LORDS,
    build_vimshottari_timeline,
)


class VimshottariTests(unittest.TestCase):
    def test_birth_balance_at_nakshatra_boundaries_and_pushya(self) -> None:
        birth = datetime(2000, 1, 1, 12, tzinfo=timezone.utc)
        at_aries_zero = build_vimshottari_timeline(0.0, birth, date(2000, 1, 1))
        self.assertEqual(at_aries_zero["birth_nakshatra"]["lord"], "Ketu")
        self.assertAlmostEqual(at_aries_zero["birth_nakshatra"]["balance_years"], 7.0)

        one_second_before_13_20 = 13 + 19 / 60 + 59 / 3600
        near_boundary = build_vimshottari_timeline(
            one_second_before_13_20,
            birth,
            date(2000, 1, 1),
        )
        self.assertLess(near_boundary["birth_nakshatra"]["balance_years"], 0.0002)

        pushya_longitude = 90 + 14 + 27 / 60 + 15 / 3600
        pushya = build_vimshottari_timeline(
            pushya_longitude,
            birth,
            date(2000, 1, 1),
        )
        self.assertEqual(pushya["birth_nakshatra"]["name"], "Pushya")
        self.assertEqual(pushya["birth_nakshatra"]["lord"], "Saturn")
        self.assertAlmostEqual(
            pushya["birth_nakshatra"]["balance_years"],
            19
            * (
                1 - (pushya_longitude - (90 + (360 / 27) / 4)) / (360 / 27)
            ),
            places=10,
        )

    def test_mahadasha_antardasha_duration_invariant(self) -> None:
        result = build_vimshottari_timeline(
            199.470504,
            datetime(2000, 1, 1, 12, tzinfo=timezone.utc),
            date(2026, 1, 1),
        )
        self.assertEqual(result["year_length_days"], DASHA_YEAR_DAYS)
        self.assertEqual(len(result["mahadashas"]), 9)
        for mahadasha in result["mahadashas"]:
            self.assertAlmostEqual(
                sum(item["duration_years"] for item in mahadasha["antardashas"]),
                mahadasha["duration_years"],
                places=10,
            )
            self.assertAlmostEqual(
                sum(item["duration_days"] for item in mahadasha["antardashas"]),
                MAHADASHA_YEARS[mahadasha["lord"]] * DASHA_YEAR_DAYS,
                places=7,
            )

    def test_birth_and_modern_active_periods_resolve(self) -> None:
        birth = datetime(2000, 1, 1, 12, tzinfo=timezone.utc)
        at_birth = build_vimshottari_timeline(199.470504, birth, date(2000, 1, 1))
        modern = build_vimshottari_timeline(199.470504, birth, date(2026, 1, 1))
        for result in (at_birth, modern):
            active = result["active_period"]
            self.assertIn(active["mahadasha"]["lord"], NAKSHATRA_LORDS)
            self.assertIn(active["antardasha"]["lord"], NAKSHATRA_LORDS)
            self.assertIn(active["pratyantardasha"]["lord"], NAKSHATRA_LORDS)
            self.assertLessEqual(active["mahadasha"]["progress"], 1.0)
            self.assertGreaterEqual(active["mahadasha"]["progress"], 0.0)
            self.assertIn(active["sukshma_dasha"]["lord"], NAKSHATRA_LORDS)
            active_praty = next(
                item for item in result["mahadashas"]
                if item["lord"] == active["mahadasha"]["lord"]
            )
            active_antar = next(
                item for item in active_praty["antardashas"]
                if item["lord"] == active["antardasha"]["lord"]
            )
            self.assertEqual(len(active_antar["pratyantardashas"]), 9)
            active_pratyperiod = next(
                item for item in active_antar["pratyantardashas"]
                if item["lord"] == active["pratyantardasha"]["lord"]
            )
            self.assertEqual(len(active_pratyperiod["sukshma_dashas"]), 9)
            self.assertAlmostEqual(
                sum(item["duration_years"] for item in active_pratyperiod["sukshma_dashas"]),
                active_pratyperiod["duration_years"],
                places=10,
            )
        self.assertEqual(
            (
                at_birth["active_period"]["mahadasha"]["lord"],
                at_birth["active_period"]["antardasha"]["lord"],
                at_birth["active_period"]["pratyantardasha"]["lord"],
            ),
            ("Rahu", "Mars", "Jupiter"),
        )
        self.assertEqual(
            (
                modern["active_period"]["mahadasha"]["lord"],
                modern["active_period"]["antardasha"]["lord"],
                modern["active_period"]["pratyantardasha"]["lord"],
            ),
            ("Saturn", "Venus", "Saturn"),
        )

    def test_target_date_before_birth_and_naive_datetime_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            build_vimshottari_timeline(
                0.0,
                datetime(2000, 1, 1, 12, tzinfo=timezone.utc),
                date(1999, 12, 31),
            )
        with self.assertRaises(ValueError):
            build_vimshottari_timeline(0.0, datetime(2000, 1, 1, 12))


if __name__ == "__main__":
    unittest.main()
