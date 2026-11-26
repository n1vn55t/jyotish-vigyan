"""
Unit tests for the Professional & Gyani Astrology Engines:
1. Navamsha (D9) Engine
2. Ashtakavarga (337 Bindus) Engine
3. Lal Kitab Advanced (35-Year Cycle & Masnooi) Engine
4. Dosha & Remedial Muhurta Engine
"""

import unittest
from datetime import datetime

from navamsha_engine import calculate_navamsha_chart, calculate_navamsha_sign, is_pushkar_navamsha
from ashtakavarga_engine import calculate_ashtakavarga
from lal_kitab_advanced_engine import calculate_35_year_cycle, analyze_masnooi_planets, evaluate_special_teva
from dosha_muhurta_engine import (
    evaluate_kaalsarp_dosha,
    evaluate_manglik_dosha,
    evaluate_shani_phases_and_paya,
    calculate_choghadiya_window
)


class TestProfessionalEngines(unittest.TestCase):

    def setUp(self):
        self.sample_positions = {
            "Sun": {"longitude": 30.5, "sign": 2, "house": 10},
            "Moon": {"longitude": 120.0, "sign": 5, "house": 1},
            "Mars": {"longitude": 210.0, "sign": 8, "house": 4},
            "Mercury": {"longitude": 45.0, "sign": 2, "house": 10},
            "Jupiter": {"longitude": 95.0, "sign": 4, "house": 12},
            "Venus": {"longitude": 55.0, "sign": 2, "house": 10},
            "Saturn": {"longitude": 280.0, "sign": 10, "house": 6},
            "Rahu": {"longitude": 320.0, "sign": 11, "house": 7},
            "Ketu": {"longitude": 140.0, "sign": 5, "house": 1}
        }
        self.ascendant_degree = 115.0  # Cancer sign 4
        self.ascendant_sign = 4

    def test_navamsha_calculation(self):
        # Cancer (Water sign, starts at Cancer=4) at 25° (pada index 7) -> ((4-1+7)%12)+1 = 11 (Aquarius)
        sign, pada, deg = calculate_navamsha_sign(self.ascendant_degree)
        self.assertEqual(sign, 11)  # Aquarius Navamsha Lagna

        chart = calculate_navamsha_chart(self.sample_positions, self.ascendant_degree)
        self.assertEqual(chart["navamsha_lagna_sign"], 11)
        self.assertIn("planets", chart)
        self.assertEqual(len(chart["planets"]), 9)
        # Mercury at 45.0 (Taurus 15°) -> Earth sign (starts at Capricorn=10), pada 4 -> ((10-1+4)%12)+1 = 2 (Taurus) -> Vargottama!
        self.assertIn("Mercury", chart["vargottama_planets"])

    def test_ashtakavarga_337_bindus(self):
        av = calculate_ashtakavarga(self.sample_positions, self.ascendant_sign)
        self.assertEqual(av["total_bindus"], 337)
        self.assertTrue(av["is_canonical_337"])
        self.assertEqual(len(av["sarvashtakavarga_by_house"]), 12)
        self.assertEqual(sum(av["sarvashtakavarga_by_house"].values()), 337)

    def test_lal_kitab_35_year_cycle(self):
        # Age 34 should be Mercury in cycle 1
        res = calculate_35_year_cycle(34)
        self.assertEqual(res["active_planet"], "Mercury")
        self.assertEqual(res["period_years"], 2)

        # Age 36 should start Cycle 2 with Saturn
        res_36 = calculate_35_year_cycle(36)
        self.assertEqual(res_36["cycle_number"], 2)
        self.assertEqual(res_36["active_planet"], "Saturn")

    def test_masnooi_planets_detection(self):
        # In sample, Sun, Mercury, Venus are all in House 10!
        # Mercury + Venus = Jupiter (Benefic)
        masnooi = analyze_masnooi_planets(self.sample_positions)
        detected_results = [m["result_planet"] for m in masnooi]
        self.assertIn("Jupiter", detected_results)

    def test_teva_and_sacrificial_goat(self):
        teva = evaluate_special_teva(self.sample_positions)
        self.assertIn("andhi_kundali", teva)
        self.assertIn("dharmi_teva", teva)
        self.assertIn("sacrificial_goats", teva)

    def test_kaalsarp_dosha_evaluation(self):
        # All planets not on one side in sample
        ks = evaluate_kaalsarp_dosha(self.sample_positions)
        self.assertIn("status", ks)
        self.assertIn("type_number", ks)

    def test_manglik_dosha_with_cancellation(self):
        # Mars in Scorpio (own sign, sign 8) in House 4 -> cancelled by own sign!
        mg = evaluate_manglik_dosha(self.sample_positions, running_age=34)
        self.assertTrue(mg["detected"])
        self.assertTrue(mg["is_cancelled"])
        self.assertEqual(mg["status"], "CANCELLED")

    def test_shani_phases_and_paya(self):
        # Moon in Leo (5), Transit Saturn in Pisces (12) -> 8th from Moon (Dhaiya Ashtama, diff = 7)
        sh = evaluate_shani_phases_and_paya(5, 4, 12)
        self.assertTrue(sh["is_dhaiya"])
        self.assertIn("अष्टम शनि", sh["phase_hi"])

    def test_choghadiya_window(self):
        ch = calculate_choghadiya_window(datetime.now())
        self.assertEqual(len(ch["day_choghadiya_sequence"]), 8)
        self.assertEqual(len(ch["night_choghadiya_sequence"]), 8)
        self.assertIn("rahu_kaal_slot", ch)

    def test_choghadiya_window_birthplace_sunrise_sunset_and_ratri(self):
        from zoneinfo import ZoneInfo

        nyc_tz = ZoneInfo("America/New_York")
        # Daytime in NYC on Wed 2026-11-25 at 11:00 EST
        day_nyc = datetime(2026, 11, 25, 11, 0, tzinfo=nyc_tz)
        ch_day = calculate_choghadiya_window(day_nyc, latitude=40.7128, longitude=-74.0060, tzinfo=nyc_tz)
        self.assertEqual(ch_day["calculation_basis"], "pyswisseph")
        self.assertEqual(ch_day["timezone_label"], "America/New_York")
        self.assertTrue(ch_day["is_daytime"])
        self.assertEqual(ch_day["active_period"], "DAY")
        self.assertEqual(len(ch_day["day_choghadiya_sequence"]), 8)
        self.assertEqual(len(ch_day["night_choghadiya_sequence"]), 8)
        # Verify Rahu Kaal is NOT hardcoded 12:00-13:30 (varies by real ~06:54-16:31 daylight length)
        self.assertNotEqual(ch_day["rahu_kaal_slot"], "12:00 – 13:30")
        self.assertEqual(ch_day["night_choghadiya_sequence"][0]["start_time"], ch_day["day_choghadiya_sequence"][-1]["end_time"])

        # Pre-sunrise at 04:00 IST in Delhi -> Ratri Choghadiya of previous Vedic Vaar (Tuesday -> Mars)
        ist_tz = ZoneInfo("Asia/Kolkata")
        night_delhi = datetime(2026, 11, 25, 4, 0, tzinfo=ist_tz)
        ch_night = calculate_choghadiya_window(night_delhi, latitude=28.6139, longitude=77.2090, tzinfo=ist_tz)
        self.assertFalse(ch_night["is_daytime"])
        self.assertEqual(ch_night["active_period"], "NIGHT")
        self.assertEqual(ch_night["vedic_weekday"], 1)  # Tuesday night before Wed sunrise
        self.assertEqual(ch_night["night_choghadiya_sequence"][0]["name"], "Kaal")  # Tue night starts with Kaal

    def test_main_report_wires_birthplace_timezone_to_choghadiya(self):
        from datetime import date, time
        import main as app_main

        details = app_main.BirthDetails(
            name="NYC Birth",
            birth_date=date(1995, 10, 24),
            birth_time=time(10, 30),
            location="New York, USA",
            latitude=40.7128,
            longitude=-74.0060,
            timezone_name="America/New_York",
        )
        report = app_main._calculate_birth_report(details)
        ch = report["dosha_and_muhurta"]["choghadiya_muhurta"]
        self.assertEqual(ch["calculation_basis"], "pyswisseph")
        self.assertEqual(ch["timezone_label"], "America/New_York")
        self.assertEqual(len(ch["day_choghadiya_sequence"]), 8)
        self.assertEqual(len(ch["night_choghadiya_sequence"]), 8)


if __name__ == "__main__":
    unittest.main()
