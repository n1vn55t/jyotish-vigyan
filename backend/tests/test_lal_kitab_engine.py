import re
import unittest
from datetime import date

from lalKitabEngine.engine import (
    HOUSE_ASPECTS,
    KAAL_PURUSH_HOUSES,
    PLANETS,
    RULE_DATABASE,
    build_lal_kitab_report,
)


def sample_positions(house_by_planet: dict[str, int]) -> dict[str, dict[str, float | int]]:
    return {
        planet: {
            "house": house_by_planet[planet],
            "longitude": float(index * 30),
            "house_cusp_longitude": float(index * 30),
        }
        for index, planet in enumerate(PLANETS)
    }


def json_text(value: object) -> str:
    if isinstance(value, dict):
        return " ".join(json_text(item) for item in value.values())
    if isinstance(value, (list, tuple)):
        return " ".join(json_text(item) for item in value)
    return value if isinstance(value, str) else ""


class LalKitabEngineTests(unittest.TestCase):
    def test_running_age_advances_on_birth_month_and_day(self) -> None:
        positions = sample_positions(dict(zip(PLANETS, range(1, 10))))
        cases = (
            (date(2026, 1, 1), 26),
            (date(2026, 11, 14), 26),
            (date(2026, 11, 15), 27),
            (date(2026, 11, 16), 27),
        )
        for current_date, expected_age in cases:
            with self.subTest(current_date=current_date):
                report = build_lal_kitab_report(
                    positions,
                    birth_date=date(2000, 11, 15),
                    current_date=current_date,
                )
                self.assertEqual(
                    report["varshphal_kundali"]["running_age"],
                    expected_age,
                )

    def test_selected_varshphal_age_updates_the_annual_rotation(self) -> None:
        positions = sample_positions(dict(zip(PLANETS, range(1, 10))))
        report = build_lal_kitab_report(
            positions,
            birth_date=date(2000, 11, 15),
            current_date=date(2026, 11, 14),
            varshphal_age=28,
        )
        self.assertEqual(report["varshphal_kundali"]["running_age"], 28)
        self.assertEqual(report["varshphal_kundali"]["house_shift"], 3)
        self.assertEqual(report["varshphal_kundali"]["cycle_year"], 4)
        self.assertEqual(
            report["varshphal_kundali"]["planetary_positions"]["Sun"]["house"],
            4,
        )

    def test_chakkar_block_boundaries_and_35_year_repeat(self) -> None:
        positions = sample_positions(dict(zip(PLANETS, range(1, 10))))
        cases = (
            (1, 1, 1, "Saturn", 5),
            (6, 1, 6, "Saturn", 0),
            (7, 1, 7, "Rahu", 5),
            (12, 1, 12, "Rahu", 0),
            (13, 1, 13, "Ketu", 2),
            (15, 1, 15, "Ketu", 0),
            (16, 1, 16, "Jupiter", 5),
            (21, 1, 21, "Jupiter", 0),
            (22, 1, 22, "Sun", 1),
            (23, 1, 23, "Sun", 0),
            (24, 1, 24, "Moon", 0),
            (25, 1, 25, "Venus", 2),
            (27, 1, 27, "Venus", 0),
            (28, 1, 28, "Mars", 5),
            (33, 1, 33, "Mars", 0),
            (34, 1, 34, "Mercury", 1),
            (35, 1, 35, "Mercury", 0),
            (36, 2, 1, "Saturn", 5),
            (70, 2, 35, "Mercury", 0),
        )
        for age, cycle_number, cycle_year, planet, years_remaining in cases:
            with self.subTest(age=age):
                report = build_lal_kitab_report(
                    positions,
                    birth_date=date(2000, 1, 1),
                    current_date=date(2026, 1, 1),
                    varshphal_age=age,
                )
                chakkar = report["chakkar_info"]
                self.assertEqual(chakkar["cycle_number"], cycle_number)
                self.assertEqual(chakkar["cycle_year"], cycle_year)
                self.assertEqual(chakkar["ruling_planet"], planet)
                self.assertEqual(chakkar["years_remaining_in_block"], years_remaining)
                self.assertEqual(
                    chakkar["chart_status"]["janam"]["status"],
                    report["janam_kundali"]["planet_analysis"][planet]["status"],
                )
                self.assertEqual(
                    chakkar["chart_status"]["varshphal"]["status"],
                    report["varshphal_kundali"]["planet_analysis"][planet]["status"],
                )

    def test_rule_database_has_every_planet_house_and_state(self) -> None:
        rules = RULE_DATABASE["planet_house_rules"]
        self.assertEqual(set(rules), set(PLANETS))
        total = len(PLANETS) * 12
        for planet in PLANETS:
            self.assertEqual(set(rules[planet]), {str(house) for house in range(1, 13)})
            for entry in rules[planet].values():
                self.assertEqual(
                    set(entry["life_predictions"]),
                    {"career_business", "wealth_property", "health", "family_marriage"},
                )
                self.assertEqual(set(entry["remedies"]), {"SHUBH", "MANDA", "SLEEPING"})
                self.assertTrue(entry["parhez"])
                self.assertEqual(set(entry["localized"]), {"en", "hi"})
                for language in ("en", "hi"):
                    self.assertTrue(entry["localized"][language]["kya_kahta_hai"])
                    self.assertEqual(
                        set(entry["localized"][language]["kya_hoga"]),
                        {"career_business", "wealth_property", "health", "family_marriage"},
                    )
                hindi_text = json_text(entry["localized"]["hi"])
                self.assertIsNone(re.search(r"[A-Za-z]", hindi_text))
        for language in ("en", "hi"):
            for category in ("career_business", "wealth_property", "health", "family_marriage"):
                texts = {
                    entry["localized"][language]["kya_hoga"][category]
                    for houses_by_number in rules.values()
                    for entry in houses_by_number.values()
                }
                self.assertEqual(len(texts), total)
    def test_supplied_house_aspect_table_is_used(self) -> None:
        self.assertEqual(HOUSE_ASPECTS[1], (7,))
        self.assertEqual(HOUSE_ASPECTS[3], (9, 11))
        self.assertEqual(HOUSE_ASPECTS[12], (6, 8))

    def test_kaal_purush_mapping_covers_all_signs_and_lords(self) -> None:
        self.assertEqual(len(KAAL_PURUSH_HOUSES), 12)
        self.assertEqual(KAAL_PURUSH_HOUSES[1], {"sign": "Aries", "lord": "Mars"})
        self.assertEqual(KAAL_PURUSH_HOUSES[12], {"sign": "Pisces", "lord": "Jupiter"})

    def test_report_contains_natal_annual_rins_predictions_and_remedies(self) -> None:
        houses = dict(zip(PLANETS, range(1, 10)))
        report = build_lal_kitab_report(
            sample_positions(houses),
            birth_date=date(2000, 1, 1),
            current_date=date(2026, 1, 1),
        )
        self.assertEqual(set(report["janam_kundali"]["planetary_positions"]), set(PLANETS))
        self.assertEqual(report["varshphal_kundali"]["running_age"], 27)
        self.assertEqual(report["varshphal_kundali"]["house_shift"], 2)
        rotation = report["varshphal_kundali"]["rotation"]
        self.assertEqual(len(rotation["matrix"]), 12)
        self.assertEqual(rotation["active_matrix_row"]["cycle_year"], 3)
        self.assertEqual(rotation["active_matrix_row"]["natal_to_varshphal"]["1"], 3)
        self.assertEqual(len(report["planet_analysis"]), 9)
        self.assertEqual(len(report["life_predictions"]), 18)
        self.assertEqual(len(report["prioritized_remedies"]), 18)
        self.assertTrue(report["life_predictions"][0]["localized"]["hi"]["kya_kahta_hai"])
        self.assertTrue(report["life_predictions"][0]["conditional_triggers"])
        self.assertTrue(report["prioritized_remedies"][0]["localized"]["hi"]["upay"]["action"])
        self.assertIn("andhi_teva", report["special_tev"])
        self.assertIn("dharmi_teva", report["special_tev"])

    def test_rin_reports_the_positions_that_triggered_its_rule(self) -> None:
        houses = dict(zip(PLANETS, range(1, 10)))
        houses.update({"Sun": 9, "Jupiter": 9, "Saturn": 5})
        report = build_lal_kitab_report(
            sample_positions(houses),
            birth_date=date(2000, 1, 1),
            current_date=date(2026, 1, 1),
        )
        pitru_rin = next(rin for rin in report["karmic_rins"] if rin["name"] == "Pitru Rin")
        self.assertEqual(
            pitru_rin["matched_positions"],
            ["Sun in house 9", "Jupiter in house 9", "Saturn in house 5", "Ketu in house 9"],
        )

    def test_each_rin_detector_uses_its_house_and_planet_conditions(self) -> None:
        cases = {
            "Pitru Rin": {"Sun": 9, "Saturn": 5},
            "Matru Rin": {"Moon": 4, "Saturn": 8},
            "Stri Rin": {"Venus": 6},
            "Bhratri Rin": {"Mars": 3},
            "Kanya Rin": {"Mercury": 6, "Saturn": 6},
            "Agyat Rin": {"Ketu": 8},
        }
        for expected_name, updates in cases.items():
            with self.subTest(rin=expected_name):
                houses = dict(zip(PLANETS, range(1, 10)))
                houses.update(updates)
                report = build_lal_kitab_report(
                    sample_positions(houses),
                    birth_date=date(2000, 1, 1),
                    current_date=date(2026, 1, 1),
                )
                matched = {
                    item["name"]: item
                    for item in report["karmic_rins"]
                }
                self.assertIn(expected_name, matched)
                self.assertTrue(matched[expected_name]["matched_positions"])

    def test_matru_rin_requires_house_specific_combination(self) -> None:
        houses = dict(zip(PLANETS, range(1, 10)))
        houses.update({"Moon": 2, "Saturn": 2})
        report = build_lal_kitab_report(
            sample_positions(houses),
            birth_date=date(2000, 1, 1),
            current_date=date(2026, 1, 1),
        )
        self.assertNotIn(
            "Matru Rin",
            {rin["name"] for rin in report["karmic_rins"]},
        )

    def test_adharmi_teva_reports_triggering_planets(self) -> None:
        houses = {planet: 1 for planet in PLANETS}
        houses["Saturn"] = 9
        report = build_lal_kitab_report(
            sample_positions(houses),
            birth_date=date(2000, 1, 1),
            current_date=date(2026, 1, 1),
        )
        adharmi = report["special_tev"]["adharmi_teva"]
        self.assertTrue(adharmi["detected"])
        self.assertIn("Saturn", adharmi["planets"])

    def test_andhi_teva_requires_all_angular_houses_to_be_empty(self) -> None:
        houses = {planet: 2 for planet in PLANETS}
        report = build_lal_kitab_report(
            sample_positions(houses),
            birth_date=date(2000, 1, 1),
            current_date=date(2026, 1, 1),
        )
        self.assertTrue(report["special_tev"]["andhi_teva"]["detected"])
        self.assertEqual(report["special_tev"]["andhi_teva"]["occupied_angular_houses"], [])

    def test_house_ten_enemy_pair_activates_andhi_teva(self) -> None:
        houses = {planet: 2 for planet in PLANETS}
        houses.update({"Sun": 10, "Saturn": 10})
        report = build_lal_kitab_report(
            sample_positions(houses),
            birth_date=date(2000, 1, 1),
            current_date=date(2026, 1, 1),
        )
        andhi = report["special_tev"]["andhi_teva"]
        self.assertTrue(andhi["detected"])
        self.assertEqual(andhi["blind_house_ten_pairs"], [["Sun", "Saturn"]])
        self.assertEqual(andhi["localized_cause"]["hi"], "परस्पर शत्रु ग्रह दशम भाव में स्थित हैं।")

    def test_sleeping_dharmi_and_prioritized_states(self) -> None:
        houses = {planet: 8 for planet in PLANETS}
        houses["Saturn"] = 11
        houses["Rahu"] = 4
        houses["Ketu"] = 4
        houses["Moon"] = 4
        report = build_lal_kitab_report(
            sample_positions(houses),
            birth_date=date(2000, 1, 1),
            current_date=date(2026, 1, 1),
        )
        self.assertEqual(report["planet_analysis"]["Sun"]["status"], "SLEEPING")
        self.assertEqual(report["planet_analysis"]["Saturn"]["status"], "DHARMI")
        self.assertEqual(report["planet_analysis"]["Rahu"]["status"], "DHARMI")
        self.assertTrue(report["special_tev"]["dharmi_teva"]["detected"])
        priorities = [item["priority"] for item in report["prioritized_remedies"]]
        self.assertEqual(priorities, sorted(priorities))

    def test_planet_badges_include_pakka_bali_and_blind_flags(self) -> None:
        houses = {planet: 2 for planet in PLANETS}
        houses.update({"Sun": 1, "Saturn": 7, "Mars": 10})
        report = build_lal_kitab_report(
            sample_positions(houses),
            birth_date=date(2000, 1, 1),
            current_date=date(2026, 1, 1),
        )
        analysis = report["planet_analysis"]
        self.assertTrue(analysis["Sun"]["is_pakka_ghar"])
        self.assertTrue(analysis["Mars"]["is_bali"])
        self.assertTrue(analysis["Sun"]["is_andha"])
        self.assertIn("ANDHA_GRAH", {badge["code"] for badge in analysis["Sun"]["localized_badges"]})
        self.assertTrue(all(set(badge) == {"code", "en", "hi"} for badge in analysis["Sun"]["localized_badges"]))

    def test_report_exposes_structured_house_interactions(self) -> None:
        houses = {planet: 2 for planet in PLANETS}
        houses.update({"Sun": 1, "Saturn": 7})
        report = build_lal_kitab_report(
            sample_positions(houses),
            birth_date=date(2000, 1, 1),
            current_date=date(2026, 1, 1),
        )
        clash = next(
            item for item in report["aspects_and_clashes"]
            if item["source_planet"] == "Sun" and item["target_planet"] == "Saturn"
        )
        self.assertEqual(clash["interaction_type"], "CLASH")
        self.assertEqual(clash["source_house"], 1)
        self.assertEqual(clash["target_house"], 7)
        self.assertIn("hi", clash["localized"]["impact"])

    def test_full_aspect_between_enemy_planets_is_a_takkar(self) -> None:
        houses = {planet: 1 for planet in PLANETS}
        houses.update({"Mars": 3, "Mercury": 11})
        report = build_lal_kitab_report(
            sample_positions(houses),
            birth_date=date(2000, 1, 1),
            current_date=date(2026, 1, 1),
        )
        clash = next(
            item for item in report["aspects_and_clashes"]
            if item["source_planet"] == "Mars" and item["target_planet"] == "Mercury"
        )
        self.assertEqual(clash["interaction_type"], "CLASH")
        self.assertEqual(clash["strength_percent"], 100)

    def test_muntha_and_quarterly_house_timeline_follow_selected_age(self) -> None:
        report = build_lal_kitab_report(
            sample_positions(dict(zip(PLANETS, range(1, 10)))),
            birth_date=date(2000, 1, 1),
            current_date=date(2026, 1, 1),
            varshphal_age=27,
            ascendant=30.0,
        )
        muntha = report["varshphal_kundali"]["muntha"]
        self.assertEqual(muntha["sign_number"], 4)
        self.assertEqual(muntha["house"], 3)
        self.assertEqual(muntha["lord"], "Moon")
        self.assertEqual(len(muntha["quarterly_house_activation"]), 4)
        self.assertEqual(muntha["quarterly_house_activation"][0]["quarter"], 1)

    def test_rins_include_bilingual_symptoms_and_year_rotations(self) -> None:
        houses = dict(zip(PLANETS, range(1, 10)))
        houses.update({"Sun": 9, "Saturn": 5})
        report = build_lal_kitab_report(
            sample_positions(houses),
            birth_date=date(2000, 1, 1),
            current_date=date(2026, 1, 1),
        )
        rin = next(item for item in report["karmic_rins"] if item["name"] == "Pitru Rin")
        self.assertEqual(rin["localized_name"]["hi"], "पितृ ऋण (Pitru Rin)")
        self.assertTrue(rin["localized"]["symptoms"]["hi"])
        self.assertTrue(rin["localized"]["family_remedy"]["hi"])
        self.assertTrue(rin["active_varshphal_years"])


if __name__ == "__main__":
    unittest.main()
