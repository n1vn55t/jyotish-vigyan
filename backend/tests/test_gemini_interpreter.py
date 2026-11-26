"""Tests verifying that Gemini/Template narration strictly uses deterministic pre-computed JSON."""

import asyncio
import json
import unittest

from gemini_interpreter import (
    _SYSTEM_PROMPT,
    _build_gemini_prompt,
    _generate_vedic_reading,
    build_deterministic_facts_payload,
)
from main import BirthDetails, _calculate_birth_report


class GeminiInterpreterGroundingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        details = BirthDetails(
            name="Arjun Sharma",
            birth_date="1995-10-24",
            birth_time="10:30",
            location="New Delhi, Delhi, India",
            latitude=28.6139,
            longitude=77.2090,
            timezone_name="Asia/Kolkata",
        )
        cls.report = _calculate_birth_report(details)

    def test_deterministic_facts_payload_contains_precomputed_engine_outputs(self):
        facts = build_deterministic_facts_payload(self.report, focus="career", language="hi")
        self.assertEqual(facts["native"]["name"], "Arjun Sharma")
        self.assertIn("Saturn", facts["retrograde_planets"])
        self.assertIn("kp_script", facts["planets"]["Saturn"])
        self.assertEqual(facts["focus_events"][0]["goal"], "job_career")

        # Must carry exact precomputed unified_score and DBA windows without modification
        expected_score = self.report["harmonized_event_predictions"]["job_career"]["unified_score"]
        self.assertEqual(facts["focus_events"][0]["unified_score"], expected_score)
        self.assertTrue(len(facts["focus_events"][0]["top_dba_windows"]) >= 1)

    def test_gemini_prompt_enforces_no_llm_calculations_and_embeds_json(self):
        self.assertIn("NEVER calculate", _SYSTEM_PROMPT)
        prompt = _build_gemini_prompt(self.report, focus="overall", language="en")
        self.assertIn("deterministic_chart_facts:", prompt)
        self.assertIn('"unified_score":', prompt)
        self.assertIn('"csl_promise_status":', prompt)
        self.assertIn('"top_dba_windows":', prompt)

    def test_offline_narrator_cites_exact_deterministic_dba_and_score(self):
        async def collect():
            chunks = []
            async for sse in _generate_vedic_reading(self.report, "career", "en"):
                if sse.startswith("data:"):
                    obj = json.loads(sse[5:].strip())
                    if "text" in obj:
                        chunks.append(obj["text"])
            return "".join(chunks)

        text = asyncio.run(collect())
        job_ev = self.report["harmonized_event_predictions"]["job_career"]
        expected_score = str(job_ev["unified_score"])
        expected_win = job_ev["kp_nadi"]["timing"]["windows"][0]
        self.assertIn(expected_score, text)
        self.assertIn(expected_win["start_date"], text)
        self.assertIn(expected_win["dba_label"], text)


if __name__ == "__main__":
    unittest.main()
