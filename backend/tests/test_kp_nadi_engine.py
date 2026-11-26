"""Unit tests for the 5-layer KP-Nadi, Hit Theory, Scoring & DBA+Transit Engine."""

import unittest
from datetime import datetime, timedelta, timezone

from kp_nadi_engine import (
    NADI_EVENT_KNOWLEDGE_BASE,
    PLANETS,
    build_kp_nadi_report,
    build_nadi_significator_matrix,
    calculate_hit_theory_aspects,
    compute_kp_ephemeris,
    evaluate_nadi_promise_and_scores,
    find_placidus_bhava_with_sandhi,
    scan_dba_and_transit_windows,
)


class KpNadiEngineTests(unittest.TestCase):
    def setUp(self):
        self.dt = datetime(1995, 10, 24, 10, 30, tzinfo=timezone(timedelta(hours=5.5)))
        self.lat = 28.6139
        self.lon = 77.2090

    def test_ephemeris_and_retrograde_detection(self):
        ephem = compute_kp_ephemeris(self.dt, self.lat, self.lon)
        self.assertEqual(len(ephem["planet_longitudes"]), 9)
        self.assertEqual(len(ephem["cusps"]), 12)
        self.assertEqual(set(ephem["retrograde"].keys()), set(PLANETS))
        # Sun and Moon are never retrograde; Rahu and Ketu are always retrograde
        self.assertFalse(ephem["retrograde"]["Sun"])
        self.assertFalse(ephem["retrograde"]["Moon"])
        self.assertTrue(ephem["retrograde"]["Rahu"])
        self.assertTrue(ephem["retrograde"]["Ketu"])
        # Saturn was retrograde on 1995-10-24
        self.assertTrue(ephem["retrograde"]["Saturn"])

    def test_cuspal_boundary_3deg20_sandhi_toggle(self):
        cusps = {h: (h - 1) * 30.0 for h in range(1, 13)}
        # 27.5° is 2.5° before Cusp 2 (30.0°), inside 3°20' (3.3333°)
        shifted = find_placidus_bhava_with_sandhi(27.5, cusps, cuspal_shift=True)
        self.assertEqual(shifted["geometric_bhava"], 1)
        self.assertEqual(shifted["effective_bhava"], 2)
        self.assertTrue(shifted["cuspal_shifted"])

        unshifted = find_placidus_bhava_with_sandhi(27.5, cusps, cuspal_shift=False)
        self.assertEqual(unshifted["effective_bhava"], 1)
        self.assertFalse(unshifted["cuspal_shifted"])

    def test_rahu_ketu_inheritance_and_untenanted_detection(self):
        ephem = compute_kp_ephemeris(self.dt, self.lat, self.lon)
        matrix = build_nadi_significator_matrix(
            ephem["planet_longitudes"],
            ephem["cusps"],
            cuspal_shift=True,
        )
        # Every planet has a 3-step script
        self.assertEqual(set(matrix["scripts"].keys()), set(PLANETS))
        for p in PLANETS:
            sc = matrix["scripts"][p]
            self.assertIn("planet_level", sc)
            self.assertIn("nl_level", sc)
            self.assertIn("sl_level", sc)

        # Rahu & Ketu must inherit from Sign Lord / conjunct / aspecting planets
        rahu_inh = matrix["node_inheritance"]["Rahu"]
        self.assertIn("sign_lord", rahu_inh)
        self.assertGreaterEqual(len(rahu_inh["inherited_houses"]), 1)

        # Verify untenanted set equals planets absent as any Star Lord
        used_nls = {matrix["scripts"][p]["nl_level"]["lord"] for p in PLANETS}
        expected_untenanted = sorted(p for p in PLANETS if p not in used_nls)
        self.assertEqual(sorted(matrix["untenanted_planets"]), expected_untenanted)

    def test_knowledge_base_includes_education_and_all_rules(self):
        for key in (
            "marriage", "job_career", "business_startup", "education",
            "house_property", "vehicle", "foreign_travel", "child_birth",
            "wealth_debt", "health_recovery",
        ):
            self.assertIn(key, NADI_EVENT_KNOWLEDGE_BASE)
            rule = NADI_EVENT_KNOWLEDGE_BASE[key]
            self.assertTrue(rule["core_houses"])
            self.assertTrue(rule["good_houses"])
            self.assertTrue(rule["bad_houses"])
            self.assertTrue(rule["primary_cusps"])
            self.assertTrue(set(rule["core_houses"]).issubset(set(rule["good_houses"])))

    def test_hit_theory_and_sl_gatekeeper_rule(self):
        # Construct deterministic longitudes & cusps where Venus (SL of Moon) signifies ONLY bad houses (1, 6, 10) for marriage
        # Cusps every 30° starting at 0° Aries -> Sign Lords:
        # 1: Mars, 2: Venus, 3: Mercury, 4: Moon, 5: Sun, 6: Mercury, 7: Venus, 8: Mars, 9: Jupiter, 10: Saturn, 11: Saturn, 12: Jupiter
        # Place Venus in House 6 (165°) and make Mars rule 1 & 8, Sun rule 5 -> wait:
        # Better: use cusps starting at 150° Virgo so House 1=Virgo(Mercury), 6=Aquarius(Saturn), 10=Gemini(Mercury)
        # Put Saturn in House 6 (only owns 5/6) or Sun in House 6 (only owns 12) and test SL gatekeeper!
        cusps = {h: (150.0 + (h - 1) * 30.0) % 360.0 for h in range(1, 13)}
        # House 1=Virgo(Merc), 2=Libra(Ven), 3=Scorpio(Mars), 4=Sag(Jup), 5=Cap(Sat), 6=Aquarius(Sat),
        # 7=Pisces(Jup), 8=Aries(Mars), 9=Taurus(Ven), 10=Gemini(Merc), 11=Cancer(Moon), 12=Leo(Sun)
        # Put Mercury in House 6 (310° -> Aquarius, Sat/Rahu/Ketu... let's choose exact sub-lord!):
        # Wait: 300.5° is Aquarius 0°30', Dhanishta (Star=Mars), Sub=Mars!
        # Let's place Moon at 0.5° Aries (Ashwini -> Star=Ketu, Sub=Ketu) and Ketu in House 6!
        # Place Sun at 181° (House 2) for 120° trine to Saturn at 301° (House 6).
        longitudes = {
            "Sun": 181.0,      # House 2
            "Moon": 0.5,       # House 8 (Aries, Ashwini: NL=Ketu, SL=Ketu)
            "Mars": 301.0,     # House 6 (Aquarius, Dhanishta: NL=Mars, SL=Mars) -> 120° trine to Sun!
            "Mercury": 165.8333,  # House 1 (Virgo, Hasta: NL=Moon, SL=Saturn -> Saturn has [5, 6] => Marriage Bad!)
            "Jupiter": 250.0,  # House 4 (Sagittarius)
            "Venus": 210.0,    # House 3 (Scorpio)
            "Saturn": 311.5,   # House 6 (Aquarius, Shatabhisha: NL=Rahu, SL=Saturn -> net-negative!) -> owns 5, 6
            "Rahu": 122.0,     # House 12
            "Ketu": 302.0,     # House 6
        }
        matrix = build_nadi_significator_matrix(longitudes, cusps, cuspal_shift=False)
        eval_res = evaluate_nadi_promise_and_scores(matrix, longitudes, cusps, "marriage", orb_deg=4.0)

        # Sun (181°) and Mars (301°) are 120° apart, and Mars signifies [3, 6, 8] (Bad for marriage)
        # -> Modulated Hit Theory must mark Mars's 120° impact on Sun as NEGATIVE obstacle, not blind POSITIVE!
        sun_hits = eval_res["hit_theory"]["planet_hits"]["Sun"]
        mars_trine_to_sun = [h for h in sun_hits if h["aspect"] == "TRINE" and h["partner"] == "Mars"]
        self.assertEqual(len(mars_trine_to_sun), 1)
        self.assertEqual(mars_trine_to_sun[0]["polarity"], "NEGATIVE")
        self.assertLess(mars_trine_to_sun[0]["score_delta"], 0.0)

        # Verify a Good-significator 120° TRINE yields POSITIVE support on the receiving planet
        # Re-orient cusps to 270° Capricorn so House 11=Scorpio(Mars), House 7=Cancer(Moon), House 2=Aquarius(Saturn)
        # Put Jupiter (0.5° Aries -> Ashwini: NL=Ketu@180.5? Better: Moon at 150.5° -> House 9/7, Jupiter at 270.5° -> House 1/11)
        cusps_good = {h: (270.0 + (h - 1) * 30.0) % 360.0 for h in range(1, 13)}
        # House 1=Cap(Sat), 2=Aqu(Sat), 3=Pis(Jup), 4=Ari(Mar), 5=Tau(Ven), 6=Gem(Mer), 7=Can(Moo), 8=Leo(Sun), 9=Vir(Mer), 10=Lib(Ven), 11=Sco(Mar), 12=Sag(Jup)
        # Mars at 195° (House 10 -> Chitra/Swati) owns 4 & 11; Jupiter at 75° (House 6 -> Ardra? At 280° Shravana: NL=Moon owns 7, SL=Jupiter/Saturn).
        # Cleanest: Sun at 281.0° (House 1, Shravana: NL=Moon owns 7 Good, SL=Moon owns 7 Good!) & Mars at 41.0° (120° away)
        longitudes_good = {
            "Sun": 281.0,      # Shravana (Moon=7, occupies 2 at 305°): NL=Moon [2,7], SL=Moon [2,7] -> Pure Good!
            "Moon": 305.0,     # House 2 (Good!) -> owns 7 (Good!)
            "Mars": 41.0,      # House 5, 120° trine to Sun (receives positive impact from Sun!)
            "Mercury": 335.0,  # House 3
            "Jupiter": 195.0,  # House 10
            "Venus": 130.0,    # House 8
            "Saturn": 225.0,   # House 11 (owns 1,2)
            "Rahu": 10.0,
            "Ketu": 190.0,
        }
        matrix_good = build_nadi_significator_matrix(longitudes_good, cusps_good, cuspal_shift=False)
        eval_good = evaluate_nadi_promise_and_scores(matrix_good, longitudes_good, cusps_good, "marriage", orb_deg=4.0)
        mars_hits_good = [h for h in eval_good["hit_theory"]["planet_hits"]["Mars"] if h["partner"] == "Sun" and h["aspect"] == "TRINE"]
        self.assertEqual(len(mars_hits_good), 1)
        self.assertEqual(mars_hits_good[0]["polarity"], "POSITIVE")
        self.assertGreater(mars_hits_good[0]["score_delta"], 0.0)

        # Mercury's SL is Saturn (houses [5, 6] -> no Good 2/7/11, has Bad 6) -> SL Gatekeeper blocks Mercury
        self.assertEqual(matrix["scripts"]["Mercury"]["sl_level"]["lord"], "Saturn")
        self.assertTrue(eval_res["planet_scores"]["Mercury"]["sl_gatekeeper_blocked"])
        self.assertLessEqual(eval_res["planet_scores"]["Mercury"]["final_score"], 25.0)

        # Verify weighted formula consistency on every planet (0.40/0.25/0.35 untenanted vs 0.15/0.50/0.35 normal)
        for p, ps in eval_res["planet_scores"].items():
            if ps["is_untenanted"]:
                base = 0.40 * ps["s_planet"] + 0.25 * ps["s_nl"] + 0.35 * ps["s_sl"]
            else:
                base = 0.15 * ps["s_planet"] + 0.50 * ps["s_nl"] + 0.35 * ps["s_sl"]
            expected_raw = base + ps["hit_modifier"] + ps["untenanted_bonus"]
            self.assertAlmostEqual(ps["weighted_raw"], expected_raw, places=1)
            if ps["sl_gatekeeper_blocked"]:
                self.assertLessEqual(ps["final_score"], 25.0)

    def test_rahu_ketu_strict_orbs_and_no_western_inflation(self):
        cusps = {h: (h - 1) * 30.0 for h in range(1, 13)}
        # Rahu at 10.0° (House 1):
        # - Sun at 25.0° (House 1, same bhava but 15° apart > 5.0°): must NOT blindly merge as conjunct!
        # - Venus at 130.0° (120° Western Trine, House 5): must NOT leak into aspecting_planets!
        # - Mercury at 100.0° (90° Western Square, House 4): must NOT leak into aspecting_planets!
        # - Moon at 181.0° (171°, 9° from 180°, > 3.5°): must NOT leak via whole-bhava 7th!
        # - Saturn at 14.0° (4° away <= 5.0°): MUST be in conjunct_planets!
        # - Mars at 192.0° (178°, 2° from 180°, <= 3.5°): MUST be in aspecting_planets!
        # - Jupiter at 245.0° (House 9, so House 1 is Jupiter's 5th Vedic special drishti): MUST be in aspecting_planets!
        longitudes = {
            "Sun": 25.0,
            "Moon": 181.0,
            "Mars": 192.0,
            "Mercury": 100.0,
            "Jupiter": 245.0,
            "Venus": 130.0,
            "Saturn": 14.0,
            "Rahu": 10.0,
            "Ketu": 190.0,
        }
        matrix = build_nadi_significator_matrix(longitudes, cusps, cuspal_shift=False)
        rahu_inh = matrix["node_inheritance"]["Rahu"]
        self.assertEqual(rahu_inh["conjunct_planets"], ["Saturn"])
        self.assertNotIn("Sun", rahu_inh["conjunct_planets"])
        self.assertNotIn("Venus", rahu_inh["aspecting_planets"])
        self.assertNotIn("Mercury", rahu_inh["aspecting_planets"])
        self.assertNotIn("Moon", rahu_inh["aspecting_planets"])
        self.assertIn("Mars", rahu_inh["aspecting_planets"])
        self.assertIn("Jupiter", rahu_inh["aspecting_planets"])

    def test_untenanted_csl_promise_and_retrograde_delay_alert(self):
        # Cusp 1 = 113.5° (Can/Moon), so Cusp 7 = 293.5° (Capricorn 23°30' = Dhanishta: NL=Mars, SL=Mars)
        cusps = {h: (113.5 + (h - 1) * 30.0) % 360.0 for h in range(1, 13)}
        # House 1=Can(Moon), 6=Sag(Jup), 7=Cap(Sat), 9=Pis(Jup), 10=Ari(Mars), 12=Gem(Merc)
        # Put Mars in House 7 (318.5° Aquarius -> Shatabhisha: NL=Rahu, SL=Moon):
        # - NL Rahu @ 270.0° (House 6, Sag/Cap border -> owns none, Sign Lord Saturn@125°, wait put Rahu at 265.0° House 6 Sagittarius -> Sign Lord Jupiter@185° House 3, owns 6 & 9!)
        # - SL Moon @ 41.0° (House 10 -> owns 1 -> PURE BAD [1, 10], ZERO Good [2,7,11]!)
        # - No planet uses Mars's nakshatras (Mrigashira, Chitra, Dhanishta) -> Mars is UNTENANTED!
        # -> Without untenanted CSL fix, CSL Mars would look DENIED; WITH fix, Mars's planet_level House 7 saves promise!
        longitudes = {
            "Sun": 13.5,      # House 9 (Pis -> Ari? Wait 353.5..23.5 is House 9), Bharani (NL=Venus)
            "Moon": 41.0,     # House 10 (Rohini: NL=Moon) -> owns 1 [1, 10]
            "Mars": 318.5,    # House 7 (Shatabhisha: NL=Rahu, SL=Moon) -> occupies 7 (Marriage Good!)
            "Mercury": 42.0,  # House 10 (Rohini: NL=Moon)
            "Jupiter": 185.0, # House 3 (Swati? Actually 185° is Chitra! Mars NL -> move Jupiter to 244.0° Mula Ketu!)
            "Venus": 14.5,    # House 9 (Bharani: NL=Venus)
            "Saturn": 94.0,   # House 12 (Pushya: NL=Saturn)
            "Rahu": 265.0,    # House 6 (Sagittarius -> Sign Lord Jupiter, Purva Ashadha: NL=Venus!)
            "Ketu": 188.0,    # House 3 (Swati: NL=Rahu)
        }
        longitudes["Jupiter"] = 244.0  # House 5 (Mula: NL=Ketu) -> occupies 5, owns 6 & 9 (NO Good [2,7,11])
        matrix = build_nadi_significator_matrix(longitudes, cusps, cuspal_shift=False)
        csl7 = matrix["cusp_coords"][7]["sub_lord"]
        self.assertEqual(csl7, "Mars")
        self.assertTrue(matrix["scripts"]["Mars"]["is_untenanted"])
        self.assertEqual(
            [h for h in matrix["scripts"]["Mars"]["sl_level"]["houses"] if h in {2, 7, 11}],
            [],
        )
        eval_res = evaluate_nadi_promise_and_scores(
            matrix,
            longitudes,
            cusps,
            "marriage",
            retrograde_map={"Mars": True},
        )
        cusp7_eval = eval_res["promise"]["evaluations"][0]
        self.assertTrue(cusp7_eval["csl_is_untenanted"])
        self.assertIn(7, cusp7_eval["effective_sl_houses"])
        self.assertIn(7, cusp7_eval["sl_good"])
        self.assertNotEqual(cusp7_eval["verdict"], "DENIED")
        self.assertTrue(eval_res["promise"]["retrograde_delay_alert"])
        self.assertEqual(eval_res["promise"]["retrograde_csl_planets"], ["Mars"])

    def test_dba_5_to_10_year_scan_and_transit_confirmation(self):
        report = build_kp_nadi_report(
            self.dt,
            self.lat,
            self.lon,
            query_datetime=datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
            horizon_years=7,
        )
        job_timing = report["events"]["job_career"]["timing"]
        self.assertEqual(job_timing["horizon_years"], 7)
        self.assertEqual(job_timing["dba_threshold"], 60.0)
        self.assertLessEqual(len(job_timing["windows"]), 5)
        self.assertEqual(job_timing["transit_checkpoints"], ["start", "mid", "end"])
        self.assertGreaterEqual(job_timing["total_pd_windows_scanned"], 20)
        self.assertTrue(len(job_timing["windows"]) > 0)
        for win in job_timing["windows"]:
            expected_dba = round(
                min(100.0, 0.30 * win["md_score"] + 0.45 * win["ad_score"] + 0.25 * win["pd_score"] + win["collective_coverage_bonus"]),
                2,
            )
            self.assertAlmostEqual(win["dba_score"], expected_dba, places=1)
            self.assertIn("transit_confirmed", win)
            self.assertIn("slow_planet_confirmations", win)
            self.assertEqual(win["transit_checkpoints_checked"], ["start", "mid", "end"])
            self.assertIsInstance(win["retrograde_delay_alert"], bool)

    def test_3point_transit_checks_start_mid_end_and_dba_retrograde_flag(self):
        from unittest.mock import patch

        ephem = compute_kp_ephemeris(self.dt, self.lat, self.lon)
        matrix = build_nadi_significator_matrix(ephem["planet_longitudes"], ephem["cusps"])
        eval_res = evaluate_nadi_promise_and_scores(
            matrix, ephem["planet_longitudes"], ephem["cusps"], "job_career",
            retrograde_map={p: True for p in ("Mars", "Mercury", "Jupiter", "Venus", "Saturn")},
        )
        seen_calls: list[datetime] = []

        def fake_transits(dt_utc: datetime):
            seen_calls.append(dt_utc)
            # Only the 1st checkpoint ("start") triggers 2 slow planets (Jupiter & Saturn cusp hits);
            # mid & end return empty so start checkpoint alone confirms via double transit.
            if len(seen_calls) % 3 == 1:
                return {
                    "Jupiter": {
                        "longitude": ephem["cusps"][10],
                        "star_lord": "Saturn",
                        "sub_lord": "Saturn",
                        "is_retrograde": False,
                    },
                    "Saturn": {
                        "longitude": (ephem["cusps"][6] + 120.0) % 360.0,
                        "star_lord": "Jupiter",
                        "sub_lord": "Mercury",
                        "is_retrograde": False,
                    },
                }
            return {}

        with patch("kp_nadi_engine.compute_slow_transit_positions", side_effect=fake_transits):
            timing = scan_dba_and_transit_windows(
                self.dt.astimezone(timezone.utc),
                ephem["planet_longitudes"]["Moon"],
                datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
                ephem["cusps"],
                matrix,
                eval_res,
                horizon_years=5,
                max_windows=3,
                retrograde_map={"Mars": True, "Mercury": True, "Jupiter": True, "Venus": True, "Saturn": True},
            )
        # 3 transit calls per confirmed candidate
        self.assertGreaterEqual(len(seen_calls), 3)
        self.assertEqual(len(seen_calls) % 3, 0)
        self.assertTrue(timing["retrograde_delay_alert"])
        first_win = timing["windows"][0]
        self.assertTrue(first_win["transit_confirmed"])
        self.assertIn("start", first_win["matched_checkpoints"])

    def test_calibration_disjoint_delay_and_good_dominance_scale(self):
        from kp_nadi_engine import _house_set_polarity, _score_house_set

        for goal, rule in NADI_EVENT_KNOWLEDGE_BASE.items():
            core = set(rule["core_houses"])
            good = set(rule["good_houses"])
            bad = set(rule["bad_houses"])
            delay = set(rule.get("delay_houses", []))
            self.assertTrue(core <= good, f"core_houses not subset of good_houses in {goal}")
            self.assertEqual(bad & delay, set(), f"Duplicate bad & delay houses in {goal}")
            self.assertEqual(good & bad, set(), f"Duplicate good & bad houses in {goal}")

        edu_rule = NADI_EVENT_KNOWLEDGE_BASE["education"]
        self.assertEqual(edu_rule["core_houses"], [4, 9])
        self.assertEqual(edu_rule["good_houses"], [4, 9, 11])
        self.assertEqual(edu_rule["bad_houses"], [6, 8])
        self.assertEqual(edu_rule["delay_houses"], [12])

        # Verify no double penalty on 12th and exact Core-vs-Support scale (base = 48.0, bad_with_good = -11.0)
        self.assertEqual(_house_set_polarity([12], edu_rule), (0, 0, 1))
        self.assertEqual(_score_house_set([4], edu_rule), 72.0)          # 1 core: 48 + 24
        self.assertEqual(_score_house_set([4, 9], edu_rule), 82.0)       # 2 core: 48 + 24 + 10
        self.assertEqual(_score_house_set([4, 9, 11], edu_rule), 90.0)   # 2 core + 1 sup: 48 + 24 + 10 + 8
        self.assertEqual(_score_house_set([11], edu_rule), 66.0)         # 1 sup only: 48 + 18
        self.assertEqual(_score_house_set([4, 6], edu_rule), 61.0)       # 1 core + 1 bad: 48 + 24 - 11
        self.assertEqual(_score_house_set([11, 6], edu_rule), 55.0)      # 1 sup + 1 bad: 48 + 18 - 11
        self.assertEqual(_score_house_set([12], edu_rule), 43.0)         # 1 delay: 48 - 5
        self.assertEqual(_score_house_set([6, 12], edu_rule), 23.0)      # 1 bad + 1 delay: 48 - 20 - 5

        job_rule = NADI_EVENT_KNOWLEDGE_BASE["job_career"]
        self.assertEqual(_score_house_set([2], job_rule), 66.0)          # 1 sup: 48 + 18
        self.assertEqual(_score_house_set([2, 11], job_rule), 74.0)      # 2 sup: 48 + 18 + 8
        self.assertEqual(_score_house_set([6], job_rule), 72.0)          # 1 core: 48 + 24
        self.assertEqual(_score_house_set([6, 10], job_rule), 82.0)      # 2 core: 48 + 24 + 10

    def test_calibration_strict_double_transit_and_partial_transit(self):
        from unittest.mock import patch
        from kp_nadi_engine import _angular_diff, compute_dba_window_metrics

        ephem = compute_kp_ephemeris(self.dt, self.lat, self.lon)
        matrix = build_nadi_significator_matrix(ephem["planet_longitudes"], ephem["cusps"])
        eval_res = evaluate_nadi_promise_and_scores(matrix, ephem["planet_longitudes"], ephem["cusps"], "job_career")

        # Hit modifiers must be clamped within [-12.0, +12.0]
        for p, hm in eval_res["hit_theory"]["planet_hit_modifiers"].items():
            self.assertGreaterEqual(hm, -12.0, p)
            self.assertLessEqual(hm, 12.0, p)

        # Bare bhava occupancy alone (Rahu far from 0/60/120 deg cusp hits, non-DBA NL/SL) must NOT confirm!
        far_from_cusps = float(
            next(
                deg
                for deg in range(0, 360)
                if all(abs(_angular_diff(deg, ephem["cusps"][c]) - a) > 10.0 for c in (6, 10) for a in (0.0, 60.0, 120.0))
            )
        )
        # Bare bhava occupancy alone (Rahu far from 0/60/120 deg cusp hits, non-DBA NL/SL "Moon") must NOT confirm!
        with patch(
            "kp_nadi_engine.compute_slow_transit_positions",
            return_value={
                "Rahu": {"longitude": far_from_cusps, "star_lord": "Moon", "sub_lord": "Moon", "is_retrograde": True},
            },
        ):
            # Force non-Moon planets high and Moon=30.0 so top windows only contain non-Moon DBA lords
            eval_copy = {
                **eval_res,
                "planet_scores": {
                    k: {**v, "final_score": 30.0 if k == "Moon" else 80.0, "sl_gatekeeper_blocked": False}
                    for k, v in eval_res["planet_scores"].items()
                },
            }
            res_bare = scan_dba_and_transit_windows(
                self.dt.astimezone(timezone.utc),
                ephem["planet_longitudes"]["Moon"],
                datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
                ephem["cusps"],
                matrix,
                eval_copy,
                horizon_years=5,
                dba_threshold=65.0,
                orb_deg=2.0,
                max_windows=2,
            )
            self.assertEqual(res_bare["windows"][0]["confirmation_count"], 0)
            self.assertFalse(res_bare["windows"][0]["transit_confirmed"])
            self.assertEqual(res_bare["windows"][0]["priority_tier"], "FAVORABLE_DBA")

        # Single passive NL match on Rahu (far from cusps, matches Sun in DBA) => PARTIAL_TRANSIT (transit_confirmed=False)
        with patch(
            "kp_nadi_engine.compute_slow_transit_positions",
            return_value={
                "Rahu": {"longitude": far_from_cusps, "star_lord": "Sun", "sub_lord": "Sun", "is_retrograde": True},
            },
        ):
            eval_copy2 = {
                **eval_res,
                "planet_scores": {
                    k: {**v, "final_score": 30.0 if k == "Moon" else (85.0 if k == "Sun" else 75.0), "sl_gatekeeper_blocked": False}
                    for k, v in eval_res["planet_scores"].items()
                },
            }
            res_partial = scan_dba_and_transit_windows(
                self.dt.astimezone(timezone.utc),
                ephem["planet_longitudes"]["Moon"],
                datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
                ephem["cusps"],
                matrix,
                eval_copy2,
                horizon_years=5,
                dba_threshold=65.0,
                orb_deg=2.0,
                max_windows=10,
            )
            partial_wins = [w for w in res_partial["windows"] if "Sun" in (w["md"], w["ad"], w["pd"]) and w["passed_dba_threshold"]]
            self.assertTrue(len(partial_wins) > 0)
            self.assertFalse(partial_wins[0]["transit_confirmed"])
            self.assertEqual(partial_wins[0]["priority_tier"], "PARTIAL_TRANSIT")

        # Verify NL/SL-only collective coverage bonus (+5.0) with AD good requirement & core requirement
        fake_scores = {
            p: {"final_score": 68.0, "sl_gatekeeper_blocked": (p == "Ketu")}
            for p in PLANETS
        }
        fake_scripts_valid = {
            "Ketu": {"planet_level": {"houses": []}, "nl_level": {"houses": [2]}, "sl_level": {"houses": []}},
            "Venus": {"planet_level": {"houses": []}, "nl_level": {"houses": [6]}, "sl_level": {"houses": [10]}},
            "Sun": {"planet_level": {"houses": []}, "nl_level": {"houses": [11]}, "sl_level": {"houses": []}},
        }
        metrics_ok = compute_dba_window_metrics(
            fake_scores, fake_scripts_valid, {2, 6, 10, 11}, "Ketu", "Venus", "Sun", core_houses={6, 10}
        )
        self.assertEqual(metrics_ok["collective_coverage_bonus"], 5.0)
        self.assertAlmostEqual(metrics_ok["dba_score"], 73.0, places=2)
        self.assertFalse(metrics_ok["negation_blocked"])  # Single weak MD does NOT block strong AD+PD!

        # If good houses only live in noisy planet_level (not NL/SL), collective_coverage_bonus must stay 0.0
        fake_scripts_planet_only = {
            "Ketu": {"planet_level": {"houses": [2]}, "nl_level": {"houses": []}, "sl_level": {"houses": []}},
            "Venus": {"planet_level": {"houses": [6, 10]}, "nl_level": {"houses": []}, "sl_level": {"houses": []}},
            "Sun": {"planet_level": {"houses": [11]}, "nl_level": {"houses": []}, "sl_level": {"houses": []}},
        }
        metrics_planet_only = compute_dba_window_metrics(
            fake_scores, fake_scripts_planet_only, {2, 6, 10, 11}, "Ketu", "Venus", "Sun", core_houses={6, 10}
        )
        self.assertEqual(metrics_planet_only["collective_coverage_bonus"], 0.0)

        # If AD has no good_house in NL/SL, collective_coverage_bonus must stay 0.0 even if MD+PD cover >=75%
        fake_scripts_no_ad_good = {
            "Ketu": {"planet_level": {"houses": []}, "nl_level": {"houses": [2, 6]}, "sl_level": {"houses": [10]}},
            "Venus": {"planet_level": {"houses": [6]}, "nl_level": {"houses": [1]}, "sl_level": {"houses": [5]}},
            "Sun": {"planet_level": {"houses": []}, "nl_level": {"houses": [11]}, "sl_level": {"houses": []}},
        }
        metrics_no_ad = compute_dba_window_metrics(
            fake_scores, fake_scripts_no_ad_good, {2, 6, 10, 11}, "Ketu", "Venus", "Sun", core_houses={6, 10}
        )
        self.assertEqual(metrics_no_ad["collective_coverage_bonus"], 0.0)

        # If >=75% supporting good houses are covered WITHOUT any core_house, bonus must stay 0.0
        fake_scripts_no_core = {
            "Ketu": {"planet_level": {"houses": []}, "nl_level": {"houses": [4]}, "sl_level": {"houses": []}},
            "Venus": {"planet_level": {"houses": []}, "nl_level": {"houses": [5]}, "sl_level": {"houses": []}},
            "Sun": {"planet_level": {"houses": []}, "nl_level": {"houses": [11]}, "sl_level": {"houses": []}},
        }
        metrics_no_core = compute_dba_window_metrics(
            fake_scores, fake_scripts_no_core, {4, 5, 9, 11}, "Ketu", "Venus", "Sun", core_houses={9}
        )
        self.assertEqual(metrics_no_core["collective_coverage_bonus"], 0.0)

    def test_nodal_axis_double_transit_precision_rules(self):
        from unittest.mock import patch
        from kp_nadi_engine import _angular_diff

        ephem = compute_kp_ephemeris(self.dt, self.lat, self.lon)
        matrix = build_nadi_significator_matrix(ephem["planet_longitudes"], ephem["cusps"])
        eval_res = evaluate_nadi_promise_and_scores(matrix, ephem["planet_longitudes"], ephem["cusps"], "job_career")
        far_from_cusps = float(
            next(
                deg
                for deg in range(0, 360)
                if all(abs(_angular_diff(deg, ephem["cusps"][c]) - a) > 10.0 for c in (6, 10) for a in (0.0, 60.0, 120.0))
            )
        )
        eval_high_sun = {
            **eval_res,
            "planet_scores": {
                k: {**v, "final_score": 30.0 if k == "Moon" else (85.0 if k == "Sun" else 75.0), "sl_gatekeeper_blocked": False}
                for k, v in eval_res["planet_scores"].items()
            },
        }

        def run_with_transits(mock_transits: dict[str, dict]):
            with patch("kp_nadi_engine.compute_slow_transit_positions", return_value=mock_transits):
                return scan_dba_and_transit_windows(
                    self.dt.astimezone(timezone.utc),
                    ephem["planet_longitudes"]["Moon"],
                    datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
                    ephem["cusps"],
                    matrix,
                    eval_high_sun,
                    horizon_years=5,
                    dba_threshold=65.0,
                    orb_deg=2.0,
                    max_windows=10,
                )

        # 1. Rahu + Ketu ONLY (even with NL/SL AND cusp hit on both) => 1 nodal axis slot, NOT Double Transit!
        res_nodes_only = run_with_transits({
            "Rahu": {"longitude": ephem["cusps"][10], "star_lord": "Sun", "sub_lord": "Sun", "is_retrograde": True},
            "Ketu": {"longitude": ephem["cusps"][6], "star_lord": "Sun", "sub_lord": "Sun", "is_retrograde": True},
        })
        sun_win_nodes = next(w for w in res_nodes_only["windows"] if "Sun" in (w["md"], w["ad"], w["pd"]) and w["passed_dba_threshold"])
        self.assertEqual(sun_win_nodes["confirmation_count"], 1)
        self.assertFalse(sun_win_nodes["transit_confirmed"])
        self.assertTrue(sun_win_nodes["partial_transit"])
        self.assertEqual(sun_win_nodes["priority_tier"], "PARTIAL_TRANSIT")

        # 2. Jupiter (loose cusp hit only, non-DBA Moon NL/SL) + Rahu (loose cusp hit only) => NO NL/SL match -> NOT confirmed!
        res_loose = run_with_transits({
            "Jupiter": {"longitude": ephem["cusps"][10], "star_lord": "Moon", "sub_lord": "Moon", "is_retrograde": False},
            "Rahu": {"longitude": ephem["cusps"][6], "star_lord": "Moon", "sub_lord": "Moon", "is_retrograde": True},
        })
        self.assertEqual(res_loose["windows"][0]["confirmation_count"], 2)
        self.assertFalse(res_loose["windows"][0]["transit_confirmed"])
        self.assertTrue(res_loose["windows"][0]["partial_transit"])
        self.assertEqual(res_loose["windows"][0]["priority_tier"], "PARTIAL_TRANSIT")

        # 3. Jupiter (cusp hit only) + Rahu (NL/SL match in DBA) => confirmed via Heavy + Nodal Axis with >=1 NL/SL!
        res_heavy_node = run_with_transits({
            "Jupiter": {"longitude": ephem["cusps"][10], "star_lord": "Moon", "sub_lord": "Moon", "is_retrograde": False},
            "Rahu": {"longitude": far_from_cusps, "star_lord": "Sun", "sub_lord": "Moon", "is_retrograde": True},
        })
        sun_win_hn = next(w for w in res_heavy_node["windows"] if "Sun" in (w["md"], w["ad"], w["pd"]) and w["passed_dba_threshold"])
        self.assertEqual(sun_win_hn["confirmation_count"], 2)
        self.assertTrue(sun_win_hn["transit_confirmed"])
        self.assertEqual(sun_win_hn["priority_tier"], "HIGH_PROBABILITY")

        # 4. Jupiter ALONE with BOTH NL/SL match AND positive cusp hit => confirmed via heavy_double_lock!
        res_jup_lock = run_with_transits({
            "Jupiter": {"longitude": ephem["cusps"][10], "star_lord": "Sun", "sub_lord": "Moon", "is_retrograde": False},
        })
        sun_win_jl = next(w for w in res_jup_lock["windows"] if "Sun" in (w["md"], w["ad"], w["pd"]) and w["passed_dba_threshold"])
        self.assertEqual(sun_win_jl["confirmation_count"], 1)
        self.assertTrue(sun_win_jl["transit_confirmed"])
        self.assertEqual(sun_win_jl["priority_tier"], "HIGH_PROBABILITY")

    def test_untenanted_planet_weights_and_collective_union(self):
        from kp_nadi_engine import compute_dba_window_metrics

        ephem = compute_kp_ephemeris(self.dt, self.lat, self.lon)
        matrix = build_nadi_significator_matrix(ephem["planet_longitudes"], ephem["cusps"])
        eval_res = evaluate_nadi_promise_and_scores(matrix, ephem["planet_longitudes"], ephem["cusps"], "job_career")
        rule = eval_res["rule"]
        good = set(rule["good_houses"])
        found_untenanted_good = False
        for p, ps in eval_res["planet_scores"].items():
            sc = matrix["scripts"][p]
            p_houses = sc["planet_level"]["houses"]
            if ps["is_untenanted"] and any(h in good for h in p_houses):
                found_untenanted_good = True
                self.assertEqual(ps["untenanted_bonus"], 5.0)
                expected_base = 0.40 * ps["s_planet"] + 0.25 * ps["s_nl"] + 0.35 * ps["s_sl"]
                self.assertAlmostEqual(ps["weighted_raw"], expected_base + ps["hit_modifier"] + 5.0, places=1)
            elif not ps["is_untenanted"]:
                self.assertEqual(ps["untenanted_bonus"], 0.0)
                expected_base = 0.15 * ps["s_planet"] + 0.50 * ps["s_nl"] + 0.35 * ps["s_sl"]
                self.assertAlmostEqual(ps["weighted_raw"], expected_base + ps["hit_modifier"], places=1)
        self.assertTrue(found_untenanted_good)

        # Untenanted MD lord contributes its planet_level houses to collective union; tenanted lord does NOT
        fake_scores = {p: {"final_score": 68.0, "sl_gatekeeper_blocked": False, "is_untenanted": (p == "Ketu")} for p in PLANETS}
        scripts_unt = {
            "Ketu": {"is_untenanted": True, "planet_level": {"houses": [10, 11]}, "nl_level": {"houses": [3]}, "sl_level": {"houses": [4]}},
            "Rahu": {"is_untenanted": False, "planet_level": {"houses": [7]}, "nl_level": {"houses": [6]}, "sl_level": {"houses": [2]}},
        }
        m_unt = compute_dba_window_metrics(
            fake_scores, scripts_unt, {2, 6, 10, 11}, "Ketu", "Rahu", "Rahu", core_houses={6, 10}
        )
        self.assertEqual(m_unt["covered_good_houses"], [2, 6, 10, 11])
        self.assertEqual(m_unt["collective_coverage_bonus"], 5.0)

        # Same houses when Ketu is tenanted (is_untenanted=False) => Ketu planet_level [10, 11] excluded -> [2, 6] only (50%) => 0.0 bonus
        fake_scores_normal = {p: {"final_score": 68.0, "sl_gatekeeper_blocked": False, "is_untenanted": False} for p in PLANETS}
        scripts_tenanted = {
            **scripts_unt,
            "Ketu": {"is_untenanted": False, "planet_level": {"houses": [10, 11]}, "nl_level": {"houses": [3]}, "sl_level": {"houses": [4]}},
        }
        m_ten = compute_dba_window_metrics(
            fake_scores_normal, scripts_tenanted, {2, 6, 10, 11}, "Ketu", "Rahu", "Rahu", core_houses={6, 10}
        )
        self.assertEqual(m_ten["covered_good_houses"], [2, 6])
        self.assertEqual(m_ten["collective_coverage_bonus"], 0.0)

    def test_priority_tiers_threshold60_and_top5_sorting(self):
        from unittest.mock import patch
        from kp_nadi_engine import _angular_diff

        ephem = compute_kp_ephemeris(self.dt, self.lat, self.lon)
        matrix = build_nadi_significator_matrix(ephem["planet_longitudes"], ephem["cusps"])
        eval_res = evaluate_nadi_promise_and_scores(matrix, ephem["planet_longitudes"], ephem["cusps"], "job_career")
        far_from_cusps = float(
            next(
                deg
                for deg in range(0, 360)
                if all(abs(_angular_diff(deg, ephem["cusps"][c]) - a) > 10.0 for c in (6, 10) for a in (0.0, 60.0, 120.0))
            )
        )

        # Configure scores so across 2026-2036 (Jupiter MD, Moon/Mars/Sun/Venus ADs):
        # - Mars AD + Moon PD (~67%+) with Jupiter+Saturn NL=Moon => HIGH_PROBABILITY (>=65, double-confirmed)
        # - Moon/Venus ADs (~61-64%) with Jupiter+Saturn NL=Moon => MODERATE_SUPPORT (60..65, double-confirmed)
        # - Sun/Sun AD/PD (~73%+) without Moon => PARTIAL_TRANSIT (Rahu NL=Sun only, unconfirmed!)
        patched_scores = {
            p: {
                **v,
                "final_score": (
                    82.0 if p == "Sun"
                    else 78.0 if p == "Mars"
                    else 61.0 if p in ("Moon", "Venus")
                    else 56.0
                ),
                "sl_gatekeeper_blocked": False,
            }
            for p, v in eval_res["planet_scores"].items()
        }
        eval_patched = {**eval_res, "planet_scores": patched_scores}

        def scripted_transits(dt_utc: datetime):
            # Jupiter & Saturn at far_from_cusps match ONLY Moon in DBA (no cusp hit);
            # Rahu at far_from_cusps matches ONLY Sun in DBA (partial transit only).
            return {
                "Jupiter": {"longitude": far_from_cusps, "star_lord": "Moon", "sub_lord": "Moon", "is_retrograde": False},
                "Saturn": {"longitude": far_from_cusps, "star_lord": "Moon", "sub_lord": "Moon", "is_retrograde": False},
                "Rahu": {"longitude": far_from_cusps, "star_lord": "Sun", "sub_lord": "Sun", "is_retrograde": True},
            }

        with patch("kp_nadi_engine.compute_slow_transit_positions", side_effect=scripted_transits):
            # Default scan returns dba_threshold=60.0 and caps response to <=5 top sorted windows
            res_default = scan_dba_and_transit_windows(
                self.dt.astimezone(timezone.utc),
                ephem["planet_longitudes"]["Moon"],
                datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
                ephem["cusps"],
                matrix,
                eval_patched,
                horizon_years=10,
                confirm_all_shortlisted=True,
            )
            self.assertEqual(res_default["dba_threshold"], 60.0)
            self.assertLessEqual(len(res_default["windows"]), 5)

            # Un-sliced scan confirms all 3 shortlisted tiers & exact priority ordering:
            # HIGH_PROBABILITY -> MODERATE_SUPPORT -> PARTIAL_TRANSIT
            res_all = scan_dba_and_transit_windows(
                self.dt.astimezone(timezone.utc),
                ephem["planet_longitudes"]["Moon"],
                datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
                ephem["cusps"],
                matrix,
                eval_patched,
                horizon_years=10,
                max_windows=None,
                confirm_all_shortlisted=True,
            )
            tiers = [w["priority_tier"] for w in res_all["windows"]]
            self.assertIn("HIGH_PROBABILITY", tiers)
            self.assertIn("MODERATE_SUPPORT", tiers)
            self.assertIn("PARTIAL_TRANSIT", tiers)
            for w in res_all["windows"]:
                if w["priority_tier"] == "HIGH_PROBABILITY":
                    self.assertGreaterEqual(w["dba_score"], 65.0)
                    self.assertTrue(w["transit_confirmed"])
                elif w["priority_tier"] == "MODERATE_SUPPORT":
                    self.assertGreaterEqual(w["dba_score"], 60.0)
                    self.assertLess(w["dba_score"], 65.0)
                    self.assertTrue(w["transit_confirmed"])
                elif w["priority_tier"] == "PARTIAL_TRANSIT":
                    self.assertGreaterEqual(w["dba_score"], 60.0)
                    self.assertFalse(w["transit_confirmed"])

            # Verify rank ordering: HIGH_PROBABILITY comes before MODERATE_SUPPORT, which comes before PARTIAL_TRANSIT
            tier_rank = {"HIGH_PROBABILITY": 4, "MODERATE_SUPPORT": 3, "PARTIAL_TRANSIT": 2, "FAVORABLE_DBA": 1, "LOW_CONFIDENCE_CANDIDATE": 0}
            ranks = [tier_rank[t] for t in tiers]
            self.assertEqual(ranks, sorted(ranks, reverse=True))

        # Fallback (<60.0) emits LOW_CONFIDENCE_CANDIDATE
        eval_low = {
            **eval_res,
            "planet_scores": {
                p: {**v, "final_score": 45.0, "sl_gatekeeper_blocked": False}
                for p, v in eval_res["planet_scores"].items()
            },
        }
        with patch("kp_nadi_engine.compute_slow_transit_positions", return_value={}):
            res_fb = scan_dba_and_transit_windows(
                self.dt.astimezone(timezone.utc),
                ephem["planet_longitudes"]["Moon"],
                datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
                ephem["cusps"],
                matrix,
                eval_low,
                horizon_years=5,
            )
        self.assertEqual(res_fb["windows"][0]["priority_tier"], "LOW_CONFIDENCE_CANDIDATE")


if __name__ == "__main__":
    unittest.main()
