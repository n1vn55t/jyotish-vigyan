"""M17 contract tests and the docs/01 CI checks (determinism, sensitivity, orphan text, no sample data).
Golden positions (check 4) live in test_ephemeris.py and test_houses.py. In-process only: no server is started."""
import copy
import json
import unittest

from fastapi.testclient import TestClient

from v2.api.app import app
from v2.tests.policy_lint import orphan_strings, sample_words

C = TestClient(app)
BODY = {"birth": {"date": "1990-01-15", "time": "10:30:00", "tz": "Asia/Kolkata", "lat": 25.4358, "lon": 81.8463},
        "query_time": "2026-11-30T10:00:00+05:30",
        "judgment_place": {"lat": 28.6139, "lon": 77.209, "tz": "Asia/Kolkata"}}
ENDPOINTS = ("/chart", "/kp", "/lal-kitab")


def post(path, body):
    r = C.post(path, json=body)
    return r.status_code, r.json()


def stable(doc):
    d = copy.deepcopy(doc)
    d.pop("computed_at")
    return json.dumps(d, sort_keys=True)


class Contract(unittest.TestCase):
    def test_envelope_on_every_endpoint(self):
        for ep in ENDPOINTS:
            code, d = post(ep, BODY)
            self.assertEqual(code, 200, (ep, d))
            for k in ("kind", "result", "rule_ids", "inputs_hash", "computed_at", "inputs"):
                self.assertIn(k, d, ep)
            self.assertEqual(len(d["inputs_hash"]), 64)
            self.assertTrue(d["rule_ids"])

    def test_chart_contents(self):
        r = post("/chart", BODY)[1]["result"]
        self.assertEqual(r["birth_utc"], "1990-01-15T05:00:00Z")
        self.assertEqual(len(r["chart"]["grahas"]), 9)
        self.assertEqual(len(r["dasha_at_query"]), 5)
        self.assertIn("result", r["chandra_gochar"])
        self.assertIn("tithi", r["panchang"])

    def test_kp_contents(self):
        r = post("/kp", BODY)[1]["result"]
        self.assertEqual(len(r["cusps"]), 12)
        served = {"marriage", "job", "child_birth", "wealth", "property_purchase", "foreign_travel", "higher_education",
                  "basic_education", "litigation_success", "good_health"}
        self.assertEqual(set(r["promise"]), served)  # D9: single-source events are served, labelled provisional
        self.assertEqual(set(r["nadi_promise"]), served)
        self.assertEqual(r["events_not_served"], [])
        self.assertEqual(set(r["events_provisional"]), served - {"marriage", "job", "child_birth"})
        self.assertTrue(all(r["promise"][e]["provisional"] for e in r["events_provisional"]))
        self.assertEqual(len(r["nadi_scripts"]), 9)
        self.assertTrue(r["ruling_planets"]["ruling_planets"])

    def test_lal_kitab_blocked_sections_say_so(self):
        r = post("/lal-kitab", BODY)[1]["result"]
        self.assertEqual(r["varshphal"], {"status": "blocked", "reason": "source_table_missing", "decision": "L10"})
        self.assertEqual(r["remedies"]["status"], "provisional")  # web-sourced until the book (L12)
        self.assertTrue(all(x["provisional"] and x["source"] for x in r["remedies"]["personal"] + r["remedies"]["family"]))
        self.assertIsNotNone(r["remedies"]["daytime"])  # current place was given
        self.assertEqual(len(r["teva"]["planets"]), 9)

    def test_timing(self):
        code, d = post("/timing", BODY | {"event": "marriage", "window_days": 120})
        self.assertEqual(code, 200, d)
        self.assertIn(d["result"]["promise"], ("promised", "mixed"))
        self.assertIn("kp.moon_transit.v1", d["rule_ids"])

    def test_timing_for_unpromised_event_is_a_normal_answer(self):
        # Found by running 40 random births: ~1 in 4 charts do not promise the event and /timing used to return 422.
        seen = 0
        for date, time in (("2008-09-07", "01:05:00"), ("1985-12-03", "18:03:00")):
            b = copy.deepcopy(BODY)
            b["birth"] |= {"date": date, "time": time}
            for ev in ("marriage", "job", "child_birth"):
                code, d = post("/timing", b | {"event": ev, "window_days": 60})
                self.assertEqual(code, 200, (date, ev, d))
                r = d["result"]
                if r["promise"] in ("promised", "mixed"):
                    continue
                seen += 1
                self.assertEqual(r["windows"], [])
                self.assertEqual(r["reason"], "not_promised")
                self.assertEqual(r["promise"], r["promise_detail"]["verdict"])
        self.assertGreater(seen, 0)  # the chosen births must really exercise the unpromised path

    def test_explicit_errors_not_fallbacks(self):
        no_place = {k: v for k, v in BODY.items() if k != "judgment_place"}
        self.assertEqual(post("/timing", no_place | {"event": "marriage"})[0], 422)
        self.assertEqual(post("/kp", {"birth": BODY["birth"], "query_time": BODY["query_time"]})[0], 422)
        self.assertEqual(post("/timing", BODY | {"event": "lottery"})[0], 422)  # not an event we have a rule for
        polar = copy.deepcopy(BODY)
        polar["birth"]["lat"] = 70.0
        code, d = post("/kp", polar)
        self.assertEqual(code, 422)
        self.assertIn("Placidus", d["detail"])
        gap = copy.deepcopy(BODY)
        gap["birth"] |= {"date": "2021-03-14", "time": "02:30:00", "tz": "America/New_York"}  # DST gap
        self.assertEqual(post("/chart", gap)[0], 422)
        self.assertEqual(post("/chart", {"birth": {**BODY["birth"], "tz": "Mars/Olympus"}})[0], 422)
        self.assertEqual(post("/chart", {"birth": {**BODY["birth"], "lat": 123}})[0], 422)
        naive = BODY | {"query_time": "2026-11-30T10:00:00"}
        self.assertEqual(post("/chart", naive)[0], 422)


class PolicyChecks(unittest.TestCase):
    def test_1_determinism(self):
        for ep in ENDPOINTS:
            self.assertEqual(stable(post(ep, BODY)[1]), stable(post(ep, BODY)[1]), ep)

    def test_2_sensitivity(self):
        other = copy.deepcopy(BODY)
        other["birth"]["time"] = "16:45:00"
        for ep in ENDPOINTS:
            a, b = post(ep, BODY)[1], post(ep, other)[1]
            self.assertNotEqual(a["inputs_hash"], b["inputs_hash"])
            self.assertNotEqual(json.dumps(a["result"], sort_keys=True), json.dumps(b["result"], sort_keys=True), ep)
        a = post("/kp", BODY)[1]["result"]["promise"]["marriage"]["csl"]
        found = any(post("/kp", {**BODY, "birth": {**BODY["birth"], "time": f"{h:02d}:10:00"}})[1]["result"]
                    ["promise"]["marriage"]["csl"] != a for h in range(0, 24, 2))
        self.assertTrue(found, "7th CSL never changed across the day")

    def test_3_no_orphan_text(self):
        self.assertEqual(orphan_strings(), [])

    def test_5_no_sample_data_in_production_paths(self):
        self.assertEqual(sample_words(), [])


if __name__ == "__main__":
    unittest.main()
