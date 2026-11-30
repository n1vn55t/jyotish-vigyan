import copy
import json
import unittest

from fastapi.testclient import TestClient

from v2.api.app import app
from v2.api.ask import topics, uncovered
from v2.rules import load_rule

C = TestClient(app)
BODY = {"name": "Ravi", "birth": {"date": "1990-01-15", "time": "10:30:00", "tz": "Asia/Kolkata", "lat": 25.4358, "lon": 81.8463},
        "query_time": "2026-11-30T04:30:00Z", "judgment_place": {"lat": 28.6139, "lon": 77.209, "tz": "Asia/Kolkata"}}


def ask(question, lang="hi", body=BODY):
    r = C.post("/ask", json=body | {"question": question, "lang": lang})
    return r.status_code, r.json()


TECHNICAL = ("cusp", "sub lord", "house", "भाव", "उप-स्वामी", "उप स्वामी")


def summary(question, lang="en", body=BODY):
    return [l for a in ask(question, lang, body)[1]["result"]["answers"] for l in a["summary"]]


class Topics(unittest.TestCase):
    def test_hindi_hinglish_english(self):
        self.assertEqual(topics("meri shaadi kab hogi"), ["marriage"])
        self.assertEqual(topics("मेरी शादी कब होगी"), ["marriage"])
        self.assertEqual(topics("When will I get a JOB?"), ["job"])
        self.assertEqual(topics("नौकरी और उपाय"), ["job", "remedy"])
        self.assertEqual(topics("santan sukh"), ["child_birth"])
        self.assertEqual(topics("what is the weather"), [])

    def test_latin_keywords_match_whole_words_only(self):
        self.assertEqual(topics("networking event"), [])  # 'work' inside a word is not 'job'

    def test_templates_complete_in_both_languages(self):
        t = load_rule("ask")["data"]["templates"]
        self.assertEqual(set(t["en"]), set(t["hi"]))
        w = load_rule("ask")["data"]["words"]
        self.assertEqual(set(w["en"]["uncovered"]), set(w["hi"]["uncovered"]))
        self.assertEqual(set(w["en"]["plain"]), set(w["hi"]["plain"]))

    def test_new_topics(self):  # docs/11 G3
        self.assertEqual(topics("meri kundli batao"), ["kundli"])
        self.assertEqual(topics("आज का पंचांग"), ["today", "panchang"])

    def test_weak_time_words_only_count_alone(self):  # G6
        self.assertEqual(topics("shaadi ka samay"), ["marriage"])
        self.assertEqual(topics("mera samay kaisa hai"), ["period"])

    def test_help_alone_and_business_not_a_job(self):  # G6
        self.assertEqual(topics("help"), ["help"])
        self.assertEqual(topics("help me with my job"), ["job"])
        self.assertEqual(topics("business kab chalega"), [])
        self.assertEqual(uncovered("business kab chalega"), ["business"])

    def test_uncovered_topics_named(self):  # G3
        for q, u in [("business kab chalega", "business"), ("kundli milan", "matching"), ("गुण मिलान", "matching")]:
            self.assertIn(u, uncovered(q), q)

    def test_single_source_events_have_topics(self):  # D9 owner decision: served, labelled
        for q, t in [("paisa kab aayega", "wealth"), ("ghar kab lunga", "property_purchase"), ("videsh jaunga", "foreign_travel"),
                     ("padhai kaisi rahegi", "higher_education"), ("school admission", "basic_education"),
                     ("court case jeetunga", "litigation_success"), ("शिक्षा", "higher_education"), ("मुकदमा", "litigation_success")]:
            self.assertEqual(topics(q), [t], q)


class Answers(unittest.TestCase):
    def test_event_answer_has_summary_details_and_timing(self):
        code, d = ask("shaadi kab hogi")
        self.assertEqual(code, 200)
        a = d["result"]["answers"][0]
        self.assertTrue(a["summary"][0].startswith("Ravi"))
        self.assertTrue(any(l.startswith("केपी (कृष्णमूर्ति)") for l in a["details"]))
        self.assertTrue(any(l.startswith("केपी-नाड़ी") for l in a["details"]))
        self.assertIn("kp.csl_promise.marriage", d["rule_ids"])
        self.assertIn("kp.nadi_promise.marriage", d["rule_ids"])

    def test_summaries_have_no_technical_words(self):  # G1
        for lang in ("en", "hi"):
            for q in ("shaadi", "job", "santan", "health", "dasha", "aaj", "rin", "upay", "kundli", "panchang", "help", "paisa", "videsh", "padhai", "court", "ghar"):
                for line in summary(q, lang):
                    tokens = [t.strip("।,.:;()") for t in line.lower().split()]
                    for w in TECHNICAL:
                        bad = w in line.lower() if " " in w else w in tokens  # whole words: संभावित is not भाव
                        self.assertFalse(bad, f"{lang} {q}: {line}")

    def test_every_answer_has_a_summary(self):
        for q in ("shaadi", "job", "santan", "health", "dasha", "aaj", "rin", "upay", "kundli", "panchang", "help", "paisa", "videsh", "business", "xyz"):
            for a in ask(q)[1]["result"]["answers"]:
                self.assertTrue(a["summary"], q)

    def test_methods_differ_flag_and_line(self):  # G2: this chart has KSK mixed, Nadi not promised
        a = ask("shaadi", "en")[1]["result"]["answers"][0]
        self.assertEqual(a["agreement"], "differ")
        self.assertTrue(any("different readings" in l for l in a["summary"]))

    def test_methods_agree_no_extra_line(self):  # G2: job: both mixed
        a = ask("job", "en")[1]["result"]["answers"][0]
        self.assertEqual(a["agreement"], "agree")
        self.assertFalse(any("different readings" in l for l in a["summary"]))

    def test_headline_leads_with_ksk_verdict(self):  # G2 / D19
        a = ask("shaadi", "en")[1]["result"]["answers"][0]
        self.assertIn("mixed signs", a["summary"][1])  # KSK says mixed; Nadi's "not promised" stays in details
        self.assertTrue(any("KP-Nadi: not promised" in l for l in a["details"]))

    def test_kundli_values(self):  # G3
        a = ask("kundli", "en")[1]["result"]["answers"][0]
        self.assertIn("Pisces", a["summary"][1])
        self.assertIn("Leo", a["summary"][1])

    def test_panchang_has_caveat_and_needs_place(self):  # G3
        a = ask("panchang", "en")[1]["result"]["answers"][0]
        self.assertTrue(any("printed panchang" in l for l in a["details"]))
        body = {k: v for k, v in BODY.items() if k != "judgment_place"}
        self.assertTrue(any("current place" in l for l in summary("panchang", "en", body)))

    def test_uncovered_is_named_not_no_match(self):  # G3
        d = ask("business kab chalega", "en")[1]["result"]
        self.assertEqual(d["topics"], [])
        self.assertEqual(d["answers"][0]["topic"], "not_covered")
        self.assertIn("Business", d["answers"][0]["summary"][1])

    def test_covered_and_uncovered_together(self):
        d = ask("shaadi aur business", "en")[1]["result"]
        self.assertEqual([a["topic"] for a in d["answers"]], ["marriage", "not_covered"])

    def test_single_source_event_answer_is_labelled_provisional(self):
        a = ask("paisa kab aayega", "en")[1]["result"]["answers"][0]
        self.assertEqual(a["topic"], "wealth")
        self.assertTrue(any("single KP source" in l for l in a["summary"]))
        self.assertFalse(any("single KP source" in l for l in ask("shaadi", "en")[1]["result"]["answers"][0]["summary"]))
        hi = ask("paisa kab aayega", "hi")[1]["result"]["answers"][0]["summary"]
        self.assertTrue(any("एक केपी स्रोत" in l for l in hi))

    def test_health_includes_weak_planets(self):  # G5
        tv = ask("health", "en")[1]["result"]["answers"][0]
        lal = C.post("/lal-kitab", json=BODY).json()["result"]["teva"]["planets"]
        weak = [p for p, v in lal.items() if v["status"] == "debilitated"]
        self.assertEqual(sum("weak house" in l for l in tv["details"]), len(weak))
        if weak:
            self.assertTrue(any("weak in your Lal Kitab chart" in l for l in tv["summary"]))

    def test_followup_reuses_previous_topic(self):  # G4
        d = ask("aur kab?", "en", BODY | {"context_topics": ["marriage"]})[1]["result"]
        self.assertTrue(d["followup"])
        self.assertEqual(d["topics"], ["marriage"])
        d = ask("aur kab?", "en")[1]["result"]  # no context: nothing to follow up
        self.assertFalse(d["followup"])
        self.assertEqual(d["topics"], [])

    def test_followup_not_used_when_a_topic_matches(self):  # G4
        d = ask("job kab", "en", BODY | {"context_topics": ["marriage"]})[1]["result"]
        self.assertEqual(d["topics"], ["job"])
        self.assertFalse(d["followup"])

    def test_unknown_context_topic_rejected(self):  # G4
        self.assertEqual(ask("kab", "en", BODY | {"context_topics": ["lottery"]})[0], 422)

    def test_no_match_lists_topics_never_guesses(self):
        code, d = ask("what is the weather", "en")
        self.assertEqual(d["result"]["topics"], [])
        self.assertIn("could not find", d["result"]["answers"][0]["summary"][0])

    def test_timing_needs_current_place(self):
        body = {k: v for k, v in BODY.items() if k != "judgment_place"}
        code, d = ask("job", "en", body)
        self.assertEqual(code, 200)
        a = d["result"]["answers"][0]
        self.assertTrue(any("current place" in l for l in a["summary"]))

    def test_deterministic(self):
        a, b = ask("dasha aur upay")[1], ask("dasha aur upay")[1]
        a.pop("computed_at"), b.pop("computed_at")
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))

    def test_sensitive_to_birth_data(self):
        other = copy.deepcopy(BODY)
        other["birth"]["date"] = "1985-06-20"
        self.assertNotEqual(ask("dasha")[1]["result"], ask("dasha", body=other)[1]["result"])

    def test_name_not_used_in_calculation(self):
        anon = {k: v for k, v in BODY.items() if k != "name"}
        a = ask("dasha", body=anon)[1]["result"]["answers"][0]
        b = ask("dasha")[1]["result"]["answers"][0]
        self.assertEqual(a["summary"], b["summary"][1:])  # only the greeting differs
        self.assertEqual(a["details"], b["details"])

    def test_bad_lang(self):
        self.assertEqual(ask("dasha", "fr")[0], 422)


if __name__ == "__main__":
    unittest.main()
