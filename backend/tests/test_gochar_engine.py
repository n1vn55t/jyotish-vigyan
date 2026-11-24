import unittest
from datetime import datetime, timezone

from gochar_engine import (
    _moon_gochar_status,
    _sade_sati_dhaiya,
    build_gochar_analysis,
)
from lalKitabEngine.engine import PLANETS, _analyze_planets


def chart_data(houses: dict[str, int] | None = None):
    houses = houses or {}
    positions = {
        planet: {
            "house": houses.get(planet, 3),
            "longitude": float(houses.get(planet, 3)),
        }
        for planet in PLANETS
    }
    analysis, _ = _analyze_planets(positions)
    return positions, analysis


class GocharTests(unittest.TestCase):
    def test_sade_sati_dhaiya_positions_and_inactive_distance(self) -> None:
        _, natal_analysis = chart_data()
        cases = {
            4: ("SADE_SATI", "RISING"),
            5: ("SADE_SATI", "PEAK"),
            6: ("SADE_SATI", "SETTING"),
            8: ("DHAIYA", "KANTAKA"),
            12: ("DHAIYA", "ASHTAMA"),
            7: ("INACTIVE", None),
        }
        for saturn_sign, expected in cases.items():
            with self.subTest(saturn_sign=saturn_sign):
                result = _sade_sati_dhaiya(5, saturn_sign, natal_analysis, 2)
                self.assertEqual((result["classification"], result["phase"]), expected)
                if expected[0] == "INACTIVE":
                    self.assertGreaterEqual(
                        result["next_dhaiya_or_sade_sati"]["signs_until"],
                        1,
                    )

    def test_moon_gochar_favorable_vedha_and_exemptions(self) -> None:
        transits = {planet: {"moon_house": 7} for planet in PLANETS}
        transits["Saturn"]["moon_house"] = 12
        self.assertEqual(
            _moon_gochar_status("Jupiter", 2, transits)[0],
            "VEDHA_OBSTRUCTED",
        )
        self.assertEqual(
            _moon_gochar_status("Jupiter", 1, transits)[0],
            "UNFAVORABLE",
        )

        transits["Saturn"]["moon_house"] = 12
        self.assertEqual(
            _moon_gochar_status("Sun", 3, transits)[0],
            "FAVORABLE",
        )
        transits["Saturn"]["moon_house"] = 8
        transits["Mercury"]["moon_house"] = 9
        self.assertEqual(
            _moon_gochar_status("Moon", 3, transits)[0],
            "FAVORABLE",
        )

    def test_retrograde_nodes_and_saturn_rashi_ingress_egress(self) -> None:
        natal_positions, natal_analysis = chart_data()
        varshphal_positions, varshphal_analysis = chart_data()
        result = build_gochar_analysis(
            transit_datetime=datetime(2025, 8, 1, 12, tzinfo=timezone.utc),
            natal_moon_longitude=90.0,
            natal_ascendant_sign=1,
            varshphal_ascendant_sign=2,
            natal_positions=natal_positions,
            natal_analysis=natal_analysis,
            varshphal_positions=varshphal_positions,
            varshphal_analysis=varshphal_analysis,
        )
        by_planet = {item["planet"]: item for item in result["planet_transits"]}
        self.assertTrue(by_planet["Rahu"]["retrograde"])
        self.assertTrue(by_planet["Ketu"]["retrograde"])
        self.assertTrue(by_planet["Saturn"]["retrograde"])
        self.assertLess(by_planet["Saturn"]["speed_degrees_per_day"], 0)
        interval = result["sade_sati_dhaiya"]["current_rashi_transit"]
        self.assertIsNotNone(interval["entry_datetime_utc"])
        self.assertIsNotNone(interval["exit_datetime_utc"])
        self.assertEqual(interval["precision"].startswith("Boundary bisected"), True)

    def test_overlay_double_triggers_takkar_jagana_and_filtered_remedies(self) -> None:
        from lalKitabEngine.engine import build_transit_lal_kitab_overlay

        natal_positions, natal_analysis = chart_data({
            "Sun": 4, "Moon": 7, "Mars": 5, "Mercury": 6,
            "Jupiter": 8, "Venus": 9, "Saturn": 10, "Rahu": 11, "Ketu": 12,
        })
        natal_analysis["Moon"]["status"] = "SLEEPING"
        varshphal_positions, varshphal_analysis = chart_data({
            planet: (4 if planet == "Sun" else 3) for planet in PLANETS
        })
        transits = {
            planet: {
                "planet": planet,
                "janam_house": 2,
                "varshphal_house": 5,
                "moon_house": 3,
            }
            for planet in PLANETS
        }
        transits["Sun"]["janam_house"] = 4
        transits["Sun"]["varshphal_house"] = 4
        transits["Venus"]["janam_house"] = 4
        transits["Mars"]["janam_house"] = 1
        result = build_transit_lal_kitab_overlay(
            transits,
            natal_positions,
            natal_analysis,
            varshphal_positions,
            varshphal_analysis,
        )
        by_planet = {item["planet"]: item for item in result["planet_transits"]}
        self.assertTrue(by_planet["Sun"]["double_trigger"])
        self.assertIn("Sun", by_planet["Venus"]["takkar_targets"])
        self.assertIn("Moon", by_planet["Mars"]["jagana_targets"])
        remedy_planets = {
            item["transiting_planet"] for item in result["transit_remedies"]
        }
        self.assertEqual(remedy_planets, {"Sun", "Venus", "Mars"})
        self.assertTrue(all(item["duration_days"] == 43 for item in result["transit_remedies"]))


if __name__ == "__main__":
    unittest.main()
