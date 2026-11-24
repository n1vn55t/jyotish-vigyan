import re
import unittest
from datetime import date

from lalKitabEngine.engine import (
    PLANETS,
    SLEEPING_AWAKENING_TRIGGERS,
    build_lal_kitab_report,
)


def sample_positions(house_map: dict[str, int]) -> dict[str, dict]:
    return {
        planet: {
            "longitude": (house_map.get(planet, 1) - 1) * 30.0 + 15.0,
            "house": house_map.get(planet, 1),
            "is_retrograde": False,
        }
        for planet in PLANETS
    }


class UpgradesRegressionTests(unittest.TestCase):
    def test_upgrade_1_chart_arrow_aspect_legend_data(self) -> None:
        # Use a chart where we know enemy planets face each other.
        # Sun and Saturn are enemies; put them in houses 1 and 7 (opposition => CLASH).
        positions = sample_positions({
            "Sun": 1,
            "Saturn": 7,
            "Moon": 4,
            "Mars": 2,
            "Mercury": 3,
            "Jupiter": 5,
            "Venus": 6,
            "Rahu": 8,
            "Ketu": 2,
        })
        report = build_lal_kitab_report(
            positions,
            birth_date=date(2000, 1, 1),
            current_date=date(2024, 1, 1),
        )

        # aspects_and_clashes must exist and be non-empty
        self.assertIn("aspects_and_clashes", report)
        aspects = report["aspects_and_clashes"]
        self.assertIsInstance(aspects, list)
        self.assertGreater(len(aspects), 0)

        # Every item must have the required keys and structure
        required_keys = {
            "source_planet", "source_house", "target_planet",
            "target_house", "interaction_type", "strength_percent",
            "drishti_quality", "localized",
        }
        for item in aspects:
            for key in required_keys:
                self.assertIn(key, item, f"Missing key '{key}' in aspect item: {item}")

            self.assertIn(item["drishti_quality"], {"GOOD", "MEDIUM", "BAD"})

            loc = item["localized"]
            self.assertIn("type", loc)
            self.assertIn("impact", loc)
            self.assertIn("quality", loc)

            for section in ("type", "impact", "quality"):
                self.assertIn("en", loc[section], f"Missing 'en' in localized.{section}")
                self.assertIn("hi", loc[section], f"Missing 'hi' in localized.{section}")
                self.assertTrue(loc[section]["en"], f"Empty 'en' in localized.{section}")
                self.assertTrue(loc[section]["hi"], f"Empty 'hi' in localized.{section}")

            # Hindi fields must contain only Hindi characters (after stripping parentheticals)
            for section in ("type", "impact", "quality"):
                hi_text = loc[section]["hi"]
                cleaned = re.sub(r"\([^)]*\)", "", hi_text)
                self.assertIsNone(
                    re.search(r"[A-Za-z]", cleaned),
                    f"Raw English found in localized.{section}.hi: {hi_text!r} (cleaned: {cleaned!r})",
                )

        # At least one interaction must be a full aspect/clash (strength 100)
        self.assertTrue(
            any(item["strength_percent"] == 100 for item in aspects),
            "No interaction with strength_percent == 100 found",
        )

        # At least one CLASH / BAD — Sun (house 1) and Saturn (house 7) are enemies in opposition
        clash_items = [item for item in aspects if item["interaction_type"] == "CLASH" or item["drishti_quality"] == "BAD"]
        self.assertGreater(len(clash_items), 0, "Expected at least one CLASH/BAD interaction for enemy planets")
        self.assertTrue(any(item["drishti_quality"] == "BAD" for item in aspects))
        self.assertTrue(any(item["drishti_quality"] in {"GOOD", "MEDIUM"} for item in aspects))

    def test_upgrade_2_karmic_rins_structure_and_all_six_rins(self) -> None:
        # 1. Pitru Rin (Sun in 9, Saturn in 5)
        p1 = sample_positions({"Sun": 9, "Saturn": 5, "Moon": 2, "Mars": 3, "Mercury": 6, "Jupiter": 7, "Venus": 10, "Rahu": 11, "Ketu": 12})
        r1 = build_lal_kitab_report(p1, birth_date=date(2000, 1, 1), current_date=date(2024, 1, 1))
        pitru = next((r for r in r1["karmic_rins"] if "Pitru" in r["name"]), None)
        self.assertIsNotNone(pitru)
        self.assertIn("पितृ ऋण (Pitru Rin)", pitru["localized_name"]["hi"])
        self.assertIn("hi", pitru["trigger_condition"])
        self.assertIn("hi", pitru["fal_and_symptoms"])
        self.assertIn("hi", pitru["activation_window"])
        self.assertEqual(len(pitru["three_easy_remedies"]), 3)
        for rem in pitru["three_easy_remedies"]:
            self.assertTrue(rem["upay"]["hi"])
            self.assertTrue(rem["parhez"]["hi"])
            self.assertTrue(rem["upay"]["en"])
            self.assertTrue(rem["parhez"]["en"])

        # 2. Matru Rin (Moon in 4, Saturn in 8)
        p2 = sample_positions({"Moon": 4, "Saturn": 8, "Sun": 1, "Mars": 2, "Mercury": 3, "Jupiter": 5, "Venus": 6, "Rahu": 7, "Ketu": 9})
        r2 = build_lal_kitab_report(p2, birth_date=date(2000, 1, 1), current_date=date(2024, 1, 1))
        matru = next((r for r in r2["karmic_rins"] if "Matru" in r["name"]), None)
        self.assertIsNotNone(matru)
        self.assertIn("मातृ ऋण (Matru Rin)", matru["localized_name"]["hi"])
        self.assertEqual(len(matru["three_easy_remedies"]), 3)

        # 3. Stri Rin (Venus in 2, Rahu in 8, Ketu in 2)
        p3 = sample_positions({"Venus": 2, "Rahu": 8, "Ketu": 2, "Sun": 1, "Moon": 3, "Mars": 4, "Mercury": 5, "Jupiter": 6, "Saturn": 7})
        r3 = build_lal_kitab_report(p3, birth_date=date(2000, 1, 1), current_date=date(2024, 1, 1))
        stri = next((r for r in r3["karmic_rins"] if "Stri" in r["name"]), None)
        self.assertIsNotNone(stri)
        self.assertIn("स्त्री ऋण (Stri Rin)", stri["localized_name"]["hi"])
        self.assertEqual(len(stri["three_easy_remedies"]), 3)

        # 4. Bhratri Rin (Mars in 3, Mercury in 9)
        p4 = sample_positions({"Mars": 3, "Mercury": 9, "Sun": 1, "Moon": 2, "Jupiter": 4, "Venus": 5, "Saturn": 6, "Rahu": 7, "Ketu": 8})
        r4 = build_lal_kitab_report(p4, birth_date=date(2000, 1, 1), current_date=date(2024, 1, 1))
        bhratri = next((r for r in r4["karmic_rins"] if "Bhratri" in r["name"]), None)
        self.assertIsNotNone(bhratri)
        self.assertIn("भाई / भ्रातृ ऋण (Bhratri Rin)", bhratri["localized_name"]["hi"])
        self.assertEqual(len(bhratri["three_easy_remedies"]), 3)

        # 5. Kanya Rin (Mercury in 6, Ketu in 6)
        p5 = sample_positions({"Mercury": 6, "Ketu": 6, "Sun": 1, "Mars": 2, "Jupiter": 3, "Venus": 4, "Saturn": 5, "Moon": 7, "Rahu": 12})
        r5 = build_lal_kitab_report(p5, birth_date=date(2000, 1, 1), current_date=date(2024, 1, 1))
        kanya = next((r for r in r5["karmic_rins"] if "Kanya" in r["name"]), None)
        self.assertIsNotNone(kanya)
        self.assertIn("कन्या ऋण (Kanya Rin)", kanya["localized_name"]["hi"])
        self.assertEqual(len(kanya["three_easy_remedies"]), 3)

        # 6. Agyat Rin (Ketu in 8)
        p6 = sample_positions({"Sun": 1, "Saturn": 2, "Moon": 3, "Mars": 4, "Mercury": 5, "Jupiter": 6, "Venus": 7, "Ketu": 8, "Rahu": 2})
        r6 = build_lal_kitab_report(p6, birth_date=date(2000, 1, 1), current_date=date(2024, 1, 1))
        agyat = next((r for r in r6["karmic_rins"] if "Agyat" in r["name"]), None)
        self.assertIsNotNone(agyat)
        self.assertIn("अज्ञात ऋण (Agyat Rin)", agyat["localized_name"]["hi"])
        self.assertEqual(len(agyat["three_easy_remedies"]), 3)

    def test_upgrade_3_conjunctions_and_clashes_with_classification(self) -> None:
        positions = sample_positions({
            "Sun": 10,
            "Saturn": 10,
            "Jupiter": 7,
            "Rahu": 7,
            "Moon": 4,
            "Ketu": 1,
            "Mars": 2,
            "Mercury": 10,
            "Venus": 5,
        })
        report = build_lal_kitab_report(positions, birth_date=date(2000, 1, 1), current_date=date(2024, 1, 1))
        conjunctions = report.get("conjunctions_and_clashes", [])
        self.assertTrue(len(conjunctions) >= 2)

        # Check Jupiter + Rahu in House 7
        house7 = next((c for c in conjunctions if c["house"] == 7), None)
        self.assertIsNotNone(house7)
        self.assertIn("टक्कर / दोष युति (Clash / Afflicted Conjunction)", house7["localized_classification"]["hi"])
        pair = house7["pairs"][0]
        self.assertIn("गुरु-चांडाल योग (Chandal Yoga)", pair["localized"]["impact"]["hi"])
        self.assertTrue(pair["localized"]["upay"]["hi"])
        self.assertTrue(pair["localized"]["parhez"]["hi"])

        # Check House 10 (Sun, Saturn, Mercury)
        house10 = next((c for c in conjunctions if c["house"] == 10), None)
        self.assertIsNotNone(house10)
        sun_sat = next((p for p in house10["pairs"] if set(p["planets"]) == {"Sun", "Saturn"}), None)
        self.assertIsNotNone(sun_sat)
        self.assertIn("टक्कर / दोष युति (Clash / Afflicted Conjunction)", sun_sat["localized"]["classification"]["hi"])
        self.assertTrue(sun_sat["localized"]["upay"]["hi"])
        self.assertTrue(sun_sat["localized"]["parhez"]["hi"])

    def test_upgrade_4_all_nine_planets_have_soya_graha_triggers(self) -> None:
        self.assertEqual(len(SLEEPING_AWAKENING_TRIGGERS), 9)
        for planet, trigger in SLEEPING_AWAKENING_TRIGGERS.items():
            self.assertIn(planet, PLANETS)
            self.assertIn("en", trigger)
            self.assertIn("hi", trigger)
            self.assertTrue(len(trigger["hi"]) > 10)
            self.assertTrue(len(trigger["en"]) > 10)

        # Test isolated sleeping planet detection
        positions = sample_positions({
            "Sun": 3,
            "Moon": 6,
            "Mars": 6,
            "Mercury": 8,
            "Jupiter": 8,
            "Venus": 12,
            "Saturn": 12,
            "Rahu": 7,
            "Ketu": 1,
        })
        report = build_lal_kitab_report(positions, birth_date=date(2000, 1, 1), current_date=date(2024, 1, 1))
        sun_analysis = report["planet_analysis"]["Sun"]
        self.assertTrue(sun_analysis.get("is_sleeping", False))
        self.assertTrue(sun_analysis.get("sleeping_aspect_isolated", False))
        self.assertIsNotNone(sun_analysis.get("sleeping_awakening_trigger"))
        self.assertIn("तांबे के लोटे से जल", sun_analysis["sleeping_awakening_trigger"]["hi"])

    def test_upgrade_5_varshphal_muntha_and_year_rulership(self) -> None:
        positions = sample_positions({"Sun": 10, "Moon": 8, "Mars": 12, "Mercury": 10, "Jupiter": 2, "Venus": 9, "Saturn": 2, "Rahu": 5, "Ketu": 11})
        report = build_lal_kitab_report(
            positions,
            birth_date=date(2000, 1, 1),
            current_date=date(2024, 1, 1),
            ascendant=347.5,
            varshphal_age=25,
        )
        varshphal = report["varshphal_kundali"]
        muntha = varshphal["muntha"]
        self.assertIn("house", muntha)
        self.assertIn("rashi", muntha)
        self.assertIn("lord", muntha)
        self.assertIn("lord_status", muntha)
        self.assertIn("fal", muntha)
        self.assertIn("hi", muntha["fal"])
        self.assertIn("upay", muntha)
        self.assertIn("hi", muntha["upay"])
        self.assertIn("parhez", muntha)
        self.assertIn("hi", muntha["parhez"])

        year_rulers = varshphal.get("year_rulership", {})
        self.assertIn("king", year_rulers)
        self.assertIn("minister", year_rulers)
        self.assertTrue(isinstance(year_rulers["king"], str))
        self.assertTrue(isinstance(year_rulers["minister"], str))
        self.assertTrue(year_rulers["localized_guidance"]["hi"]["king"])
        self.assertTrue(year_rulers["localized_guidance"]["hi"]["minister"])

        impact = varshphal.get("varshphal_over_janam_impact", [])
        self.assertEqual(len(impact), 9)
        for item in impact:
            self.assertTrue(item["planet"])
            self.assertTrue(item["effect"]["hi"])

    def test_upgrade_6_strict_hindi_localization(self) -> None:
        positions = sample_positions({
            "Sun": 10,
            "Saturn": 10,
            "Jupiter": 7,
            "Rahu": 7,
            "Moon": 4,
            "Ketu": 1,
            "Mars": 2,
            "Mercury": 10,
            "Venus": 5,
        })
        report = build_lal_kitab_report(
            positions,
            birth_date=date(2000, 1, 1),
            current_date=date(2024, 1, 1),
            ascendant=347.5,
            varshphal_age=25,
        )

        for rin in report["karmic_rins"]:
            hi_name = rin["localized_name"]["hi"]
            self.assertRegex(hi_name, r"^[\u0900-\u097F\s/–-]+\([A-Za-z0-9\s/–-]+\)$")

        for conj in report["conjunctions_and_clashes"]:
            type_hi = conj["localized_classification"]["hi"]
            self.assertRegex(type_hi, r"^[\u0900-\u097F\s/–-]+\([A-Za-z0-9\s/–-]+\)$")

        def check_no_raw_english(obj: object, path: str = "") -> None:
            if isinstance(obj, dict):
                for k, v in obj.items():
                    if k == "en":
                        continue
                    if k == "hi" and isinstance(v, str):
                        cleaned = re.sub(r"\([^)]*\)", "", v)
                        self.assertIsNone(
                            re.search(r"[A-Za-z]", cleaned),
                            f"Raw English found at {path}.hi: {v} (cleaned: {cleaned})",
                        )
                    else:
                        check_no_raw_english(v, f"{path}.{k}")
            elif isinstance(obj, (list, tuple)):
                for idx, item in enumerate(obj):
                    check_no_raw_english(item, f"{path}[{idx}]")

        check_no_raw_english(report["karmic_rins"], "karmic_rins")
        check_no_raw_english(report["conjunctions_and_clashes"], "conjunctions_and_clashes")
        check_no_raw_english(report["varshphal_kundali"]["muntha"], "muntha")
        check_no_raw_english(report["varshphal_kundali"]["year_rulership"], "year_rulership")

    def test_upgrade_progeny_and_life_domain_predictions(self) -> None:
        from main import BirthDetails, _calculate_birth_report
        details = BirthDetails(
            name="Test Progeny",
            birth_date="1995-05-15",
            birth_time="10:30",
            location="Jaipur, Rajasthan",
            year=1995,
            month=5,
            day=15,
            hour=10,
            minute=30,
            latitude=26.9196,
            longitude=75.7878,
            timezone_name="Asia/Kolkata",
        )
        report = _calculate_birth_report(details)

        # Progeny analysis verification
        self.assertIn("progeny_analysis", report)
        prog = report["progeny_analysis"]
        self.assertIn("child_counts", prog)
        self.assertGreater(prog["child_counts"]["estimated_total"], 0)
        self.assertIn("estimated_sons", prog["child_counts"])
        self.assertIn("estimated_daughters", prog["child_counts"])
        self.assertIn("timing_windows", prog)
        self.assertGreater(len(prog["timing_windows"]), 0)
        for win in prog["timing_windows"]:
            self.assertIn("gender_prediction", win)
            self.assertIn("probability_percent", win)

        # Life domain predictions verification
        self.assertIn("life_domain_predictions", report)
        domain = report["life_domain_predictions"]
        self.assertIn("career", domain)
        self.assertIn("wealth", domain)
        self.assertIn("property_vehicle", domain)
        self.assertIn("health", domain)

        # Lal Kitab Farman verification in planet analysis
        sun_analysis = report["janam_kundali"]["planet_analysis"]["Sun"]
        self.assertIn("lal_kitab_farman", sun_analysis)
        self.assertIn("farman_title", sun_analysis["lal_kitab_farman"])
        self.assertIn("remedy_43_days", sun_analysis["lal_kitab_farman"])


if __name__ == "__main__":
    unittest.main()
