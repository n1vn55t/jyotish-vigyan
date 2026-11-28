import asyncio
import importlib
import json as json_lib
import re
import sys
import unittest
from datetime import date
from urllib.parse import urlencode


class FastResponse:
    def __init__(self, status_code: int, content: bytes, headers: dict):
        self.status_code = status_code
        self.content = content
        self.headers = headers

    @property
    def text(self) -> str:
        return self.content.decode("utf-8")

    def json(self):
        return json_lib.loads(self.text)


class FastTestClient:
    def __init__(self, app):
        self.app = app

    def post(self, path: str, json: dict = None, data: object = None, headers: dict = None, params: dict = None) -> FastResponse:
        return self._request("POST", path, json=json, data=data, params=params, headers=headers)

    def get(self, path: str, params: dict = None, headers: dict = None) -> FastResponse:
        return self._request("GET", path, params=params, headers=headers)

    def _request(
        self,
        method: str,
        path: str,
        json: dict = None,
        data: object = None,
        params: dict = None,
        headers: dict = None,
    ) -> FastResponse:
        query_string = b""
        if params:
            query_string = urlencode(params).encode()

        body = b""
        req_headers = []
        if json is not None:
            body = json_lib.dumps(json).encode()
            req_headers.append((b"content-type", b"application/json"))
        elif data is not None:
            if isinstance(data, bytes):
                body = data
            elif isinstance(data, str):
                body = data.encode()
            else:
                body = urlencode(data).encode()
                req_headers.append((b"content-type", b"application/x-www-form-urlencoded"))

        if headers:
            for k, v in headers.items():
                req_headers.append((k.lower().encode(), v.encode()))

        req_headers.append((b"content-length", str(len(body)).encode()))

        async def _run():
            scope = {
                "type": "http",
                "method": method,
                "path": path,
                "headers": req_headers,
                "query_string": query_string,
            }
            sent = False

            async def receive():
                nonlocal sent
                if not sent:
                    sent = True
                    return {"type": "http.request", "body": body, "more_body": False}
                return {"type": "http.disconnect"}

            status_code = 500
            resp_headers = {}
            resp_body = bytearray()

            async def send(message):
                nonlocal status_code
                if message["type"] == "http.response.start":
                    status_code = message["status"]
                    for k, v in message.get("headers", []):
                        resp_headers[k.decode("latin1")] = v.decode("latin1")
                elif message["type"] == "http.response.body":
                    resp_body.extend(message.get("body", b""))

            await self.app(scope, receive, send)
            return FastResponse(status_code, bytes(resp_body), resp_headers)

        return asyncio.run(_run())


class ChartApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        sys.modules.pop("main", None)
        cls.main = importlib.import_module("main")
        cls.client = FastTestClient(cls.main.app)

    @classmethod
    def tearDownClass(cls) -> None:
        sys.modules.pop("main", None)

    @staticmethod
    def localized_hindi_text(value: object) -> list[str]:
        if isinstance(value, dict):
            if "hi" in value and isinstance(value["hi"], str):
                return [value["hi"]]
            results = []
            for key, item in value.items():
                if key == "en":
                    continue
                if key == "hi":
                    results.extend(ChartApiTests.localized_hindi_text(item))
                elif isinstance(item, dict):
                    results.extend(ChartApiTests.localized_hindi_text(item))
                elif isinstance(item, (list, tuple)):
                    for elem in item:
                        if isinstance(elem, (dict, list, tuple)):
                            results.extend(ChartApiTests.localized_hindi_text(elem))
            return results
        if isinstance(value, (list, tuple)):
            results = []
            for item in value:
                results.extend(ChartApiTests.localized_hindi_text(item))
            return results
        return []

    def test_api_calculates_real_lahiri_chart_and_lal_kitab_report(self) -> None:
        details = self.main.BirthDetails(
            name="Integration Test",
            birth_date="2000-01-01",
            birth_time="12:00:00",
            location="Greenwich",
            latitude=0,
            longitude=0,
            utc_offset=0,
        )
        response = self.client.post(
            "/api/chart",
            json={
                "name": details.name,
                "birth_date": details.birth_date.isoformat(),
                "birth_time": details.birth_time.isoformat(),
                "location": details.location,
                "latitude": details.latitude,
                "longitude": details.longitude,
                "utc_offset": details.utc_offset,
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()

        self.assertEqual(result["julian_day"], 2451545.0)
        self.assertEqual(result["zodiac"], "sidereal")
        self.assertEqual(result["ayanamsha"], "Lahiri (Chitrapaksha)")
        self.assertEqual(result["ayanamsha_degrees"], 23.857092)
        self.assertEqual(result["house_system"], "Whole Sign")
        self.assertEqual(set(result["panchang"]), {
            "weekday",
            "tithi",
            "paksha",
            "nakshatra",
            "nakshatra_pada",
            "yoga",
            "karana",
        })
        self.assertTrue(1 <= result["panchang"]["tithi"] <= 30)
        self.assertTrue(1 <= result["panchang"]["nakshatra"] <= 27)
        self.assertTrue(1 <= result["panchang"]["yoga"] <= 27)
        self.assertEqual(len(result["planetary_positions"]), 9)
        positions = result["planetary_positions"]
        expected_longitudes = {
            "Sun": 256.515697,
            "Moon": 199.470553,
            "Mars": 304.110090,
            "Mercury": 248.036052,
            "Jupiter": 1.399807,
            "Venus": 217.712575,
            "Saturn": 16.542416,
            "Rahu": 101.187389,
            "Ketu": 281.187389,
        }
        expected_houses = {
            "Sun": 10,
            "Moon": 8,
            "Mars": 12,
            "Mercury": 10,
            "Jupiter": 2,
            "Venus": 9,
            "Saturn": 2,
            "Rahu": 5,
            "Ketu": 11,
        }
        for planet, longitude in expected_longitudes.items():
            with self.subTest(planet=planet):
                self.assertAlmostEqual(positions[planet]["longitude"], longitude, places=5)
                self.assertEqual(positions[planet]["house"], expected_houses[planet])
        self.assertAlmostEqual(positions["Rahu"]["longitude"], 101.187389, places=5)
        self.assertAlmostEqual(
            (positions["Ketu"]["longitude"] - positions["Rahu"]["longitude"]) % 360,
            180,
            places=5,
        )
        self.assertEqual(result["ascendant_sign"], 12)
        self.assertAlmostEqual(result["ascendant"], 347.520673, places=5)
        self.assertEqual(
            [cusp["longitude"] for cusp in result["house_cusps"]],
            [330.0, 0.0, 30.0, 60.0, 90.0, 120.0, 150.0, 180.0, 210.0, 240.0, 270.0, 300.0],
        )
        self.assertIn("Rahu", result["planetary_positions"])
        self.assertEqual(len(result["janam_kundali"]["planetary_positions"]), 9)
        self.assertEqual(len(result["janam_kundali"]["house_cusps"]), 12)
        self.assertEqual(len(result["janam_kundali"]["aspects_and_clashes"]), len(result["aspects_and_clashes"]))
        self.assertEqual(len(result["varshphal_kundali"]["muntha"]["quarterly_house_activation"]), 4)
        self.assertEqual(len(result["janam_kundali"]["house_map"]), 12)
        self.assertTrue(all(
            isinstance(item["is_pakka_ghar"], bool)
            and isinstance(item["is_bali"], bool)
            and isinstance(item["is_andha"], bool)
            for item in result["planet_analysis"].values()
        ))
        self.assertEqual(len(result["life_predictions"]), 18)
        self.assertEqual(len(result["prioritized_remedies"]), 18)
        self.assertEqual(len(result["varshphal_kundali"]["rotation"]["matrix"]), 12)
        self.assertIn("karmic_rins", result)
        self.assertIn("special_tev", result)
        self.assertIn("andhi_teva", result["special_tev"])
        self.assertIn("dharmi_teva", result["special_tev"])
        self.assertIn("adharmi_teva", result["special_tev"])
        self.assertIn("chakkar_info", result)
        self.assertEqual(
            result["chakkar_info"]["cycle_year"],
            ((result["varshphal_kundali"]["running_age"] - 1) % 35) + 1,
        )
        self.assertEqual(result["vimshottari_dasha"]["year_length_days"], 365.25)
        self.assertEqual(len(result["vimshottari_dasha"]["mahadashas"]), 9)
        self.assertIn("pratyantardasha", result["vimshottari_dasha"]["active_period"])
        self.assertEqual(
            result["vimshottari_dasha"]["metadata"]["year_convention"],
            "One Vimshottari year is exactly 365.25 days.",
        )
        self.assertEqual(len(result["vimshottari_dasha"]["planet_profiles"]), 9)
        self.assertEqual(len(result["planetary_maturity"]["milestones"]), 9)
        self.assertEqual(result["annual_forecast"]["running_age"], result["varshphal_kundali"]["running_age"])
        self.assertEqual(len(result["annual_forecast"]["cards"]), 8)
        self.assertTrue(result["annual_forecast"]["notice"]["hi"])
        self.assertIn("title", result["active_life_phase"])
        self.assertTrue(result["active_life_phase"]["title"]["hi"])
        self.assertEqual(len(result["decision_matrix"]), 6)
        self.assertTrue(all(row["verdict"]["hi"] and row["reason"]["hi"] for row in result["decision_matrix"]))
        self.assertTrue(all(
            re.search(r"[A-Za-z]", re.sub(r"\([^)]*\)", "", value)) is None
            for value in self.localized_hindi_text(result["active_life_phase"])
            + self.localized_hindi_text(result["decision_matrix"])
            + self.localized_hindi_text(result["vimshottari_dasha"]["lifecycle"])
            + self.localized_hindi_text(result["gochar_analysis"]["sade_sati_dhaiya"]["lifecycle"])
            + self.localized_hindi_text(result["varshphal_kundali"]["muntha"])
            + self.localized_hindi_text(result["karmic_rins"])
            + self.localized_hindi_text(result["aspects_and_clashes"])
            + self.localized_hindi_text(result["interaction_ruleset_notice"])
        ))
        lifecycle = result["vimshottari_dasha"]["lifecycle"]
        self.assertRegex(lifecycle["past_trigger_date"]["date"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertRegex(lifecycle["resolution_date"]["date"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertIn("label", lifecycle["future_recurrence_5yr"])
        self.assertTrue(result["gochar_analysis"]["sade_sati_dhaiya"]["lifecycle"]["future_recurrence_5yr"]["label"]["hi"])
        self.assertEqual(
            result["gochar_analysis"]["lifecycle"],
            result["gochar_analysis"]["sade_sati_dhaiya"]["lifecycle"],
        )
        self.assertIn(
            "janam",
            result["vimshottari_dasha"]["active_period"]["lal_kitab"]["mahadasha"],
        )
        self.assertEqual(
            result["vimshottari_dasha"]["active_period"]["lal_kitab"]["remedy_duration_days"],
            43,
        )
        active_mahadasha_reading = result["vimshottari_dasha"]["active_period"]["lal_kitab"]["mahadasha"]
        self.assertIn(active_mahadasha_reading["janam"]["status"], {"SHUBH", "MANDA", "DHARMI", "SLEEPING"})
        self.assertTrue(active_mahadasha_reading["janam"]["upay"]["action"])
        self.assertIn("varshphal", active_mahadasha_reading)
        maturity_by_planet = {
            item["planet"]: item for item in result["planetary_maturity"]["milestones"]
        }
        self.assertEqual(maturity_by_planet["Jupiter"]["status"], "MATURED")
        self.assertEqual(maturity_by_planet["Saturn"]["status"], "UPCOMING")
        gochar = result["gochar_analysis"]
        self.assertEqual(len(gochar["planet_transits"]), 9)
        self.assertIn(gochar["sade_sati_dhaiya"]["saturn_rashi_number"], range(1, 13))
        self.assertIn("current_rashi_transit", gochar["sade_sati_dhaiya"])
        self.assertEqual(
            gochar["lal_kitab_ruleset_version"],
            result["rin_ruleset_version"],
        )

        transit_response = self.client.post(
            "/api/gochar",
            json={
                "transit_datetime": "2024-01-01T12:00:00Z",
                "natal_moon_longitude": result["planetary_positions"]["Moon"]["longitude"],
                "natal_ascendant_sign": result["ascendant_sign"],
                "varshphal_ascendant_sign": (
                    (result["ascendant_sign"] - 1 + result["varshphal_kundali"]["house_shift"]) % 12
                ) + 1,
                "natal_positions": result["janam_kundali"]["planetary_positions"],
                "natal_analysis": result["janam_kundali"]["planet_analysis"],
                "varshphal_positions": result["varshphal_kundali"]["planetary_positions"],
                "varshphal_analysis": result["varshphal_kundali"]["planet_analysis"],
            },
        )
        self.assertEqual(transit_response.status_code, 200, transit_response.text)
        selected_gochar = transit_response.json()
        self.assertEqual(selected_gochar["transit_timestamp"], "2024-01-01T12:00:00Z")
        self.assertEqual(len(selected_gochar["planet_transits"]), 9)
        self.assertTrue(selected_gochar["planet_transits"][7]["retrograde"])

    def test_api_accepts_a_selected_dasha_target_date_and_rejects_prebirth(self) -> None:
        payload = {
            "name": "Dasha Test",
            "birth_date": "2000-01-01",
            "birth_time": "12:00:00",
            "location": "Greenwich",
            "latitude": 0,
            "longitude": 0,
            "utc_offset": 0,
            "target_date": "2020-06-15",
        }
        response = self.client.post("/api/chart", json=payload)
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        self.assertEqual(result["vimshottari_dasha"]["target_date"], "2020-06-15")
        self.assertEqual(
            result["vimshottari_dasha"]["active_period"]["lal_kitab"]["remedy_duration_days"],
            43,
        )
        payload["target_date"] = "1999-12-31"
        rejected = self.client.post("/api/chart", json=payload)
        self.assertEqual(rejected.status_code, 422)

    def test_event_prediction_returns_bilingual_exploratory_windows(self) -> None:
        response = self.client.post(
            "/api/predict-event",
            json={
                "goal": "health_recovery",
                "profile": {
                    "name": "Event Test",
                    "birth_date": "2000-01-01",
                    "birth_time": "12:00:00",
                    "location": "Greenwich",
                    "latitude": 0,
                    "longitude": 0,
                    "utc_offset": 0,
                    "target_date": "2024-01-01",
                },
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        event = response.json()["event_analysis"]
        self.assertEqual(event["goal"], "health_recovery")
        self.assertIn(event["promise_score"], range(101))
        self.assertTrue(event["verdict_label"]["hi"])
        self.assertIn(event["ease_vs_hardship_score"], range(1, 11))
        self.assertTrue(event["hardship_tier"]["label"]["hi"])
        self.assertTrue(event["hardship_tier"]["explanation"]["hi"])
        self.assertTrue(event["lifecycle"]["past_trigger_date"]["label"]["hi"])
        self.assertTrue(event["lifecycle"]["resolution_date"]["label"]["hi"])
        self.assertTrue(event["lifecycle"]["future_recurrence_5yr"]["label"]["hi"])
        self.assertTrue(event["window_method"]["hi"])
        self.assertTrue(event["medical_notice"])
        self.assertEqual(len(event["candidate_windows"]), 3)
        self.assertTrue(all(window["pratyantardasha_lord"] for window in event["candidate_windows"]))
        self.assertTrue(all(window["sukshma_dasha_lord"] for window in event["candidate_windows"]))
        self.assertTrue(all(3 <= (
            date.fromisoformat(window["peak_window_end"])
            - date.fromisoformat(window["peak_window_start"])
        ).days <= 7 for window in event["candidate_windows"]))
        self.assertTrue(event["risk_alerts"])
        hindi_fields = [
            event["title"]["hi"],
            event["summary"]["hi"],
            event["verdict_label"]["hi"],
            event["hardship_tier"]["label"]["hi"],
            event["hardship_tier"]["explanation"]["hi"],
            event["lifecycle"]["past_trigger_date"]["label"]["hi"],
            event["lifecycle"]["current_intensity"]["label"]["hi"],
            event["lifecycle"]["resolution_date"]["label"]["hi"],
            event["lifecycle"]["future_recurrence_5yr"]["label"]["hi"],
            event["window_method"]["hi"],
            event["optional_practice"]["hi"],
            event["remedy"]["action"]["hi"],
            event["remedy"]["parhez"]["hi"],
            event["remedy"]["reason"]["hi"],
            *[alert["cause"]["hi"] for alert in event["risk_alerts"]],
            *[alert["parhez"]["hi"] for alert in event["risk_alerts"]],
            *[alert["preventive_note"]["hi"] for alert in event["risk_alerts"]],
            *[note["hi"] for window in event["candidate_windows"] for note in window["supporting_transits"]],
            *[item["remedy"]["action"]["hi"] for window in event["candidate_windows"] for item in window["responsible_planets"]],
            *[item["remedy"]["parhez"]["hi"] for window in event["candidate_windows"] for item in window["responsible_planets"]],
        ]
        self.assertTrue(all(re.search(r"[A-Za-z]", value) is None for value in hindi_fields))
        self.assertNotIn("हर सप्ताह", event["remedy"]["action"]["hi"])
        self.assertTrue(all(
            re.search(r"[A-Za-z]", value) is None
            for value in self.localized_hindi_text(event)
        ))

    def test_event_profiles_have_distinct_periods_and_state_weighted_scores(self) -> None:
        profile = self.main.BirthDetails(
            name="Event Comparison",
            birth_date="2000-01-01",
            birth_time="12:00:00",
            location="Greenwich",
            latitude=0,
            longitude=0,
            utc_offset=0,
            target_date="2024-01-01",
        )
        report = self.main._calculate_birth_report(profile)
        events = {
            goal: self.main.build_event_analysis(report, goal)
            for goal in ("vehicle", "house_property", "job_career", "business_startup", "child_birth", "marriage")
        }
        primary_dates = {
            (event["candidate_windows"][0]["start_date"], event["candidate_windows"][0]["end_date"])
            for event in events.values()
        }
        primary_pairs = {
            (event["candidate_windows"][0]["mahadasha_lord"], event["candidate_windows"][0]["antardasha_lord"])
            for event in events.values()
        }
        self.assertGreaterEqual(len(primary_dates), 3)
        self.assertGreaterEqual(
            len({
                (
                    event["candidate_windows"][0]["start_date"],
                    event["candidate_windows"][0]["end_date"],
                    event["candidate_windows"][0]["mahadasha_lord"],
                    event["candidate_windows"][0]["antardasha_lord"],
                )
                for event in events.values()
            }),
            3,
        )
        self.assertGreaterEqual(len(primary_pairs), 2)
        scores = [event["promise_score"] for event in events.values()]
        self.assertTrue(all(15 <= score <= 95 for score in scores))
        self.assertGreaterEqual(max(scores) - min(scores), 5)
        for event in events.values():
            self.assertIn(event["ease_vs_hardship_score"], range(1, 11))
            self.assertTrue(event["hardship_tier"]["explanation"]["hi"])
            self.assertTrue(event["lifecycle"]["future_recurrence_5yr"]["label"]["hi"])
            remedy_text = " ".join(
                event["remedy"][key]["hi"] for key in ("action", "parhez", "reason")
            )
            self.assertIsNone(re.search(r"[A-Za-z]", remedy_text))
            self.assertNotIn("हर सप्ताह", remedy_text)
            self.assertEqual(event["remedy"]["duration_days"], 43)
        self.assertIsNotNone(events["job_career"]["career_suitability"])
        self.assertIsNotNone(events["business_startup"]["career_suitability"])
        self.assertEqual(
            events["job_career"]["career_suitability"],
            events["business_startup"]["career_suitability"],
        )
        for goal in ("job_career", "business_startup"):
            request = self.main.EventPredictionRequest(profile=profile, goal=goal)
            self.assertEqual(request.goal, goal)
            self.assertEqual(events[goal]["goal"], goal)
        for event in events.values():
            self.assertTrue(event["risk_alerts"])

    def test_wealth_analysis_separates_pressure_relief_and_rin_activation(self) -> None:
        profile = self.main.BirthDetails(
            name="Debt Analysis",
            birth_date="2000-01-01",
            birth_time="12:00:00",
            location="Greenwich",
            latitude=0,
            longitude=0,
            utc_offset=0,
            target_date="2024-01-01",
        )
        report = self.main._calculate_birth_report(profile)
        event = self.main.build_event_analysis(report, "wealth_debt")
        self.assertIsNotNone(event["financial_tracks"])
        self.assertTrue(event["financial_tracks"]["pressure"])
        self.assertTrue(event["financial_tracks"]["relief"])
        self.assertIsInstance(event["karmic_rin_activation"], list)
        for rin in event["karmic_rin_activation"]:
            self.assertTrue(rin["name"]["hi"])
            self.assertTrue(rin["collective_family_remedy"]["hi"])
            for period in rin["active_dasha_periods"]:
                self.assertTrue(period["start_date"] <= period["end_date"])

    def test_city_lookup_returns_selectable_city_state_and_coordinates(self) -> None:
        response = self.client.get("/api/geocode", params={"q": "Jaipur"})
        self.assertEqual(response.status_code, 200)
        place = response.json()["places"][0]
        self.assertEqual(place["name"], "Jaipur")
        self.assertEqual(place["state"], "Rajasthan")
        self.assertEqual(place["country"], "India")
        self.assertAlmostEqual(place["latitude"], 26.91962, places=5)
        self.assertEqual(place["timezone_name"], "Asia/Kolkata")
        self.assertEqual(response.json()["attribution"], "GeoNames")
        self.assertIn("creativecommons.org", response.json()["license_url"])

    def test_city_lookup_rejects_too_short_query(self) -> None:
        response = self.client.get("/api/geocode", params={"q": "x"})
        self.assertEqual(response.status_code, 422)

    def test_api_accepts_a_fractional_non_ist_utc_offset(self) -> None:
        response = self.client.post(
            "/api/chart",
            json={
                "name": "Offset Test",
                "birth_date": "2000-01-01",
                "birth_time": "17:45:00",
                "location": "Kathmandu",
                "latitude": 27.7172,
                "longitude": 85.3240,
                "utc_offset": 5.75,
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["julian_day"], 2451545.0)

    def test_api_uses_selected_city_iana_timezone(self) -> None:
        response = self.client.post(
            "/api/chart",
            json={
                "name": "Timezone Test",
                "birth_date": "2000-01-01",
                "birth_time": "17:45:00",
                "location": "Kathmandu",
                "latitude": 27.7172,
                "longitude": 85.3240,
                "timezone_name": "Asia/Kathmandu",
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        self.assertEqual(result["julian_day"], 2451545.0)
        self.assertEqual(result["birth_details"]["timezone_name"], "Asia/Kathmandu")
        self.assertEqual(result["birth_details"]["utc_offset"], 5.75)

    def test_api_accepts_a_selected_varshphal_age(self) -> None:
        response = self.client.post(
            "/api/chart",
            json={
                "name": "Age Scrubber Test",
                "birth_date": "2000-01-01",
                "birth_time": "12:00:00",
                "location": "Greenwich",
                "latitude": 0,
                "longitude": 0,
                "utc_offset": 0,
                "varshphal_age": 28,
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["varshphal_kundali"]["running_age"], 28)
        self.assertEqual(response.json()["chakkar_info"]["cycle_year"], 28)
        self.assertEqual(response.json()["chakkar_info"]["ruling_planet"], "Mars")
        self.assertEqual(
            response.json()["chakkar_info"]["years_remaining_in_block"],
            5,
        )

    def test_api_matches_two_full_profiles_with_real_sidereal_charts(self) -> None:
        profile_a = {
            "name": "Partner A",
            "gender_or_role": "optional role",
            "birth_date": "2000-01-01",
            "birth_time": "12:00:00",
            "location": "Greenwich",
            "latitude": 51.4779,
            "longitude": 0.0,
            "timezone_name": "Europe/London",
        }
        profile_b = {
            **profile_a,
            "name": "Partner B",
            "gender_or_role": None,
        }
        response = self.client.post(
            "/api/match-kundali",
            json={"partner_a": profile_a, "partner_b": profile_b},
        )
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        self.assertEqual(result["partner_a"]["birth_details"]["location"], "Greenwich")
        self.assertEqual(result["partner_b"]["birth_details"]["timezone_name"], "Europe/London")
        self.assertEqual(len(result["partner_a"]["janam_kundali"]["planetary_positions"]), 9)
        self.assertIn("nakshatra", result["partner_a"]["panchang"])
        self.assertGreaterEqual(result["ashtakoota"]["total_score"], 25)
        self.assertEqual(result["ashtakoota"]["maximum_score"], 36)
        self.assertEqual(len(result["ashtakoota"]["breakdown"]), 8)
        self.assertIn("partner_a", result["manglik_analysis"])
        self.assertIn("cross_chart", result["lal_kitab_compatibility"])

    def test_api_rejects_missing_or_conflicting_timezone_input(self) -> None:
        payload = {
            "name": "Timezone Validation",
            "birth_date": "2000-01-01",
            "birth_time": "12:00:00",
            "location": "Greenwich",
            "latitude": 51.4779,
            "longitude": 0.0,
        }
        missing_timezone = self.client.post("/api/chart", json=payload)
        conflicting_timezones = self.client.post(
            "/api/chart",
            json={**payload, "utc_offset": 0, "timezone_name": "Europe/London"},
        )
        self.assertEqual(missing_timezone.status_code, 422)
        self.assertEqual(conflicting_timezones.status_code, 422)


if __name__ == "__main__":
    unittest.main()


class SlimChartTests(unittest.TestCase):
    def test_slim_chart_drops_unused_sections_but_keeps_ui_keys(self) -> None:
        body = {
            "name": "T", "birth_date": "1990-01-01", "birth_time": "12:00",
            "location": "Delhi", "latitude": 28.65, "longitude": 77.23,
            "timezone_name": "Asia/Kolkata",
        }
        client = FastTestClient(importlib.import_module("main").app)
        full = client.post("/api/chart", json=body)
        slim = client.post("/api/chart", json=body, params={"slim": "true"})
        self.assertEqual(slim.status_code, 200, slim.text)
        self.assertLess(len(slim.content), len(full.content) * 0.6)
        data = slim.json()
        for key in ("planetary_positions", "vimshottari_dasha", "harmonized_event_predictions", "prioritized_remedies", "divisional_charts"):
            self.assertIn(key, data)
        self.assertNotIn("janam_kundali", data)
        self.assertNotIn("planet_profiles", data["vimshottari_dasha"])
