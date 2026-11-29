import unittest
from datetime import datetime, timezone

from v2.core import ephemeris
from v2.systems.parashari.chart import (ChartError, build_chart, divisional_chart, nakshatra, sign_of,
                                        varga_sign)

DATA = __import__("v2.rules", fromlist=["load_rule"]).load_rule("vargas")["data"]


def utc(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)


class VargaFormulas(unittest.TestCase):
    """Expected signs written by hand from the BPHS rules, not from the code under test."""

    def test_navamsha_hand_cases(self):
        # (sidereal longitude, D9 sign): Aries 0 -> Aries; Aries 3d20' -> Taurus; Taurus 0 -> Capricorn;
        # Gemini 0 -> Libra; Cancer 0 -> Cancer; Pisces 29d59' (water, last part) -> Cancer+8 = Pisces;
        # Sagittarius-less check: Aries 29d59' (fire, last part) -> Aries+8 = Sagittarius.
        cases = [(0.0, 1), (3.34, 2), (30.0, 10), (60.0, 7), (90.0, 4), (359.99, 12), (29.99, 9)]  # 29.99 is Aries' last part: Aries+8 = Sagittarius
        for lon, want in cases:
            self.assertEqual(varga_sign(lon, "D9"), want, lon)

    def test_exact_boundaries_are_not_misread(self):
        # Float division once put 120.0 (start of Magha) in Ashlesha; every nakshatra start must be exact.
        for i in range(0, 27, 3):  # starts at 40*k degrees are exactly representable
            self.assertEqual(nakshatra(i * 40 / 3)["index"], i + 1, i)
        for i in range(27):  # others: just above the start (the true edge is not a float)
            self.assertEqual(nakshatra(i * 40 / 3 + 1e-9)["index"], i + 1, i)
        for sign0 in range(12):
            for v, r in DATA.items():
                for k in range(r["parts"]):
                    self.assertEqual(varga_sign(sign0 * 30 + k * 30 / r["parts"] + 1e-9, v),
                                     varga_sign(sign0 * 30 + (k + 0.5) * 30 / r["parts"], v), (v, sign0, k))

    def test_hora(self):
        self.assertEqual([varga_sign(x, "D2") for x in (1, 16, 31, 46)], [5, 4, 4, 5])

    def test_drekkana_and_chaturthamsha(self):
        self.assertEqual([varga_sign(x, "D3") for x in (5, 15, 25)], [1, 5, 9])
        self.assertEqual([varga_sign(x, "D4") for x in (1, 8, 16, 23)], [1, 4, 7, 10])

    def test_saptamsha_parity(self):
        self.assertEqual(varga_sign(1, "D7"), 1)    # odd sign, part 0 -> same sign
        self.assertEqual(varga_sign(31, "D7"), 8)   # even sign Taurus, part 0 -> 7th from it = Scorpio

    def test_dashamsha_parity(self):
        self.assertEqual(varga_sign(1, "D10"), 1)
        self.assertEqual(varga_sign(31, "D10"), 10)  # Taurus, 9th from it = Capricorn

    def test_dwadashamsha(self):
        self.assertEqual([varga_sign(x, "D12") for x in (1, 3.5, 29)], [1, 2, 12])

    def test_modality_vargas(self):
        self.assertEqual(varga_sign(1, "D16"), 1)    # Aries movable
        self.assertEqual(varga_sign(31, "D16"), 5)   # Taurus fixed -> Leo
        self.assertEqual(varga_sign(61, "D16"), 9)   # Gemini dual -> Sagittarius
        self.assertEqual(varga_sign(1, "D20"), 1)
        self.assertEqual(varga_sign(31, "D20"), 9)   # fixed -> Sagittarius
        self.assertEqual(varga_sign(61, "D20"), 5)   # dual -> Leo
        self.assertEqual(varga_sign(1, "D24"), 5)    # odd -> Leo
        self.assertEqual(varga_sign(31, "D24"), 4)   # even -> Cancer

    def test_every_boundary_changes_sign(self):
        for v, r in DATA.items():
            span = 30 / r["parts"]
            if r["parts"] == 1:
                continue
            for sign0 in range(12):
                for k in range(r["parts"] - 1):
                    edge = sign0 * 30 + (k + 1) * span
                    a, b = varga_sign(edge - 1e-6, v), varga_sign(edge + 1e-6, v)
                    if v == "D2":
                        continue
                    self.assertNotEqual(a, b, (v, sign0, k))

    def test_each_varga_covers_all_parts_evenly(self):
        for v, r in DATA.items():
            for sign0 in range(12):
                seq = [varga_sign(sign0 * 30 + (k + 0.5) * 30 / r["parts"], v) for k in range(r["parts"])]
                self.assertTrue(all(1 <= s <= 12 for s in seq))
                if r["mode"] != "table" and r["parts"] == 12:
                    self.assertEqual(sorted(seq), list(range(1, 13)))

    def test_out_of_scope_varga_errors(self):
        with self.assertRaises(ChartError):
            varga_sign(10, "D60")
        with self.assertRaises(ChartError):
            varga_sign(float("nan"), "D9")


class Nakshatra(unittest.TestCase):
    def test_hand_cases(self):
        n = nakshatra(0.0)
        self.assertEqual((n["name_en"], n["lord"], n["pada"]), ("Ashwini", "Ketu", 1))
        n = nakshatra(13 + 20 / 60)
        self.assertEqual((n["name_en"], n["lord"], n["pada"]), ("Bharani", "Venus", 1))
        n = nakshatra(359.999)
        self.assertEqual((n["name_en"], n["lord"], n["pada"]), ("Revati", "Mercury", 4))
        self.assertEqual(nakshatra(3 + 21 / 60)["pada"], 2)
        self.assertEqual(nakshatra(120)["lord"], "Ketu")  # Magha, the 10th, is Ketu's


class Chart(unittest.TestCase):
    def test_d1_agrees_with_m1_and_houses(self):
        dt = utc("1990-01-15 05:00")
        c = build_chart(dt, 25.4358, 81.8463)
        e = ephemeris.positions(dt, "LAHIRI")["grahas"]
        for n, g in c["grahas"].items():
            self.assertEqual(g["longitude"], e[n]["lon_sidereal"])
            self.assertEqual(g["sign"], sign_of(e[n]["lon_sidereal"]))
            self.assertEqual(c["vargas"]["D1"]["planets"][n]["sign"], g["sign"])
            self.assertEqual(c["vargas"]["D1"]["planets"][n]["house"], g["house"])
        self.assertEqual(c["vargas"]["D1"]["lagna_sign"], c["ascendant"]["sign"])
        self.assertEqual(c["ephemeris"], "moshier")
        self.assertEqual(c["grahas"]["Ketu"]["house"], (c["grahas"]["Rahu"]["house"] + 5) % 12 + 1)

    def test_sensitivity(self):
        a = build_chart(utc("1990-01-15 05:00"), 25.4, 81.8)
        b = build_chart(utc("1990-01-15 11:00"), 25.4, 81.8)
        self.assertNotEqual(a["ascendant"]["longitude"], b["ascendant"]["longitude"])
        self.assertNotEqual(a["grahas"]["Moon"]["longitude"], b["grahas"]["Moon"]["longitude"])

    def test_rule_provenance_reported(self):
        c = build_chart(utc("1990-01-15 05:00"), 25.4, 81.8, vargas=("D1", "D9"))
        self.assertEqual(set(c["vargas"]), {"D1", "D9"})
        self.assertEqual(c["rules"]["vargas"][2], "Majority")


if __name__ == "__main__":
    unittest.main()
