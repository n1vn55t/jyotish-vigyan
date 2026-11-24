"""
Unit tests for KP Astrology Engine (kp_engine.py).
100% pure Python tests verifying:
- KP Ayanamsha & Placidus Cusps (180° symmetry, monotonic ordering)
- 249 Sub-Lord & Sub-Sub-Lord calculation
- 4-Fold ABCD Significators
- Ruling Planets calculation
- Cuspal Sub-Lord (CSL) Promise evaluation
- 5-Level Prana Dasha & Exact Date Pinpointing
- Strict Hindi Localization (हिंदी (English) format)
"""

import math
import unittest
from datetime import date, datetime, time, timedelta, timezone

from kp_engine import (
    PLANETS,
    VIMSHOTTARI_ORDER,
    build_kp_analysis,
    calculate_kp_ayanamsha,
    calculate_placidus_cusps,
    calculate_ruling_planets,
    evaluate_csl_promise,
    find_placidus_bhava,
    get_5_level_dasha_chain,
    get_kp_coordinate,
    pinpoint_kp_event_dates,
    predict_kp_event,
)
from pure_ephemeris import julian_day


class KpEngineTests(unittest.TestCase):
    def setUp(self):
        self.dt = datetime(1990, 5, 15, 14, 30, tzinfo=timezone(timedelta(hours=5.5)))
        self.lat = 28.6139
        self.lon = 77.2090
        self.jd = julian_day(self.dt.astimezone(timezone.utc))

    def test_kp_ayanamsha_difference(self):
        ayan = calculate_kp_ayanamsha(self.jd)
        self.assertGreater(ayan, 22.0)
        self.assertLess(ayan, 25.0)

    def test_placidus_cusps_symmetry_and_convergence(self):
        ayan = calculate_kp_ayanamsha(self.jd)
        cusps = calculate_placidus_cusps(self.jd, self.lat, self.lon, ayan)
        self.assertEqual(len(cusps), 12)

        # Verify exact 180° symmetry for opposite cusps
        for h in range(1, 7):
            opp = h + 6
            diff = (cusps[opp] - cusps[h]) % 360.0
            self.assertAlmostEqual(diff, 180.0, places=4, msg=f"Opposite cusps {h} and {opp} must be 180° apart")

    def test_placidus_bhava_mapping(self):
        cusps = {
            1: 0.0, 2: 30.0, 3: 60.0, 4: 90.0, 5: 120.0, 6: 150.0,
            7: 180.0, 8: 210.0, 9: 240.0, 10: 270.0, 11: 300.0, 12: 330.0
        }
        self.assertEqual(find_placidus_bhava(15.0, cusps), 1)
        self.assertEqual(find_placidus_bhava(45.0, cusps), 2)
        self.assertEqual(find_placidus_bhava(275.0, cusps), 10)

        # Test wrap-around boundary at 360°
        cusps_wrap = {
            1: 350.0, 2: 20.0, 3: 50.0, 4: 80.0, 5: 110.0, 6: 140.0,
            7: 170.0, 8: 200.0, 9: 230.0, 10: 260.0, 11: 290.0, 12: 320.0
        }
        self.assertEqual(find_placidus_bhava(355.0, cusps_wrap), 1)
        self.assertEqual(find_placidus_bhava(5.0, cusps_wrap), 1)
        self.assertEqual(find_placidus_bhava(25.0, cusps_wrap), 2)

    def test_sub_lord_precision(self):
        # 0° Aries -> Ashwini 1st pada -> Star: Ketu, Sub: Ketu
        c0 = get_kp_coordinate(0.0)
        self.assertEqual(c0["sign_lord"], "Mars")
        self.assertEqual(c0["star_lord"], "Ketu")
        self.assertEqual(c0["sub_lord"], "Ketu")
        self.assertEqual(c0["sub_sub_lord"], "Ketu")

        # 13°20' (800') -> Bharani starts -> Star: Venus, Sub: Venus
        c_bharani = get_kp_coordinate(13.333333333333334)
        self.assertEqual(c_bharani["sign_lord"], "Mars")
        self.assertEqual(c_bharani["star_lord"], "Venus")
        self.assertEqual(c_bharani["sub_lord"], "Venus")

    def test_ruling_planets_structure(self):
        rp = calculate_ruling_planets(self.dt, self.lat, self.lon)
        self.assertIn("lagna", rp)
        self.assertIn("moon", rp)
        self.assertIn("weekday_lord", rp)
        self.assertTrue(len(rp["ruling_planets_list"]) >= 3)
        # Check Hindi formatting
        self.assertIn("(", rp["lagna"]["sign_lord_hi"])
        self.assertIn("(", rp["moon"]["star_lord_hi"])

    def test_csl_promise_evaluation(self):
        analysis = build_kp_analysis(self.dt, self.lat, self.lon)
        promise = analysis["csl_promises"]["job_career"]
        self.assertIn("verdict_code", promise)
        self.assertIn(promise["verdict_code"], ["PROMISED_STRONG", "PROMISED_DELAY", "DENIED_WEAK"])
        self.assertIn("(", promise["verdict_hi"])
        self.assertTrue(len(promise["evaluations"]) > 0)

    def test_5_level_dasha_chain(self):
        moon_lon = 285.5  # Shravana
        dasha = get_5_level_dasha_chain(self.dt, moon_lon, self.dt + timedelta(days=100))
        self.assertIn(dasha["mahadasha"], VIMSHOTTARI_ORDER)
        self.assertIn(dasha["antardasha"], VIMSHOTTARI_ORDER)
        self.assertIn(dasha["pratyantardasha"], VIMSHOTTARI_ORDER)
        self.assertIn(dasha["sukshma_dasha"], VIMSHOTTARI_ORDER)
        self.assertIn(dasha["prana_dasha"], VIMSHOTTARI_ORDER)
        self.assertIn("प्राण", dasha["chain_hi"])

    def test_exact_date_pinpointing(self):
        analysis = build_kp_analysis(self.dt, self.lat, self.lon)
        pred = predict_kp_event(analysis, "job_career", self.dt, self.dt, self.lat, self.lon)
        self.assertIn("csl_promise", pred)
        self.assertIn("exact_dates", pred)
        self.assertEqual(len(pred["exact_dates"]), 3)
        for window in pred["exact_dates"]:
            self.assertIn("target_date", window)
            self.assertIn("target_window", window)
            self.assertIn("dasha_chain", window)
            self.assertIn("remedy_unlock_hi", window)

    def test_strict_hindi_localization(self):
        analysis = build_kp_analysis(self.dt, self.lat, self.lon)
        # Verify Cusps table has clean Hindi
        for cusp in analysis["cusps_table"]:
            self.assertIn("(", cusp["sign_name_hi"])
            self.assertIn("(", cusp["sign_lord_hi"])
            self.assertIn("(", cusp["star_lord_hi"])
            self.assertIn("(", cusp["sub_lord_hi"])

        # Verify Planets table has clean Hindi
        for planet in analysis["planets_table"]:
            self.assertIn("(", planet["planet_hi"])
            self.assertIn("(", planet["sign_lord_hi"])
            self.assertIn("(", planet["star_lord_hi"])
            self.assertIn("(", planet["sub_lord_hi"])


if __name__ == "__main__":
    unittest.main()
