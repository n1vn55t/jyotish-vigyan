import unittest
from unittest.mock import patch

from v2.systems.kp.coordinates import kp_coordinate
from v2.systems.kp.promise import (_R, EVENTS, NotApprovedError, PromiseError, health_caution, judge,
                                   negating_houses, promise)
from v2.rules import load_rule

GROUPS = load_rule("kp_house_groups")["data"]
# Negating sets worked by hand (12th from each group house, minus the group); matches docs/04 table.
EXPECT_NEG = {"marriage": [1, 6, 10], "job": [1, 5, 9], "child_birth": [1, 4, 10], "property_purchase": [3, 10],
              "foreign_travel": [2, 8, 11], "higher_education": [8, 10], "basic_education": [3, 10],
              "litigation_success": [5, 10, 12], "good_health": [10, 12], "wealth": [1, 5, 9]}


class Negating(unittest.TestCase):
    def test_computed_equals_hand_table_for_every_event(self):
        for e, want in EXPECT_NEG.items():
            self.assertEqual(negating_houses(GROUPS[e]["houses"]), want, e)

    def test_job_group_does_not_negate_itself(self):
        self.assertNotIn(10, negating_houses([2, 6, 10, 11]))  # 10 is 12th from 11 but is in the group

    def test_optional_house_adds_its_negation(self):
        self.assertEqual(judge("higher_education", [4], include_optional=True)["negating"], [3, 8, 10])


class EveryEventHasPositiveAndNegativeTest(unittest.TestCase):
    def test_all_events(self):
        for e in EVENTS:
            g, n = GROUPS[e]["houses"], EXPECT_NEG[e]
            with self.subTest(event=e):
                self.assertEqual(judge(e, [g[0]])["verdict"], "promised")             # positive
                self.assertEqual(judge(e, [n[0]])["verdict"], "denied")                # negative
                self.assertEqual(judge(e, [g[0], n[0]])["verdict"], "mixed")
                other = next(h for h in range(1, 13) if h not in g and h not in n)
                self.assertEqual(judge(e, [other])["verdict"], "not_promised")

    def test_mixed_policy_rva_treats_any_negation_as_denial(self):
        self.assertEqual(judge("marriage", [7, 6], mixed_policy="denied")["verdict"], "denied")
        self.assertEqual(judge("marriage", [7, 6])["verdict"], "mixed")


CUSPS = [30.0 * i + 4.0 for i in range(12)]  # cusp n sits 4 deg into sign n (test data)
LON = {"Sun": 100.0, "Moon": 10.0, "Mars": 205.0, "Mercury": 70.0, "Jupiter": 255.0, "Venus": 300.0,
       "Saturn": 330.0, "Rahu": 160.0, "Ketu": 340.0}


class Integration(unittest.TestCase):
    def test_marriage_on_hand_chart(self):
        r = promise("marriage", LON, CUSPS)
        # Cusp 7 at 184 deg: Libra, Swati (Rahu star), sub lord from the derived table.
        self.assertEqual(r["csl"], kp_coordinate(184.0)["sub_lord"])
        self.assertEqual(r["deciding_cusp"], 7)
        self.assertIn(r["verdict"], ("promised", "denied", "mixed", "not_promised"))
        # The verdict must follow from the evidence it prints.
        self.assertEqual(r["group_matched"], sorted(set(r["csl_houses"]) & {2, 7, 11}))
        self.assertEqual(r["negating_matched"], sorted(set(r["csl_houses"]) & {1, 6, 10}))
        self.assertIn("kp.csl_promise.marriage", r["rule_ids"])

    def test_single_source_events_are_served_but_labelled_provisional(self):
        # Owner decision 2026-11-30 (D9): show them, labelled. Astrologer sign-off is still pending.
        for e in ("foreign_travel", "wealth", "property_purchase", "higher_education", "basic_education",
                  "litigation_success", "good_health"):
            r = promise(e, LON, CUSPS)
            self.assertFalse(r["approved"], e)
            self.assertTrue(r["provisional"], e)
        for e in ("marriage", "job", "child_birth"):
            self.assertFalse(promise(e, LON, CUSPS)["provisional"], e)

    def test_a_row_with_neither_flag_is_still_refused(self):
        with patch.dict(_R["data"]["foreign_travel"], {"served": False}):  # the same dict promise() reads
            with self.assertRaises(NotApprovedError):
                promise("foreign_travel", LON, CUSPS)
            self.assertFalse(promise("foreign_travel", LON, CUSPS, allow_unapproved=True)["approved"])

    def test_sensitivity_verdict_depends_on_the_chart(self):
        verdicts, csls = set(), set()
        for k in range(0, 360, 3):  # slide cusp 7 around the zodiac; everything else fixed
            cusps = list(CUSPS)
            cusps[6] = float(k)
            r = promise("marriage", LON, cusps)
            verdicts.add(r["verdict"])
            csls.add(r["csl"])
        self.assertGreater(len(csls), 5)
        self.assertGreater(len(verdicts), 1)

    def test_errors(self):
        with self.assertRaises(PromiseError):
            promise("lottery", LON, CUSPS)
        with self.assertRaises(PromiseError):
            promise("marriage", LON, CUSPS, mixed_policy="maybe")


class Health(unittest.TestCase):
    def test_caution_is_evidence_not_promise(self):
        r = health_caution(LON, CUSPS)
        self.assertNotIn("promised", str(r))
        self.assertEqual(r["caution"], bool(r["evidence"]))
        for ev in r["evidence"]:
            self.assertTrue(set(ev["houses"]) <= {6, 8, 12})


if __name__ == "__main__":
    unittest.main()
