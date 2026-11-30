import copy
import json
import unittest

from fastapi.testclient import TestClient

from v2.api.app import app
from v2.api.ask import topics
from v2.rules import load_rule

C = TestClient(app)
BODY = {"name": "Ravi", "birth": {"date": "1990-01-15", "time": "10:30:00", "tz": "Asia/Kolkata", "lat": 25.4358, "lon": 81.8463},
        "query_time": "2026-11-30T04:30:00Z", "judgment_place": {"lat": 28.6139, "lon": 77.209, "tz": "Asia/Kolkata"}}


def ask(question, lang="hi", body=BODY):
    r = C.post("/ask", json=body | {"question": question, "lang": lang})
    return r.status_code, r.json()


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


class Answers(unittest.TestCase):
    def test_event_answer_has_ksk_nadi_and_timing(self):
        code, d = ask("shaadi kab hogi")
        self.assertEqual(code, 200)
        lines = d["result"]["answers"][0]["lines"]
        self.assertTrue(lines[0].startswith("Ravi"))
        self.assertTrue(any(l.startswith("केपी (कृष्णमूर्ति)") for l in lines))
        self.assertTrue(any(l.startswith("केपी-नाड़ी") for l in lines))
        self.assertIn("kp.csl_promise.marriage", d["rule_ids"])
        self.assertIn("kp.nadi_promise.marriage", d["rule_ids"])

    def test_no_match_lists_topics_never_guesses(self):
        code, d = ask("what is the weather", "en")
        self.assertEqual(d["result"]["topics"], [])
        self.assertIn("could not find", d["result"]["answers"][0]["lines"][0])

    def test_timing_needs_current_place(self):
        body = {k: v for k, v in BODY.items() if k != "judgment_place"}
        code, d = ask("job", "en", body)
        self.assertEqual(code, 200)
        lines = " ".join(d["result"]["answers"][0]["lines"])
        self.assertTrue("current place" in lines or "no timing" in lines)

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
        a = ask("dasha", body=anon)[1]["result"]["answers"][0]["lines"]
        b = ask("dasha")[1]["result"]["answers"][0]["lines"]
        self.assertEqual(a, b[1:])  # only the greeting differs

    def test_bad_lang(self):
        self.assertEqual(ask("dasha", "fr")[0], 422)


if __name__ == "__main__":
    unittest.main()
