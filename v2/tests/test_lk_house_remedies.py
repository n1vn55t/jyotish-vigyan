import unittest
from datetime import date

from v2.systems.lal_kitab import house_remedies as H
from v2.tests.policy_lint import sample_words

TEVA = {"planets": {p: {"house": h} for p, h in zip(H.PLANETS, (1, 4, 8, 12, 10, 7, 1, 11, 5))}}


class Coverage(unittest.TestCase):
    def test_all_108_placements_exist(self):
        for p in H.PLANETS:
            for h in range(1, 13):
                self.assertIsNotNone(H.placement(p, h), (p, h))

    def test_every_remedy_is_complete_and_bilingual(self):
        total = 0
        for p in H.PLANETS:
            for h in range(1, 13):
                pl = H.placement(p, h)
                self.assertIn(pl["nature"], ("good", "bad", "mixed"), (p, h))
                self.assertTrue(pl["remedies"], (p, h))
                for r in pl["remedies"]:
                    total += 1
                    self.assertIn(r["kind"], H.KINDS, (p, h, r))
                    self.assertIn(r["when"], H.WHEN, (p, h, r))
                    self.assertIn(r["days"], (0, 10, 43), (p, h, r))
                    self.assertTrue(r["en"].strip() and r["hi"].strip(), (p, h, r))
                    self.assertTrue(r["en"].endswith("."), (p, h, r))
                    self.assertFalse(r["hi"].isascii(), (p, h, r))  # Hindi text is really Devanagari
                for a in pl["age_cautions"]:
                    self.assertLess(a["from_age"], a["to_age"], (p, h, a))
        self.assertGreater(total, 300)

    def test_timed_remedies_only_where_the_source_says_so(self):
        d43 = {(p, h) for p in H.PLANETS for h in range(1, 13) for r in H.placement(p, h)["remedies"] if r["days"] == 43}
        # Sun 5, 10; Moon 2; Mercury 4; Venus 7, 9; Jupiter 10; Saturn 2, 11 (docs/12 section 12.3.2)
        self.assertEqual(d43, {("Sun", 5), ("Sun", 10), ("Moon", 2), ("Mercury", 4), ("Venus", 7), ("Venus", 9),
                               ("Jupiter", 10), ("Saturn", 2), ("Saturn", 11)})
        ten = {(p, h) for p in H.PLANETS for h in range(1, 13) for r in H.placement(p, h)["remedies"] if r["days"] == 10}
        self.assertEqual(ten, {("Venus", 8)})

    def test_five_source_conflicts_are_flagged(self):
        flagged = {(p, h) for p in H.PLANETS for h in range(1, 13) if H.placement(p, h)["source_conflict"]}
        self.assertEqual(flagged, {("Sun", 1), ("Moon", 6), ("Mercury", 10), ("Jupiter", 8), ("Saturn", 8)})

    def test_known_entries(self):
        sat1 = H.placement("Saturn", 1)
        self.assertTrue(any("surma" in r["en"] for r in sat1["remedies"]))
        self.assertEqual([a["from_age"] for a in H.placement("Moon", 1)["age_cautions"]], [24, 24])
        self.assertTrue(all(r["provisional"] if "provisional" in r else True for r in sat1["remedies"]))
        self.assertTrue(sat1["provisional"])

    def test_omitted_categories_are_absent(self):
        text = " ".join(r["en"].lower() for p in H.PLANETS for h in range(1, 13) for r in H.placement(p, h)["remedies"])
        for bad in ("liquor on", "rum", "wine on", "private parts", "red medicine", "cow's urine", "snake", "deer", "disabled",
                    "pierce", "remarry", "widowed sister"):
            self.assertNotIn(bad, text, bad)

    def test_no_sample_words_in_rule_files(self):
        self.assertEqual([h for h in sample_words() if "lk_house" in h[0] or "lk_ages" in h[0]], [])


class Ages(unittest.TestCase):
    def test_special_years(self):
        sy = H.special_years(date(1990, 1, 15), TEVA)
        self.assertEqual([x["planet"] for x in sy], ["Jupiter", "Sun", "Moon", "Venus", "Mars", "Mercury", "Saturn", "Rahu", "Ketu"])
        self.assertEqual([x["age"] for x in sy], [16, 22, 24, 25, 28, 34, 36, 42, 48])
        sun = sy[1]
        self.assertEqual((sun["from"], sun["to"]), (date(2011, 1, 15), date(2012, 1, 15)))  # 22nd year = age 21 to 22
        self.assertEqual(sun["house"], 1)

    def test_leap_day_birth(self):
        self.assertEqual(H.add_years(date(1992, 2, 29), 1), date(1993, 2, 28))
        self.assertEqual(H.add_years(date(1992, 2, 29), 4), date(1996, 2, 29))

    def test_age_cautions_follow_the_placement(self):
        t = {"planets": {p: {"house": 9} for p in H.PLANETS}}
        self.assertEqual(H.age_cautions(date(1990, 1, 15), t), [])  # nothing at house 9 carries an age caution
        t["planets"]["Moon"]["house"] = 1
        ac = H.age_cautions(date(1990, 1, 15), t)
        self.assertEqual([(a["planet"], a["from"], a["to"]) for a in ac],
                         [("Moon", date(2014, 1, 15), date(2017, 1, 15))] * 2)


if __name__ == "__main__":
    unittest.main()
