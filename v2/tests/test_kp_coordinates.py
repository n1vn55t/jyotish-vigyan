import unittest
from fractions import Fraction

from v2.systems.kp.coordinates import KPError, TABLE, kp_coordinate

ARCMIN = Fraction(1, 60)
# Sub spans in arcminutes, worked by hand from 800' x years / 120.
SUB_MIN = {"Ketu": Fraction(140, 3), "Venus": Fraction(400, 3), "Sun": Fraction(40), "Moon": Fraction(200, 3),
           "Mars": Fraction(140, 3), "Rahu": Fraction(120), "Jupiter": Fraction(320, 3),
           "Saturn": Fraction(380, 3), "Mercury": Fraction(340, 3)}


class Table(unittest.TestCase):
    def test_249_rows_exactly_360_degrees_contiguous(self):
        self.assertEqual(len(TABLE), 249)
        self.assertEqual(sum(r["end"] - r["start"] for r in TABLE), 360)
        self.assertEqual(TABLE[0]["start"], 0)
        self.assertEqual(TABLE[-1]["end"], 360)
        for a, b in zip(TABLE, TABLE[1:]):
            self.assertEqual(a["end"], b["start"])

    def test_six_subs_straddle_signs_and_every_sign_boundary_is_a_row_boundary(self):
        split = [r for r in TABLE if (r["start"], r["end"]) != (r["sub_start"], r["sub_end"])]
        self.assertEqual(len(split), 12)  # 6 straddling subs, 2 rows each
        starts = {r["start"] for r in TABLE}
        self.assertTrue(all(Fraction(30 * k) in starts for k in range(12)))

    def test_no_row_crosses_a_sign(self):
        for r in TABLE:
            self.assertEqual(int(r["start"] // 30), int((r["end"] - Fraction(1, 10**9)) // 30))

    def test_sub_spans_match_hand_arithmetic(self):
        for r in TABLE:
            if (r["start"], r["end"]) == (r["sub_start"], r["sub_end"]):
                self.assertEqual((r["end"] - r["start"]) / ARCMIN, SUB_MIN[r["sub_lord"]])


class Lookup(unittest.TestCase):
    def test_start_of_zodiac(self):
        c = kp_coordinate(0.0)
        self.assertEqual((c["sign"], c["star"], c["star_lord"], c["sub_lord"], c["sub_sub_lord"]),
                         (1, "Ashwini", "Ketu", "Ketu", "Ketu"))

    def test_first_sub_boundary_is_46m40s(self):
        before, after = kp_coordinate(46 / 60 + 39 / 3600), kp_coordinate(46 / 60 + 41 / 3600)
        self.assertEqual(before["sub_lord"], "Ketu")
        self.assertEqual(after["sub_lord"], "Venus")  # Ashwini: Ketu 0-0d46'40", then Venus to 3d00'

    def test_sub_sub_lord_hand_case(self):
        # Ke-Ve sub spans 46'40"..3d00' (133'20"). Its first sub-sub is Venus (the sub lord's own),
        # of length 133'20" x 20/120 = 22'13.3".
        c = kp_coordinate(46 / 60 + 40 / 3600 + 60 / 3600)  # 1' into the sub
        self.assertEqual((c["sub_lord"], c["sub_sub_lord"]), ("Venus", "Venus"))
        c = kp_coordinate(3 - 1 / 60)  # last minute of the sub: last in the order from Venus is Ketu
        self.assertEqual((c["sub_lord"], c["sub_sub_lord"]), ("Venus", "Ketu"))

    def test_star_lord_repeats_every_nine_nakshatras_and_sign_lords(self):
        self.assertEqual(kp_coordinate(120.0)["star_lord"], "Ketu")   # Magha
        self.assertEqual(kp_coordinate(120.0)["star"], "Magha")
        self.assertEqual(kp_coordinate(359.99)["star"], "Revati")
        self.assertEqual(kp_coordinate(359.99)["star_lord"], "Mercury")
        self.assertEqual(kp_coordinate(100.0)["sign_lord"], "Moon")   # Cancer

    def test_wraps_360(self):
        self.assertEqual(kp_coordinate(360.0 + 5), kp_coordinate(5.0))
        self.assertEqual(kp_coordinate(-5.0), kp_coordinate(355.0))

    def test_sign_boundary_is_exact(self):
        self.assertEqual(kp_coordinate(30.0)["sign"], 2)
        self.assertEqual(kp_coordinate(29.9999999)["sign"], 1)
        # Krittika (26d40'..40d) straddles Aries/Taurus: one sub, one lord, on both sides of the sign line.
        self.assertEqual(kp_coordinate(29.9999999)["sub_lord"], kp_coordinate(30.0)["sub_lord"])
        self.assertEqual(kp_coordinate(29.9999999)["star"], kp_coordinate(30.0)["star"])

    def test_invalid_input_errors(self):
        for bad in (float("nan"), float("inf")):
            with self.assertRaises(KPError):
                kp_coordinate(bad)

    def test_every_degree_returns_complete_record(self):
        for k in range(0, 3600):
            c = kp_coordinate(k / 10)
            self.assertTrue(all(c[x] for x in ("sign_lord", "star_lord", "sub_lord", "sub_sub_lord")))


if __name__ == "__main__":
    unittest.main()
