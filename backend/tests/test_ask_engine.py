import unittest
from datetime import date, time

from ask_engine import classify


class ClassifyTests(unittest.TestCase):
    def test_goal_and_house_routing(self) -> None:
        cases = {
            "When will I get a job?": ("job_career", None),
            "मेरी शादी कब होगी": ("marriage", None),
            "meri naukri kab lagegi": ("job_career", None),
            "Will I buy a car this year": ("vehicle", None),
            "my career growth": ("job_career", None),  # 'car' must not match inside 'career'
            "tell me about my mother": (None, 4),
            "tell me about my father": (None, 9),
            "मेरे शत्रु कौन हैं": (None, 6),
            "what is the weather": (None, None),
        }
        for question, expected in cases.items():
            with self.subTest(question=question):
                self.assertEqual(classify(question), expected)


class AskEndpointTests(unittest.TestCase):
    def test_answers_in_both_languages_without_algorithm_names(self) -> None:
        from fastapi.testclient import TestClient

        import main

        client = TestClient(main.app)
        body = {"name": "T", "birth_date": "1990-01-01", "birth_time": "12:00", "location": "Delhi",
                "latitude": 28.65, "longitude": 77.23, "timezone_name": "Asia/Kolkata"}
        banned = ("KP", "Nadi", "DBA", "Hit Theory", "Gatekeeper", "CSL", "Cuspal")
        for question, lang, intent in (("When will I get a job?", "en", "goal"), ("मेरी शादी कब होगी", "hi", "goal"),
                                       ("my father", "en", "house"), ("hello", "en", "general")):
            with self.subTest(question=question):
                response = client.post("/api/ask", json={**body, "question": question, "language": lang})
                self.assertEqual(response.status_code, 200, response.text)
                data = response.json()
                self.assertEqual(data["intent"], intent)
                self.assertTrue(data["headline"] and data["points"])
                text = str(data)
                for word in banned:
                    self.assertNotIn(word, text)
                if lang == "en":
                    self.assertFalse(any("ऀ" <= ch <= "ॿ" for ch in text))


class DecisionRemedyTests(unittest.TestCase):
    def test_each_decision_carries_nadi_remedy_and_lal_kitab_when_a_planet_is_weak(self) -> None:
        from fastapi.testclient import TestClient

        import main

        body = {"name": "T", "birth_date": "1990-01-01", "birth_time": "12:00", "location": "Delhi",
                "latitude": 28.65, "longitude": 77.23, "timezone_name": "Asia/Kolkata"}
        rows = TestClient(main.app).post("/api/chart", json=body, params={"slim": "true"}).json()["decision_matrix"]
        self.assertEqual(len(rows), 6)
        for row in rows:
            with self.subTest(row=row["id"]):
                for lang in ("en", "hi"):
                    self.assertTrue(row["nadi"][lang]["upay"])
                if "lal_kitab" in row:
                    self.assertIn(row["lal_kitab"]["status"], ("MANDA", "SLEEPING"))
                    self.assertTrue(row["lal_kitab"]["en"]["upay"] and row["lal_kitab"]["hi"]["upay"])
        self.assertTrue(any("lal_kitab" in row for row in rows))
