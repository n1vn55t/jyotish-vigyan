import unittest

from lalKitabEngine.engine import PLANETS, _analyze_planets
from matching_engine import build_matching_report


def make_chart(
    houses: dict[str, int],
    *,
    ascendant_sign: int = 1,
    moon_longitude: float = 91.0,
    sign_overrides: dict[str, int] | None = None,
) -> dict:
    positions = {}
    for planet in PLANETS:
        house = houses.get(planet, 3)
        sign = (ascendant_sign + house - 2) % 12 + 1
        if sign_overrides and planet in sign_overrides:
            sign = sign_overrides[planet]
        longitude = (sign - 1) * 30.0 + 1.0
        if planet == "Moon":
            longitude = moon_longitude
            sign = int(longitude // 30.0) + 1
            house = (sign - ascendant_sign) % 12 + 1
        positions[planet] = {
            "house": house,
            "longitude": longitude,
            "sign": sign,
        }
    analysis, _ = _analyze_planets(positions)
    return {
        "planetary_positions": positions,
        "planet_analysis": analysis,
        "ascendant_sign": ascendant_sign,
    }


class MatchingEngineTests(unittest.TestCase):
    def test_same_moon_profile_meets_high_compatibility_tier(self) -> None:
        chart_a = make_chart({})
        chart_b = make_chart({})
        report = build_matching_report(chart_a, chart_b)
        self.assertGreaterEqual(report["ashtakoota"]["total_score"], 25)
        self.assertEqual(report["ashtakoota"]["maximum_score"], 36)
        self.assertEqual(len(report["ashtakoota"]["breakdown"]), 8)

    def test_nadi_dosha_is_flagged_and_same_rashi_exception_cancels(self) -> None:
        chart_a = make_chart({}, moon_longitude=91.0)
        same_nadi_different_rashi = make_chart({}, moon_longitude=1.0)
        report = build_matching_report(chart_a, same_nadi_different_rashi)
        self.assertTrue(report["ashtakoota"]["doshas"]["nadi"]["present"])
        self.assertFalse(report["ashtakoota"]["doshas"]["nadi"]["cancelled"])

        same_nakshatra_different_pada = make_chart({}, moon_longitude=89.0)
        cancelled = build_matching_report(chart_a, same_nakshatra_different_pada)
        self.assertTrue(cancelled["ashtakoota"]["doshas"]["nadi"]["present"])
        self.assertTrue(cancelled["ashtakoota"]["doshas"]["nadi"]["cancelled"])
        self.assertEqual(
            cancelled["ashtakoota"]["doshas"]["nadi"]["exception"],
            "Same Nakshatra with different Pada",
        )

    def test_both_manglik_charts_cancel_couple_imbalance(self) -> None:
        chart_a = make_chart({"Mars": 7})
        chart_b = make_chart({"Mars": 7})
        report = build_matching_report(chart_a, chart_b)
        self.assertTrue(report["manglik_analysis"]["partner_a"]["manglik"])
        self.assertTrue(report["manglik_analysis"]["partner_b"]["manglik"])
        self.assertTrue(report["manglik_analysis"]["both_manglik_cancellation"])

    def test_manglik_individual_cancellation_uses_mars_own_sign(self) -> None:
        chart_a = make_chart(
            {"Mars": 7},
            ascendant_sign=1,
            sign_overrides={"Mars": 1},
        )
        report = build_matching_report(chart_a, make_chart({}))
        manglik = report["manglik_analysis"]["partner_a"]
        self.assertTrue(manglik["manglik"])
        self.assertTrue(manglik["cancelled"])
        self.assertTrue(any("own sign" in item for item in manglik["cancellations"]))

    def test_manda_seventh_house_and_cross_chart_takkar_are_detected(self) -> None:
        chart_a = make_chart(
            {"Sun": 7, "Mars": 1, "Moon": 4, "Venus": 2, "Jupiter": 6,
             "Saturn": 10, "Rahu": 5, "Ketu": 11, "Mercury": 8},
        )
        chart_b = make_chart(
            {"Saturn": 1},
            ascendant_sign=7,
            sign_overrides={"Saturn": 4},
        )
        report = build_matching_report(chart_a, chart_b)
        self.assertEqual(report["lal_kitab_compatibility"]["partner_a"]["house_status"]["7"], "MANDA")
        takkar = report["lal_kitab_compatibility"]["cross_chart"]["partner_b_overlaid_on_a"]["takkar_collisions"]
        self.assertTrue(any(
            collision["pressured_planet"] == "Moon"
            and collision["incoming_planet"] == "Saturn"
            for collision in takkar
        ))
        self.assertTrue(report["lal_kitab_compatibility"]["prioritized_remedies"])


if __name__ == "__main__":
    unittest.main()
