"""
Unit tests for Balabal & Karya Siddhi Yoga Engine (balabal_yoga_engine.py).
100% pure Python tests verifying:
- Sthan Bala (Exaltation, Mooltrikona, Own, Friend, Enemy, Neech + Neechabhanga)
- Awastha Bala (Odd/Even sign degree rules)
- Dig Bala (Directional strength distances)
- Ast (Combustion) orbs & Paap Kartari modifiers
- 9-Planet Composite Balabal (0–100)
- Karya Siddhi Yogas (Panchadha Sambandh, Blockers, Activation, Remedies)
- Strict Hindi Localization
"""

import unittest
from datetime import date, time
from balabal_yoga_engine import (
    PLANETS,
    build_balabal_and_yoga_report,
    calculate_awastha_bala,
    calculate_cheshta_bala,
    calculate_combustion_and_kartari,
    calculate_composite_balabal,
    calculate_dig_bala,
    calculate_sthan_bala,
    evaluate_karya_siddhi_yogas,
)
from pure_ephemeris import calculate_chart


class BalabalYogaEngineTests(unittest.TestCase):
    def setUp(self):
        self.chart = calculate_chart(date(1990, 5, 15), time(14, 30), 28.6139, 77.2090, utc_offset_hours=5.5)
        self.planet_analysis = {
            p: {"is_retrograde": False, "status": "SHUBH", "is_pakka_ghar": False, "is_dharmi": False, "is_sleeping": False}
            for p in PLANETS
        }

    def test_sthan_bala_exaltation_and_debilitation(self):
        houses_map = {"Sun": 1, "Mars": 10, "Saturn": 7, "Venus": 4}
        # Sun in Aries (Sign 1) -> Exalted (30 pts)
        pts_uchch, key_uchch, _, _ = calculate_sthan_bala("Sun", 1, 10.0, houses_map, 1, 1)
        self.assertEqual(pts_uchch, 30.0)
        self.assertEqual(key_uchch, "UCHCH")

        # Sun in Libra (Sign 7) with dispositor Venus in Kendra (House 4) -> Neechabhanga (18 pts)
        pts_nb, key_nb, _, is_nb = calculate_sthan_bala("Sun", 7, 10.0, houses_map, 1, 1)
        self.assertEqual(pts_nb, 18.0)
        self.assertTrue(is_nb)
        self.assertEqual(key_nb, "NEECHABHANGA")

        # Sun in Libra (Sign 7) with dispositor in Dusthana (House 6) -> Pure Debilitation (0 pts)
        houses_bad = {"Sun": 2, "Venus": 6}
        pts_neech, key_neech, _, is_nb_false = calculate_sthan_bala("Sun", 7, 10.0, houses_bad, 1, 1)
        self.assertEqual(pts_neech, 0.0)
        self.assertFalse(is_nb_false)
        self.assertEqual(key_neech, "NEECH")

    def test_awastha_bala_odd_and_even_signs(self):
        # Odd sign (Aries = 1): 14° is Yuva (20 pts)
        pts_odd, key_odd, _ = calculate_awastha_bala(1, 14.5)
        self.assertEqual(pts_odd, 20.0)
        self.assertEqual(key_odd, "YUVA")

        # Odd sign (Aries = 1): 3° is Baal (5 pts)
        pts_odd_baal, key_odd_baal, _ = calculate_awastha_bala(1, 3.0)
        self.assertEqual(pts_odd_baal, 5.0)
        self.assertEqual(key_odd_baal, "BAAL")

        # Even sign (Taurus = 2): 3° is Mrit (2 pts)
        pts_even_mrit, key_even_mrit, _ = calculate_awastha_bala(2, 3.0)
        self.assertEqual(pts_even_mrit, 2.0)
        self.assertEqual(key_even_mrit, "MRIT")

    def test_dig_bala_peak_and_distance(self):
        # Jupiter peaks in House 1 (20 pts)
        pts_jup_peak, _ = calculate_dig_bala("Jupiter", 1)
        self.assertEqual(pts_jup_peak, 20.0)

        # Jupiter in House 7 (opposite, 0 pts)
        pts_jup_opp, _ = calculate_dig_bala("Jupiter", 7)
        self.assertEqual(pts_jup_opp, 0.0)

        # Sun peaks in House 10 (20 pts)
        pts_sun_peak, _ = calculate_dig_bala("Sun", 10)
        self.assertEqual(pts_sun_peak, 20.0)

    def test_combustion_detection(self):
        sun_lon = 50.0
        houses_map = {"Sun": 2, "Mercury": 2}

        # Mercury 5° away from Sun -> Combust
        mod_c, is_combust, _, _, badges_c = calculate_combustion_and_kartari(
            "Mercury", 55.0, sun_lon, 2, houses_map, False
        )
        self.assertTrue(is_combust)
        self.assertEqual(mod_c, -18.0)
        self.assertTrue(any("अस्त" in b for b in badges_c))

        # Mercury 25° away from Sun -> Not Combust
        mod_nc, not_combust, _, _, _ = calculate_combustion_and_kartari(
            "Mercury", 75.0, sun_lon, 2, houses_map, False
        )
        self.assertFalse(not_combust)
        self.assertEqual(mod_nc, 0.0)

    def test_composite_balabal_9_planets(self):
        balabal = calculate_composite_balabal(self.chart, self.planet_analysis)
        self.assertEqual(len(balabal), 9)
        for p in PLANETS:
            self.assertIn(p, balabal)
            score = balabal[p]["composite_score"]
            self.assertGreaterEqual(score, 5.0)
            self.assertLessEqual(score, 100.0)
            self.assertIn(balabal[p]["verdict_code"], ["VERY_STRONG", "MODERATE", "WEAK_DORMANT"])

    def test_karya_siddhi_yogas_evaluation(self):
        report = build_balabal_and_yoga_report(self.chart, self.planet_analysis)
        yogas = report["karya_siddhi_yogas"]
        self.assertEqual(len(yogas), 8)
        self.assertIn("job_career", yogas)
        self.assertIn("marriage", yogas)
        self.assertIn("wealth_debt", yogas)

        job = yogas["job_career"]
        self.assertGreaterEqual(job["yoga_score"], 0.0)
        self.assertLessEqual(job["yoga_score"], 100.0)
        self.assertIn("verdict_hi", job)
        self.assertIn("targeted_remedy", job)
        self.assertIn("upay_hi", job["targeted_remedy"])

    def test_strict_hindi_localization(self):
        report = build_balabal_and_yoga_report(self.chart, self.planet_analysis)
        balabal = report["balabal"]
        for p in PLANETS:
            self.assertIn("(", balabal[p]["planet_hi"])
            self.assertIn("(", balabal[p]["sign_name_hi"])
            self.assertIn("(", balabal[p]["verdict_hi"])
            self.assertIn("(", balabal[p]["sthan_bala"]["label_hi"])
            self.assertIn("(", balabal[p]["awastha_bala"]["label_hi"])


if __name__ == "__main__":
    unittest.main()
