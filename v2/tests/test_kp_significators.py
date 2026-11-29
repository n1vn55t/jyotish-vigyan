import unittest

from v2.systems.kp.coordinates import kp_coordinate
from v2.systems.kp.significators import SignificatorError, houses_signified, significators

# Hand-built chart (test data only): cusps at 0, 30, ... so house n = sign n; owner of house n = lord of sign n.
CUSPS = [30.0 * i for i in range(12)]
LON = {"Sun": 100.0, "Moon": 10.0, "Mars": 205.0, "Mercury": 70.0, "Jupiter": 255.0, "Venus": 300.0,
       "Saturn": 330.0, "Rahu": 160.0, "Ketu": 340.0}
# Worked by hand from the star table:
#   star lords: Sun Saturn(Pushya) | Moon Ketu(Ashwini) | Mars Jupiter(Vishakha) | Mercury Rahu(Ardra)
#               Jupiter Venus(P.Ashadha) | Venus Mars(Dhanishta) | Saturn Jupiter(P.Bhadrapada)
#               Rahu Moon(Hasta) | Ketu Saturn(U.Bhadrapada)
#   houses: Sun 4, Moon 1, Mars 7, Mercury 3, Jupiter 9, Venus 11, Saturn 12, Rahu 6, Ketu 12
R = significators(LON, CUSPS)


class Setup(unittest.TestCase):
    def test_hand_worked_stars(self):
        for p, lord in {"Sun": "Saturn", "Moon": "Ketu", "Mars": "Jupiter", "Mercury": "Rahu", "Jupiter": "Venus",
                        "Venus": "Mars", "Saturn": "Jupiter", "Rahu": "Moon", "Ketu": "Saturn"}.items():
            self.assertEqual(kp_coordinate(LON[p])["star_lord"], lord, p)


class PlanetLevels(unittest.TestCase):
    def test_moon(self):
        m = R["planets"]["Moon"]
        # level1 house of star lord Ketu = 12; level2 own house 1; level3 houses owned by Ketu = none;
        # level4 houses owned by Moon (Cancer = 4).
        self.assertEqual(m["levels"], {1: [12], 2: [1], 3: [], 4: [4]})
        self.assertEqual(houses_signified(m), [12, 1, 4])
        self.assertTrue(m["self_strong"] is False)  # Rahu sits in Moon's star (Hasta)

    def test_mars_owns_two_houses(self):
        # Mars in Vishakha (Jupiter star, Jupiter in 9); Jupiter owns 9 and 12; Mars owns 1 and 8.
        self.assertEqual(R["planets"]["Mars"]["levels"], {1: [9], 2: [7], 3: [9, 12], 4: [1, 8]})

    def test_self_strong_when_nobody_in_star(self):
        # Nobody has Mercury as star lord in this chart, and nobody is in Sun's star (Krittika/U.Phalguni/U.Ashadha).
        self.assertTrue(R["planets"]["Mercury"]["self_strong"])
        self.assertTrue(R["planets"]["Sun"]["self_strong"])
        self.assertFalse(R["planets"]["Saturn"]["self_strong"])  # Sun and Ketu are in Saturn's star

    def test_node_owns_nothing_and_has_agency(self):
        rahu = R["planets"]["Rahu"]
        self.assertEqual(rahu["owns"], [])
        # Rahu in Virgo (sign lord Mercury); conjoined: none; aspected by Moon? Moon 7th from Aries = Libra: no.
        # Aspectors of Virgo: Saturn 7th from Pisces = Virgo.
        self.assertEqual(rahu["agency"]["agents"], ["Mercury", "Saturn"])
        own = houses_signified(rahu, include_agency=False)
        self.assertEqual(own, [1, 6, 4])  # star lord Moon sits in 1; Rahu in 6; Moon owns Cancer = 4; Rahu owns none
        self.assertGreater(len(houses_signified(rahu)), len(own))
        self.assertNotIn("agency", R["planets"]["Moon"])


class HouseSignificators(unittest.TestCase):
    def test_house_7(self):
        h = R["houses"][7]
        self.assertEqual(h["owner"], "Venus")
        self.assertEqual(h["B"], ["Mars"])                 # occupant
        self.assertEqual(h["A"], ["Venus"])                # in Mars's star
        self.assertEqual(h["C"], ["Jupiter"])              # Jupiter is in Venus's star
        self.assertEqual(h["D"], ["Venus"])
        # E: planets aspecting A-D members: Moon (7th from Aries -> Mars), Saturn and Mercury (-> Jupiter).
        self.assertEqual(h["E"], ["Mercury", "Moon", "Saturn"])

    def test_order_strongest_first_and_roles_kept(self):
        o = R["houses"][7]["ordered"]
        self.assertEqual([x["planet"] for x in o][:3], ["Venus", "Mars", "Jupiter"])
        self.assertEqual(o[0]["roles"], ["A", "D"])        # Venus is both A and D

    def test_empty_house_has_no_A_or_B(self):
        h = R["houses"][2]  # nobody occupies house 2
        self.assertEqual((h["A"], h["B"]), ([], []))
        self.assertEqual(h["D"], ["Venus"])  # Taurus, lord Venus


class Guards(unittest.TestCase):
    def test_sub_lord_mode_is_explicit_error(self):
        with self.assertRaises(SignificatorError):
            significators(LON, CUSPS, use_sub_lord=True)

    def test_needs_all_nine(self):
        with self.assertRaises(SignificatorError):
            significators({k: v for k, v in LON.items() if k != "Ketu"}, CUSPS)

    def test_sensitivity(self):  # moving the Moon into another star changes what it signifies
        other = dict(LON, Moon=100.0)
        self.assertNotEqual(significators(other, CUSPS)["planets"]["Moon"]["levels"], R["planets"]["Moon"]["levels"])


if __name__ == "__main__":
    unittest.main()
