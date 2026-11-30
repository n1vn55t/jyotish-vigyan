import copy
import json
import unittest
from datetime import datetime

from fastapi.testclient import TestClient

from v2.api.app import app
from v2.tests.test_ask import BODY

C = TestClient(app)
REQ = {k: v for k, v in BODY.items() if k != "name"}


def predict(body=REQ, **extra):
    r = C.post("/predict", json=body | extra)
    return r.status_code, r.json()


def t(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


class Shape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code, cls.doc = predict()
        cls.R = cls.doc["result"]
        cls.now = t(cls.R["now"])

    def test_ok_and_evidence(self):
        self.assertEqual(self.code, 200, self.doc)
        for k in ("computed_at", "inputs_hash", "rule_ids"):
            self.assertIn(k, self.doc)
        self.assertIn("kp.nadi_promise", self.doc["rule_ids"])

    def test_present_period_contains_now(self):
        p = self.R["present"]
        self.assertLessEqual(t(p["antardasha"]["from"]), self.now)
        self.assertLess(self.now, t(p["antardasha"]["to"]))
        self.assertLessEqual(t(p["pratyantar"]["from"]), self.now)
        self.assertLess(self.now, t(p["pratyantar"]["to"]))
        self.assertLessEqual(t(p["mahadasha"]["from"]), self.now)

    def test_past_and_future_split_at_query_time(self):
        for p in self.R["past"]:
            self.assertLessEqual(t(p["antardasha"]["to"]), self.now)
        for p in self.R["future"]:
            self.assertGreater(t(p["antardasha"]["from"]), self.now)
        for lst in (self.R["past"], self.R["future"]):
            starts = [p["antardasha"]["from"] for p in lst]
            self.assertEqual(starts, sorted(starts))

    def test_horizon_limits(self):
        far = t(self.R["future"][-1]["antardasha"]["from"]) if self.R["future"] else self.now
        self.assertLess((far - self.now).days, 5 * 366)
        code, d = predict(years_ahead=1, past_years=2)
        self.assertEqual(code, 200)
        r = d["result"]
        self.assertTrue(all((t(p["antardasha"]["from"]) - self.now).days < 366 for p in r["future"]))
        self.assertTrue(all((self.now - t(p["antardasha"]["to"])).days < 2 * 366 for p in r["past"]))
        self.assertEqual(predict(years_ahead=50)[0], 422)

    def test_matters_follow_the_chart_not_a_template(self):
        # Recompute independently from /kp: a period activates an event when every lord signifies a group house.
        kp = C.post("/kp", json=REQ).json()["result"]
        sig = {p: set(v["houses_signified"]) for p, v in kp["planets"].items()}
        checked = 0
        for per in self.R["future"] + self.R["past"] + [self.R["present"]]:
            lords = [per["mahadasha"]["lord"], per["antardasha"]["lord"]]
            for m in per["matters"]:
                pr = kp["promise"][m["event"]]
                group, neg = set(pr["group"]), set(pr["negating"])
                self.assertEqual(m["activates"], all(sig[l] & group for l in lords))
                self.assertEqual(m["negated_by"], sorted({l for l in lords if sig[l] & neg}, key=lords.index))
                self.assertIn(pr["verdict"], ("promised", "mixed"))
                checked += 1
            # antara windows: all three lords signify the group of every event named
            for w in per["antara_windows"]:
                for ev in w["events"]:
                    g = set(kp["promise"][ev]["group"])
                    self.assertTrue(all(sig[l] & g for l in lords + [w["lord"]]))
                    checked += 1
        self.assertGreater(checked, 10)

    def test_guide_names_the_deciding_planet_and_the_period_lords(self):
        upcoming = [self.R["present"]] + self.R["future"]
        for ev, e in self.R["events"].items():
            g = e["guide"]
            self.assertEqual(g["decider"], e["csl"], ev)
            want_sup, want_obs = [], []
            for per in upcoming:
                for m in per["matters"]:
                    if m["event"] == ev:
                        if m["activates"]:
                            want_sup += [per["mahadasha"]["lord"], per["antardasha"]["lord"]]
                        want_obs += m["negated_by"]
            self.assertEqual(g["supporting"], list(dict.fromkeys(want_sup)), ev)
            self.assertEqual(g["obstructing"], list(dict.fromkeys(want_obs)), ev)
            self.assertTrue(set(g["supporting"] + g["obstructing"] + [g["decider"]]) <= set(self.R["lal_kitab"]["placements"]))
            if e["promise"] not in ("promised", "mixed"):  # no periods are read for an unsupported matter
                self.assertEqual((g["supporting"], g["obstructing"]), ([], []), ev)

    def test_remedy_planets_are_exactly_the_negating_lords(self):
        for per in self.R["future"] + [self.R["present"]]:
            self.assertEqual(per["remedy_planets"], sorted({l for m in per["matters"] for l in m["negated_by"]}))
            for p in per["remedy_planets"]:
                self.assertTrue(self.R["lal_kitab"]["placements"][p]["remedies"])

    def test_every_served_event_is_reported(self):
        self.assertEqual(set(self.R["events"]), {"marriage", "job", "child_birth", "wealth", "property_purchase", "foreign_travel",
                                                 "higher_education", "basic_education", "litigation_success", "good_health"})
        for ev, e in self.R["events"].items():
            self.assertEqual(e["provisional"], ev not in ("marriage", "job", "child_birth"), ev)

    def test_period_level_windows_match_the_timing_endpoint_dba_level(self):
        # /predict gives period-level windows; /timing gives the same periods refined to Sun and Moon.
        ev = "wealth"
        mine = [(w["dasha"], w["bhukti"], w["antara"]) for w in self.R["events"][ev]["timing"]["windows"]]
        code, d = C.post("/timing", json=REQ | {"event": ev, "window_days": 5 * 365}).status_code, C.post(
            "/timing", json=REQ | {"event": ev, "window_days": 5 * 365}).json()
        self.assertEqual(code, 200)
        theirs = [(w["dasha"], w["bhukti"], w["antara"]) for w in d["result"]["windows"]]
        self.assertEqual(mine, theirs)
        self.assertEqual(self.R["events"][ev]["timing"]["fruitful_significators"], d["result"]["fruitful_significators"])

    def test_timing_only_for_promised_events_and_inside_horizon(self):
        for ev, e in self.R["events"].items():
            if e["promise"] in ("promised", "mixed"):
                self.assertIsNotNone(e["timing"], ev)
                for w in e["timing"]["windows"]:
                    self.assertGreaterEqual(t(w["from"]), self.now)
                    self.assertIn(w["narrowed_to"], ("dba", "sun", "moon", "lagna"))
            else:
                self.assertIsNone(e["timing"])
                self.assertEqual(e["timing_reason"], "not_promised")

    def test_lal_kitab_dates(self):
        lk = self.R["lal_kitab"]
        self.assertEqual(lk["status"], "provisional")
        for x in lk["special_years"]:
            self.assertEqual(x["to"][5:], x["from"][5:])  # birthday to birthday
            self.assertEqual(int(x["to"][:4]) - int(x["from"][:4]), 1)
            self.assertEqual(int(x["to"][:4]), 1990 + x["age"])
        self.assertEqual(len(lk["placements"]), 9)


class Cases(unittest.TestCase):
    def test_denied_event_has_no_periods_and_no_date(self):
        b = copy.deepcopy(REQ)
        b["birth"] |= {"date": "1985-12-03", "time": "18:03:00"}
        code, d = predict(b)
        self.assertEqual(code, 200, d)
        r = d["result"]
        self.assertEqual(r["events"]["marriage"]["promise"], "denied")
        self.assertIsNone(r["events"]["marriage"]["timing"])
        for per in r["past"] + r["future"] + [r["present"]]:
            self.assertNotIn("marriage", [m["event"] for m in per["matters"]])

    def test_without_current_place_no_timing_and_a_reason(self):
        b = {k: v for k, v in REQ.items() if k != "judgment_place"}
        code, d = predict(b)
        self.assertEqual(code, 200)
        for e in d["result"]["events"].values():
            self.assertIsNone(e["timing"])
            self.assertIn(e["timing_reason"], ("current_place_required", "not_promised"))
        self.assertTrue(d["result"]["present"])  # periods do not need a place

    def test_query_time_is_required(self):
        b = {k: v for k, v in REQ.items() if k != "query_time"}
        self.assertEqual(predict(b)[0], 422)

    def test_deterministic_and_sensitive(self):
        a, b = predict()[1], predict()[1]
        a.pop("computed_at"), b.pop("computed_at")
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))
        other = copy.deepcopy(REQ)
        other["birth"]["date"] = "1985-06-20"
        self.assertNotEqual(a["result"]["present"], predict(other)[1]["result"]["present"])
        later = predict(REQ | {"query_time": "2028-03-01T04:30:00Z"})[1]["result"]
        self.assertNotEqual(a["result"]["present"]["antardasha"], later["present"]["antardasha"])

    def test_name_is_ignored(self):
        a, b = predict()[1], predict(REQ | {"name": "Ravi"})[1]
        self.assertEqual(a["result"], b["result"])


if __name__ == "__main__":
    unittest.main()
