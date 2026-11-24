"""
AI Chart Interpretation — powered by Gemini API (google-genai >= 3.2.0)

Exposes a FastAPI StreamingResponse that feeds the chart data into
gemini-4-hydrogen and streams the astrological reading back as SSE.
"""

from __future__ import annotations

import json
import os
from typing import Any, AsyncGenerator

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from google import genai

# ---------------------------------------------------------------------------
# Router — mounted in main.py via  app.include_router(ai_router)
# ---------------------------------------------------------------------------
ai_router = APIRouter()

# ---------------------------------------------------------------------------
# Request schema
# ---------------------------------------------------------------------------
class AIInterpretRequest(BaseModel):
    chart_data: dict[str, Any]       # full chart JSON returned by /api/chart
    focus: str = "overall"           # "overall" | "career" | "relationships" | "health"
    language: str = "en"             # "en" | "hi"


# ---------------------------------------------------------------------------
# System prompt for the astrology AI
# ---------------------------------------------------------------------------
_SYSTEM_PROMPT = """You are Jyotish Guru, a wise, empathetic, and learned Vedic astrologer with deep knowledge of:
- Jyotish (Vedic astrology) — Lagna, Rashi, Nakshatras, Dashas
- Western astrology — houses, aspects, planetary dignities
- Lal Kitab remedies
- KP (Krishnamurti Paddhati) system

When given a birth chart, you:
1. Greet the native by name warmly.
2. Identify the Lagna (Ascendant) sign and its lord — explain its core meaning.
3. Highlight 3-5 most significant planetary placements and their implications.
4. Describe the active Vimshottari Dasha period and its themes.
5. Comment on the strongest yogas (combinations) present.
6. Offer 2-3 practical, positive reflection points (never fatalistic).
7. Mention one Lal Kitab remedy or simple spiritual practice.
8. Close with an encouraging message.

Style: warm, thoughtful, conversational — not robotic bullet lists. Use short paragraphs.
Always end with: *This reading is for reflective and educational purposes only.*
"""

_FOCUS_PROMPTS = {
    "overall":       "Give a comprehensive holistic reading covering all life areas.",
    "career":        "Focus especially on career, profession, wealth, and public standing (houses 2, 6, 10, 11).",
    "relationships": "Focus especially on partnerships, marriage, and close relationships (houses 4, 7, 8).",
    "health":        "Focus especially on health, vitality, and well-being (houses 1, 6, 8, 12).",
}

_LANGUAGE_NOTES = {
    "en": "",
    "hi": "Respond entirely in Hindi (Devanagari script). Use polite आप form.",
}


# ---------------------------------------------------------------------------
# SSE streaming generator
# ---------------------------------------------------------------------------
async def _stream_interpretation(
    chart_data: dict[str, Any],
    focus: str,
    language: str,
) -> AsyncGenerator[str, None]:
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        yield f"data: {json.dumps({'error': 'GEMINI_API_KEY environment variable is not set.'})}\n\n"
        return

    # Extract birth details safely (supports both flat and nested structures)
    birth_details = chart_data.get("birth_details", {})
    name = chart_data.get("name") or birth_details.get("name", "the native")
    birth_date = birth_details.get("date") or chart_data.get("birth_date", "")
    birth_time = birth_details.get("time") or chart_data.get("birth_time", "")
    location = birth_details.get("location") or chart_data.get("location", "")
    ascendant = chart_data.get("ascendant", "")
    house_system = chart_data.get("house_system", "Whole Sign")

    # Zodiac signs mapping
    zodiac_names = [
        "Aries", "Taurus", "Gemini", "Cancer",
        "Leo", "Virgo", "Libra", "Scorpio",
        "Sagittarius", "Capricorn", "Aquarius", "Pisces"
    ]

    planets = chart_data.get("planetary_positions", {})
    planets_lines = []
    for p, v in planets.items():
        if isinstance(v, dict):
            lon = v.get("longitude", 0.0)
            house = v.get("house", "?")
            try:
                sign_idx = int(float(lon) // 30) % 12
                sign_name = zodiac_names[sign_idx]
            except (ValueError, TypeError):
                sign_name = "?"
            planets_lines.append(f"  {p}: {lon}° · Sign: {sign_name} · House: {house}")
    planets_text = "\n".join(planets_lines)

    # Dasha info (if present)
    dasha_info = ""
    vd = chart_data.get("vimshottari_dasha", {})
    if vd:
        active = vd.get("active_period", {})
        if active:
            maha = active.get("mahadasha", {})
            antar = active.get("antardasha", {})
            maha_lord = maha.get("lord") if isinstance(maha, dict) else str(maha)
            antar_lord = antar.get("lord") if isinstance(antar, dict) else str(antar)
            end_date = (antar.get("end_date") if isinstance(antar, dict) else None) or (maha.get("end_date") if isinstance(maha, dict) else "?")
            dasha_info = f"\nActive Vimshottari Dasha: {maha_lord} / {antar_lord} (until {end_date})"

    # Yogas
    yogas = chart_data.get("karya_siddhi_yogas", {})
    yogas_text = ""
    if yogas:
        highlights = []
        for goal, info in list(yogas.items())[:5]:
            if isinstance(info, dict) and info.get("verdict"):
                highlights.append(f"  {goal}: {info['verdict']}")
        if highlights:
            yogas_text = "\nKey Yogas:\n" + "\n".join(highlights)

    focus_instruction = _FOCUS_PROMPTS.get(focus, _FOCUS_PROMPTS["overall"])
    lang_note = _LANGUAGE_NOTES.get(language, "")

    user_message = f"""Please interpret this birth chart for {name}.

Birth Details:
  Name: {name}
  Date: {birth_date}  Time: {birth_time}
  Location: {location}
  Ascendant: {ascendant}° ({house_system} houses)

Planetary Positions:
{planets_text}
{dasha_info}
{yogas_text}

Focus instruction: {focus_instruction}
{lang_note}
"""

    model_name = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")

    try:
        client = genai.Client(api_key=api_key)
        # Standard Google GenAI SDK stream call
        if hasattr(client, "models") and hasattr(client.models, "generate_content_stream"):
            from google.genai import types
            config = types.GenerateContentConfig(
                system_instruction=_SYSTEM_PROMPT,
                temperature=0.7,
            )
            response_stream = client.models.generate_content_stream(
                model=model_name,
                contents=user_message,
                config=config,
            )
            total_tokens = 0
            for chunk in response_stream:
                if chunk.text:
                    payload = json.dumps({"text": chunk.text})
                    yield f"data: {payload}\n\n"
                if hasattr(chunk, "usage_metadata") and chunk.usage_metadata:
                    total_tokens = getattr(chunk.usage_metadata, "total_token_count", total_tokens)
            yield f"data: {json.dumps({'done': True, 'total_tokens': total_tokens})}\n\n"
        elif hasattr(client, "interactions"):
            stream = client.interactions.create(
                model=model_name,
                system_instruction=_SYSTEM_PROMPT,
                input=user_message,
                stream=True,
                store=False,
            )
            for event in stream:
                if event.event_type == "step.delta":
                    delta = event.delta
                    if delta and delta.type == "text" and delta.text:
                        payload = json.dumps({"text": delta.text})
                        yield f"data: {payload}\n\n"
                elif event.event_type == "interaction.completed":
                    usage = getattr(event.interaction, "usage", None)
                    meta = {}
                    if usage:
                        meta["total_tokens"] = getattr(usage, "total_tokens", None)
                    yield f"data: {json.dumps({'done': True, **meta})}\n\n"
    except Exception as exc:  # noqa: BLE001
        err_payload = json.dumps({"error": str(exc)})
        yield f"data: {err_payload}\n\n"


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------
@ai_router.post("/api/ai-interpret")
async def ai_interpret(request: AIInterpretRequest) -> StreamingResponse:
    """Stream a Gemini-powered astrological reading for the given chart."""
    focus = request.focus if request.focus in _FOCUS_PROMPTS else "overall"
    language = request.language if request.language in _LANGUAGE_NOTES else "en"

    return StreamingResponse(
        _stream_interpretation(request.chart_data, focus, language),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
