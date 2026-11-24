"""Unit tests for Vedic Graha Drishti and Lal Kitab Bhav Drishti Coexistence."""

import unittest
from balabal_yoga_engine import (
    GRAHA_DRISHTI_OFFSETS,
    get_graha_drishti_target_houses,
    calculate_graha_drishti_details,
    calculate_drishti_modifier_on_planet,
    _vedic_graha_aspects_and_clashes,
)
from lalKitabEngine.engine import HOUSE_ASPECTS, _analyze_planets, PLANETS


class TestGrahaDrishti(unittest.TestCase):
    def test_mandatory_planet_aspect_targets(self):
        """
        Verify exact target houses specified in mandatory verification requirements:
        - Mars in House 2 -> aspects [5, 8, 9]
        - Mars in House 10 -> aspects [1, 4, 5]
        - Jupiter in House 1 -> aspects [5, 7, 9]
        - Saturn in House 11 -> aspects [1, 5, 8]
        - Sun/Moon/Mercury/Venus in House 3 -> aspects [9]
        """
        # 1. Mars in House 2 -> [5, 8, 9]
        mars_h2 = get_graha_drishti_target_houses("Mars", 2)
        self.assertEqual(mars_h2, [5, 8, 9])

        # 2. Mars in House 10 -> [1, 4, 5]
        mars_h10 = get_graha_drishti_target_houses("Mars", 10)
        self.assertEqual(mars_h10, [1, 4, 5])

        # 3. Jupiter in House 1 -> [5, 7, 9]
        jup_h1 = get_graha_drishti_target_houses("Jupiter", 1)
        self.assertEqual(jup_h1, [5, 7, 9])

        # 4. Saturn in House 11 -> [1, 5, 8]
        sat_h11 = get_graha_drishti_target_houses("Saturn", 11)
        self.assertEqual(sat_h11, [1, 5, 8])

        # 5. Sun / Moon / Mercury / Venus in House 3 -> [9]
        for p in ["Sun", "Moon", "Mercury", "Venus"]:
            self.assertEqual(get_graha_drishti_target_houses(p, 3), [9])

    def test_canonical_graha_drishti_offsets(self):
        """Verify GRAHA_DRISHTI_OFFSETS matches Vedic canonical specifications."""
        self.assertEqual(GRAHA_DRISHTI_OFFSETS["Sun"], [7])
        self.assertEqual(GRAHA_DRISHTI_OFFSETS["Moon"], [7])
        self.assertEqual(GRAHA_DRISHTI_OFFSETS["Mars"], [4, 7, 8])
        self.assertEqual(GRAHA_DRISHTI_OFFSETS["Mercury"], [7])
        self.assertEqual(GRAHA_DRISHTI_OFFSETS["Jupiter"], [5, 7, 9])
        self.assertEqual(GRAHA_DRISHTI_OFFSETS["Venus"], [7])
        self.assertEqual(GRAHA_DRISHTI_OFFSETS["Saturn"], [3, 7, 10])
        self.assertEqual(GRAHA_DRISHTI_OFFSETS["Rahu"], [5, 7, 9])
        self.assertEqual(GRAHA_DRISHTI_OFFSETS["Ketu"], [5, 7, 9])

    def test_graha_drishti_details_formatting(self):
        """Verify detailed Graha Drishti formatting in Hindi and English."""
        details = calculate_graha_drishti_details("Mars", 2)
        self.assertEqual(details["target_houses"], [5, 8, 9])
        self.assertIn("भाव 5 (4थी दृष्टि)", details["summary_hi"])
        self.assertIn("भाव 8 (7वीं दृष्टि)", details["summary_hi"])
        self.assertIn("भाव 9 (8वीं दृष्टि)", details["summary_hi"])
        self.assertIn("House 5 (4th aspect)", details["summary_en"])

        sat_details = calculate_graha_drishti_details("Saturn", 11)
        self.assertEqual(sat_details["target_houses"], [1, 5, 8])
        self.assertIn("भाव 1 (3री दृष्टि)", sat_details["summary_hi"])
        self.assertIn("भाव 5 (7वीं दृष्टि)", sat_details["summary_hi"])
        self.assertIn("भाव 8 (10वीं दृष्टि)", sat_details["summary_hi"])

    def test_aspect_modifier_calculation(self):
        """Verify that Jupiter awards benefic points and Saturn/Mars impose malefic penalties."""
        houses_map = {
            "Sun": 1,
            "Jupiter": 5,   # Jupiter in 5 aspects 9, 11, 1 (hits Sun in 1!)
            "Saturn": 7,    # Saturn in 7 aspects 9, 1, 4 (hits Sun in 1!)
            "Moon": 4,
            "Mars": 10,     # Mars in 10 aspects 1, 4, 5 (hits Sun in 1!)
            "Mercury": 2,
            "Venus": 8,
            "Rahu": 9,
            "Ketu": 3,
        }
        mod_pts, badges, details = calculate_drishti_modifier_on_planet("Sun", 1, houses_map)
        # Sun in 1 receives:
        # Jupiter from 5 (9th aspect): +5
        # Saturn from 7 (7th aspect): -4
        # Mars from 10 (4th aspect): -4
        self.assertIn("Jupiter", [p["planet"] for p in details["aspecting_planets"]])
        self.assertIn("Saturn", [p["planet"] for p in details["aspecting_planets"]])
        self.assertIn("Mars", [p["planet"] for p in details["aspecting_planets"]])
        self.assertTrue(any("गुरु" in b for b in badges))
        self.assertTrue(any("शनि" in b for b in badges))

    def test_vedic_and_lal_kitab_coexistence(self):
        """Verify both Vedic and Lal Kitab aspects exist without overwriting each other."""
        positions = {
            "Sun": {"house": 1},
            "Moon": {"house": 4},
            "Mars": {"house": 2},
            "Mercury": {"house": 3},
            "Jupiter": {"house": 5},
            "Venus": {"house": 7},
            "Saturn": {"house": 11},
            "Rahu": {"house": 12},
            "Ketu": {"house": 6},
        }
        analysis, aspects = _analyze_planets(positions)

        for p in PLANETS:
            self.assertIn("graha_drishti", analysis[p])
            self.assertIn("lal_kitab_bhav_drishti", analysis[p])
            # Check Mars
            if p == "Mars":
                self.assertEqual(analysis[p]["graha_drishti"]["target_houses"], [5, 8, 9])
                # Lal Kitab house 2 aspects house 6
                self.assertEqual(analysis[p]["lal_kitab_bhav_drishti"]["target_houses"], [6])

        # Vedic interactions
        vedic_interactions = _vedic_graha_aspects_and_clashes(positions)
        self.assertTrue(len(vedic_interactions) > 0)
        for vi in vedic_interactions:
            self.assertEqual(vi["drishti_category"], "GRAHA_DRISHTI")
            self.assertIn(vi["offset"], GRAHA_DRISHTI_OFFSETS[vi["source_planet"]])


if __name__ == "__main__":
    unittest.main()
