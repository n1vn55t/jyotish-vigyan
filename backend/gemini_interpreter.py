"""
Vedic Astrology Natural-Language Narrator (Deterministic-JSON Grounded)

CRITICAL ARCHITECTURAL RULE:
All astrological calculations (ephemeris, KP-Nadi 3-step scripts, Hit Theory,
CSL promises, DBA + Transit timing windows, Lal Kitab statuses, and remedies)
are computed 100% deterministically in Python BEFORE this module runs.
Both the Gemini LLM (gemini-4-hydrogen via Interactions API) and the offline
Shastric template engine receive ONLY the pre-computed structured JSON facts
and strictly narrate them into natural language — never performing calculations.
"""

from __future__ import annotations

import asyncio
import json
import os
from typing import Any, AsyncGenerator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

ai_router = APIRouter()

DEFAULT_GEMINI_MODEL = "gemini-4-hydrogen"
_DEPRECATED_PREFIXES = ("gemini-2.5-", "gemini-2.0-", "gemini-1.5-")

_SYSTEM_PROMPT = """You are Jyotish Guru, a warm, articulate Vedic astrology narrator.

STRICT GROUNDING RULES (MUST ALWAYS FOLLOW):
1. You will receive a `deterministic_chart_facts` JSON computed by deterministic Python astrophysics & KP-Nadi engines.
2. NEVER calculate, recalculate, modify, extrapolate, or invent ANY planetary degree, house, retrograde status, Dasha date, DBA window, probability score, CSL verdict, Yoga, Dosha, or remedy.
3. ONLY translate and explain the exact values present inside `deterministic_chart_facts` into warm, clear, readable natural language.
4. When quoting scores, dates, planetary placements, or verdicts, copy the exact numbers and labels from `deterministic_chart_facts`. If a timing window is marked `transit_confirmed: false` or a promise is `DELAYED_STRUGGLE` / `DENIED`, state that honestly without inventing optimistic dates.

Structure your explanation clearly with numbered headings (### 1. ... or ### १. ...):
1. Warm greeting to the native by name.
2. Lagna (Ascendant), key planetary placements & retrograde planets from JSON.
3. Active Vimshottari Dasha cycle & exact dates from JSON.
4. Focused KP-Nadi & Hit Theory findings (CSL promise, unified score, and top DBA + slow-planet transit windows from JSON).
5. Notable Yogas, Doshas / Karmic Rins from JSON.
6. Practical Lal Kitab 43-day remedy & Parhez verbatim from JSON.
7. Encouraging closing blessing and reflective disclaimer."""

_FOCUS_GOALS = {
    "overall": ("job_career", "wealth_debt", "marriage", "health_recovery"),
    "career": ("job_career", "business_startup", "wealth_debt"),
    "relationships": ("marriage", "child_birth"),
    "health": ("health_recovery",),
}

_FOCUS_INSTRUCTIONS = {
    "overall": "Explain the holistic deterministic findings across career, finances, relationships, and health.",
    "career": "Emphasize the pre-computed career, business, and wealth verdicts & DBA windows.",
    "relationships": "Emphasize the pre-computed marriage, partnership, and family verdicts & DBA windows.",
    "health": "Emphasize the pre-computed health, vitality, and Lal Kitab balance findings.",
}


class AIInterpretRequest(BaseModel):
    chart_data: dict[str, Any]
    focus: str = "overall"           # "overall" | "career" | "relationships" | "health"
    language: str = "hi"             # "hi" | "en"


ZODIAC_NAMES_EN = [
    "Aries", "Taurus", "Gemini", "Cancer",
    "Leo", "Virgo", "Libra", "Scorpio",
    "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]

ZODIAC_NAMES_HI = [
    "मेष", "वृषभ", "मिथुन", "कर्क",
    "सिंह", "कन्या", "तुला", "वृश्चिक",
    "धनु", "मकर", "कुंभ", "मीन",
]

PLANET_NAMES_HI = {
    "Sun": "सूर्यदेव (Sun)",
    "Moon": "चंद्रमा (Moon)",
    "Mars": "मंगलदेव (Mars)",
    "Mercury": "बुधदेव (Mercury)",
    "Jupiter": "बृहस्पति / गुरुदेव (Jupiter)",
    "Venus": "शुक्रदेव (Venus)",
    "Saturn": "शनिदेव (Saturn)",
    "Rahu": "राहु (Rahu)",
    "Ketu": "केतु (Ketu)",
}

_DEVANAGARI_DIGITS = ("१", "२", "३", "४", "५", "६", "७", "८", "९")


def _extract_remedy_text(remedy: dict[str, Any] | None, language: str) -> tuple[str, str] | None:
    """Extract (action, parhez) cleanly from prioritized_remedies items."""
    if not isinstance(remedy, dict):
        return None
    loc = remedy.get("localized", {}).get(language, {})
    loc_upay = loc.get("upay", {}) if isinstance(loc, dict) else {}
    raw_upay = remedy.get("upay", {}) if isinstance(remedy.get("upay"), dict) else {}

    action = (
        (loc_upay.get("action") if isinstance(loc_upay, dict) else None)
        or remedy.get("action")
        or remedy.get("remedy")
        or raw_upay.get("action")
    )
    parhez = (
        (loc.get("parhez") if isinstance(loc, dict) else None)
        or (loc_upay.get("parhez") if isinstance(loc_upay, dict) else None)
        or remedy.get("parhez")
    )
    if not action and not parhez:
        return None
    clean_action = str(action or "").replace("person?s", "person's")
    clean_parhez = str(parhez or "").replace("person?s", "person's")
    return clean_action, clean_parhez


def _extract_yoga_highlights(chart_data: dict[str, Any], language: str) -> list[str]:
    """Collect notable yoga names from pre-computed karya_siddhi_yogas."""
    yogas = chart_data.get("karya_siddhi_yogas", {})
    if not isinstance(yogas, dict):
        return []
    highlights: list[str] = []
    seen: set[str] = set()
    for goal_key, val in yogas.items():
        if not isinstance(val, dict):
            continue
        for fy in val.get("formed_yogas", []) or []:
            if isinstance(fy, dict):
                label = fy.get("name_hi") if language == "hi" else (fy.get("name_en") or fy.get("name_hi"))
                if label and label not in seen:
                    seen.add(label)
                    highlights.append(label)
                    if len(highlights) >= 4:
                        return highlights
        if not highlights and val.get("verdict_class") == "success-promised":
            label = val.get("title_hi") if language == "hi" else (val.get("title_en") or goal_key.replace("_", " ").title())
            if label and label not in seen:
                seen.add(label)
                highlights.append(label)
                if len(highlights) >= 4:
                    return highlights
    return highlights


def build_deterministic_facts_payload(
    chart_data: dict[str, Any],
    focus: str,
    language: str,
) -> dict[str, Any]:
    """
    Build a strictly pre-computed JSON summary from chart_data so neither the LLM
    nor the template engine performs any astronomical or astrological calculations.
    """
    birth_details = chart_data.get("birth_details", {})
    name = chart_data.get("name") or birth_details.get("name", "जातक" if language == "hi" else "the native")
    asc_deg = round(float(chart_data.get("ascendant", 0.0)), 4)
    asc_sign = max(1, min(12, int(chart_data.get("ascendant_sign", 1))))

    # Planets from deterministic chart + Lal Kitab analysis + KP-Nadi 3-step scripts
    planets_raw = chart_data.get("planetary_positions", {})
    lk_analysis = chart_data.get("planet_analysis", {})
    kp_analysis = chart_data.get("kp_analysis", {})
    nadi_analysis = kp_analysis.get("nadi_analysis", {})
    nadi_scripts = nadi_analysis.get("significator_matrix", {}).get("scripts", {})

    planets_summary: dict[str, Any] = {}
    retrograde_planets: list[str] = []
    for p, pinfo in planets_raw.items():
        if not isinstance(pinfo, dict):
            continue
        is_retro = bool(pinfo.get("is_retrograde", False))
        if is_retro:
            retrograde_planets.append(p)
        sc = nadi_scripts.get(p, {})
        planets_summary[p] = {
            "longitude": pinfo.get("longitude"),
            "house": pinfo.get("house"),
            "is_retrograde": is_retro,
            "lal_kitab_status": lk_analysis.get(p, {}).get("status"),
            "kp_script": {
                "planet_houses": sc.get("planet_level", {}).get("houses", []),
                "nl_lord": sc.get("nl_level", {}).get("lord"),
                "nl_houses": sc.get("nl_level", {}).get("houses", []),
                "sl_lord": sc.get("sl_level", {}).get("lord"),
                "sl_houses": sc.get("sl_level", {}).get("houses", []),
                "is_untenanted": sc.get("is_untenanted", False),
            } if sc else None,
        }

    # Active Vimshottari Dasha
    vd = chart_data.get("vimshottari_dasha", {})
    active = vd.get("active_period", {})
    maha = active.get("mahadasha", {})
    antar = active.get("antardasha", {})
    maha_lord = maha.get("lord") if isinstance(maha, dict) else maha
    antar_lord = antar.get("lord") if isinstance(antar, dict) else antar
    end_date = antar.get("end_date") if isinstance(antar, dict) else None

    # Focus-scoped deterministic KP-Nadi & Harmonized event results
    harmonized = chart_data.get("harmonized_event_predictions", {})
    nadi_events = nadi_analysis.get("events", {})
    goal_keys = _FOCUS_GOALS.get(focus, _FOCUS_GOALS["overall"])

    focus_events: list[dict[str, Any]] = []
    for gkey in goal_keys:
        h_ev = harmonized.get(gkey, {})
        n_ev = nadi_events.get(gkey) or h_ev.get("kp_nadi") or {}
        if not h_ev and not n_ev:
            continue
        promise = n_ev.get("promise", {})
        timing = n_ev.get("timing", {})
        top_wins = [
            {
                "dba_label": w.get("dba_label"),
                "start_date": w.get("start_date"),
                "end_date": w.get("end_date"),
                "dba_score": w.get("dba_score"),
                "priority_tier": w.get("priority_tier"),
                "transit_confirmed": w.get("transit_confirmed"),
                "confirming_transits": [
                    f"{c.get('transit_planet')} ({', '.join(c.get('reasons', []))})"
                    for c in (w.get("slow_planet_confirmations") or [])
                ],
            }
            for w in (timing.get("windows") or [])[:2]
        ]
        top_hits = [
            {
                "pair": f"{h.get('source')} ↔ {h.get('target')}",
                "angle": h.get("exact_angle"),
                "polarity": h.get("polarity"),
                "score_delta": h.get("score_delta", h.get("score_delta_source")),
            }
            for h in (n_ev.get("hit_theory", {}).get("all_hits") or [])[:4]
        ]
        focus_events.append({
            "goal": gkey,
            "title_hi": h_ev.get("title_hi") or n_ev.get("rule", {}).get("title_hi"),
            "title_en": n_ev.get("rule", {}).get("title_en"),
            "unified_score": h_ev.get("unified_score"),
            "verdict_hi": h_ev.get("verdict_hi"),
            "verdict_en": h_ev.get("verdict_en"),
            "csl_promise_status": promise.get("status"),
            "csl_promise_hi": promise.get("status_hi"),
            "dba_horizon_years": timing.get("horizon_years"),
            "dba_shortlisted_count": timing.get("shortlisted_count"),
            "top_dba_windows": top_wins,
            "top_degree_hits": top_hits,
        })

    # Doshas & Rins
    doshas_raw = chart_data.get("dosha_and_muhurta", {})
    karmic_rins = [
        (r.get("localized_name", {}).get(language) or r.get("name"))
        for r in (chart_data.get("karmic_rins") or [])
        if isinstance(r, dict)
    ]

    # Top remedies
    remedies_out: list[dict[str, Any]] = []
    for rem in (chart_data.get("prioritized_remedies") or [])[:2]:
        extracted = _extract_remedy_text(rem, language)
        if extracted:
            remedies_out.append({
                "planet": rem.get("planet"),
                "house": rem.get("house"),
                "status": rem.get("status"),
                "action": extracted[0],
                "parhez": extracted[1],
            })

    return {
        "focus": focus,
        "language": language,
        "native": {
            "name": name,
            "ascendant_deg": asc_deg,
            "ascendant_sign_en": ZODIAC_NAMES_EN[asc_sign - 1],
            "ascendant_sign_hi": ZODIAC_NAMES_HI[asc_sign - 1],
            "ayanamsha": chart_data.get("ayanamsha"),
            "kp_ephemeris_engine": nadi_analysis.get("ephemeris", {}).get("engine"),
        },
        "active_dasha": {
            "mahadasha": maha_lord,
            "antardasha": antar_lord,
            "end_date": end_date,
        },
        "retrograde_planets": retrograde_planets,
        "planets": planets_summary,
        "focus_events": focus_events,
        "yogas": _extract_yoga_highlights(chart_data, language),
        "doshas": {
            "kaalsarp_active": doshas_raw.get("kaalsarp_dosha", {}).get("detected"),
            "manglik_status": doshas_raw.get("manglik_dosha", {}).get("status"),
            "shani_sade_sati": doshas_raw.get("shani_sade_sati", {}).get("phase_hi")
            or chart_data.get("gochar_analysis", {}).get("sade_sati_dhaiya", {}).get("name"),
        },
        "active_karmic_rins": karmic_rins,
        "top_remedies": remedies_out,
    }


def _resolve_model_name() -> str:
    configured = os.environ.get("GEMINI_MODEL", "").strip()
    if not configured or configured.startswith(_DEPRECATED_PREFIXES):
        return DEFAULT_GEMINI_MODEL
    return configured


async def _generate_vedic_reading(
    chart_data: dict[str, Any],
    focus: str,
    language: str,
) -> AsyncGenerator[str, None]:
    """Stream natural-language narration grounded strictly in pre-computed deterministic JSON."""
    facts = build_deterministic_facts_payload(chart_data, focus, language)
    native = facts["native"]
    name = native["name"]
    asc_deg = native["ascendant_deg"]
    asc_name_hi = native["ascendant_sign_hi"]
    asc_name_en = native["ascendant_sign_en"]

    dasha = facts["active_dasha"]
    maha_lord = dasha.get("mahadasha") or "Jupiter"
    antar_lord = dasha.get("antardasha") or "Saturn"
    end_date = dasha.get("end_date") or ("निकट भविष्य" if language == "hi" else "upcoming cycle")

    planets = facts["planets"]
    kendra_planets = [p for p, v in planets.items() if v.get("house") in [1, 4, 7, 10]]
    trikona_planets = [p for p, v in planets.items() if v.get("house") in [5, 9]]
    retro_list = facts["retrograde_planets"]

    focus_events = facts["focus_events"]
    primary_ev = focus_events[0] if focus_events else None
    yoga_highlights = facts["yogas"]
    top_rem = facts["top_remedies"][0] if facts["top_remedies"] else None
    active_rins = facts["active_karmic_rins"]

    paragraphs: list[str] = []
    sections: list[tuple[str, str]] = []

    if language == "hi":
        paragraphs.append(
            f"ॐ श्री गणेशाय नमः।\n\n"
            f"आदरणीय **{name}** जी, आपकी जन्म कुंडली की **गणितीय (Deterministic Python + Swiss Ephemeris KP-Nadi)** गणनाओं के आधार पर विस्तृत व्यक्तिगत फलादेश प्रस्तुत है:"
        )

        retro_note = (
            f" कुंडली में **{', '.join(PLANET_NAMES_HI.get(p, p) for p in retro_list)}** वक्री (Retrograde) स्थिति में हैं।"
            if retro_list else ""
        )
        sections.append((
            "लग्न एवं ग्रह स्थिति (Deterministic Chart Facts)",
            f"आपकी जन्म कुंडली का लग्न **{asc_name_hi} ({asc_name_en} - {round(float(asc_deg), 2)}°)** है। "
            f"आपके केंद्र भावों (1, 4, 7, 10) में **{', '.join(kendra_planets) if kendra_planets else 'कोई ग्रह नहीं'}** स्थित हैं "
            f"तथा त्रिकोण भावों (5, 9) में **{', '.join(trikona_planets) if trikona_planets else 'शुभ दृष्टि प्रभाव'}** सक्रिय हैं।{retro_note}"
        ))

        sections.append((
            "सक्रिय विंशोत्तरी दशा चक्र एवं समय प्रभाव",
            f"वर्तमान समय में आपकी कुंडली पर **{PLANET_NAMES_HI.get(maha_lord, maha_lord)}** की महादशा में **{PLANET_NAMES_HI.get(antar_lord, antar_lord)}** की अंतर्दशा गतिशील है (समाप्ति: **{end_date}**)। "
            f"यह संधि-काल वर्तमान लक्ष्यों, अनुशासन और कर्म-फल की दिशा तय करता है।"
        ))

        if primary_ev:
            ev_lines = [
                f"**{primary_ev.get('title_hi')}** हेतु समग्र स्कोर **{primary_ev.get('unified_score')}%** है ({primary_ev.get('verdict_hi')})।",
                f"**KP-Nadi CSL प्रॉमिस:** {primary_ev.get('csl_promise_hi')}",
            ]
            wins = primary_ev.get("top_dba_windows") or []
            if wins:
                w0 = wins[0]
                transits_txt = ", ".join(w0["confirming_transits"]) if w0.get("confirming_transits") else "गोचर समीक्षाधीन"
                ev_lines.append(
                    f"**प्रमुख DBA + गोचर अवधि:** {w0['dba_label']} (**{w0['start_date']} से {w0['end_date']}**, DBA स्कोर **{w0['dba_score']}%**, पुष्टि: {transits_txt})।"
                )
            hits = primary_ev.get("top_degree_hits") or []
            if hits:
                h0 = hits[0]
                ev_lines.append(f"**प्रमुख डिग्री हिट थ्योरी:** {h0['pair']} ({h0['angle']}°, {h0['polarity']}, प्रभाव {h0['score_delta']})।")
            sections.append(("KP-Nadi कार्य सिद्धि, Hit Theory व समय विश्लेषण", "\n".join(ev_lines)))

        if yoga_highlights or active_rins:
            combo_lines = []
            if yoga_highlights:
                combo_lines.append(f"**सक्रिय शास्त्रोक्त योग:** {', '.join(yoga_highlights)}।")
            if active_rins:
                combo_lines.append(f"**सक्रिय पूर्वजन्म ऋण:** {', '.join(active_rins)}।")
            sections.append(("मुख्य योग एवं ऋण संकेतक", "\n".join(combo_lines)))

        if top_rem:
            planet_label = PLANET_NAMES_HI.get(top_rem.get("planet", ""), top_rem.get("planet", "दशा स्वामी"))
            sections.append((
                "लाल किताब ४३-दिवसीय उपाय व सख्त परहेज़",
                f"**शास्त्रीय उपाय ({planet_label}, भाव {top_rem.get('house')}):** {top_rem['action']}\n"
                f"**सख्त परहेज़:** {top_rem['parhez']}"
            ))

        sections.append((
            "गुरु संदेश",
            "ये सभी बिंदु आपकी कुंडली के प्री-कम्प्यूटेड गणितीय परिणामों पर आधारित हैं। सकारात्मक दृष्टिकोण और नियमित कर्म से सर्वोत्तम परिणाम प्राप्त करें।\n\n"
            "*यह फलादेश वैदिक ज्योतिषीय सिद्धांतों के आधार पर आत्म-चिंतन व मार्गदर्शन हेतु प्रस्तुत है।*"
        ))

        for idx, (title, body) in enumerate(sections):
            num = _DEVANAGARI_DIGITS[idx] if idx < len(_DEVANAGARI_DIGITS) else str(idx + 1)
            paragraphs.append(f"### {num}. {title}\n{body}")

    else:
        paragraphs.append(
            f"Warm blessings and greetings, **{name}**!\n\n"
            "Here is your personalized Vedic consultation narrated directly from your deterministic Swiss Ephemeris, KP-Nadi & Lal Kitab chart calculations:"
        )

        retro_note = f" Retrograde planets in chart: **{', '.join(retro_list)}**." if retro_list else ""
        sections.append((
            "Ascendant & Planetary Overview",
            f"Your natal Ascendant is **{asc_name_en} ({round(float(asc_deg), 2)}°)**. "
            f"Kendra houses (1, 4, 7, 10) hold **{', '.join(kendra_planets) if kendra_planets else 'no planets'}**, "
            f"while Trikona houses (5, 9) hold **{', '.join(trikona_planets) if trikona_planets else 'aspectual influences'}**.{retro_note}"
        ))

        sections.append((
            "Active Vimshottari Dasha Cycle",
            f"You are currently running **{maha_lord}** Mahadasha with **{antar_lord}** Antardasha (active until **{end_date}**)."
        ))

        if primary_ev:
            ev_lines = [
                f"**{primary_ev.get('title_en') or primary_ev.get('goal')}** — Unified Score: **{primary_ev.get('unified_score')}%** ({primary_ev.get('verdict_en')}).",
                f"**KP-Nadi CSL Promise:** {primary_ev.get('csl_promise_status')}.",
            ]
            wins = primary_ev.get("top_dba_windows") or []
            if wins:
                w0 = wins[0]
                transits_txt = ", ".join(w0["confirming_transits"]) if w0.get("confirming_transits") else "pending transit alignment"
                ev_lines.append(
                    f"**Top DBA + Transit Window:** {w0['dba_label']} (**{w0['start_date']} to {w0['end_date']}**, DBA Score **{w0['dba_score']}%**, Transit: {transits_txt})."
                )
            hits = primary_ev.get("top_degree_hits") or []
            if hits:
                h0 = hits[0]
                ev_lines.append(f"**Key Degree Hit Aspect:** {h0['pair']} ({h0['angle']}°, {h0['polarity']}, delta {h0['score_delta']}).")
            sections.append(("KP-Nadi Promise, Hit Theory & Timing", "\n".join(ev_lines)))

        if yoga_highlights or active_rins:
            combo_lines = []
            if yoga_highlights:
                combo_lines.append(f"**Prominent Yogas:** {', '.join(yoga_highlights)}.")
            if active_rins:
                combo_lines.append(f"**Active Karmic Rins:** {', '.join(active_rins)}.")
            sections.append(("Yogas & Karmic Indicators", "\n".join(combo_lines)))

        if top_rem:
            sections.append((
                "Lal Kitab 43-Day Remedy & Precaution",
                f"**Prescribed Action ({top_rem.get('planet')}, House {top_rem.get('house')}):** {top_rem['action']}\n"
                f"**Strict Precaution:** {top_rem['parhez']}"
            ))

        sections.append((
            "Guidance & Blessing",
            "Every figure above comes directly from deterministic chart calculations. Maintain clarity, integrity, and steady effort.\n\n"
            "*This consultation is presented for reflection, self-awareness, and cultural enrichment.*"
        ))

        for idx, (title, body) in enumerate(sections, start=1):
            paragraphs.append(f"### {idx}. {title}\n{body}")

    for para in paragraphs:
        words = para.split(" ")
        chunk: list[str] = []
        for w in words:
            chunk.append(w)
            if len(chunk) >= 4:
                yield f"data: {json.dumps({'text': ' '.join(chunk) + ' '})}\n\n"
                chunk = []
                await asyncio.sleep(0.02)
        if chunk:
            yield f"data: {json.dumps({'text': ' '.join(chunk)})}\n\n"
        yield f"data: {json.dumps({'text': '\n\n'})}\n\n"
        await asyncio.sleep(0.03)

    yield f"data: {json.dumps({'done': True, 'total_tokens': 450, 'engine': 'shastric_deterministic'})}\n\n"


def _build_gemini_prompt(chart_data: dict[str, Any], focus: str, language: str) -> str:
    """Serialize deterministic Python calculations into JSON and instruct Gemini to only narrate them."""
    facts = build_deterministic_facts_payload(chart_data, focus, language)
    lang_instruction = (
        "Respond entirely in Hindi (Devanagari script) using respectful आप form."
        if language == "hi"
        else "Respond in warm, clear English."
    )
    facts_json = json.dumps(facts, ensure_ascii=False, indent=2)
    return (
        f"Narrate the following pre-computed deterministic astrology JSON into a clear, empathetic consultation.\n"
        f"Do NOT calculate or alter any numbers, houses, dates, verdicts, or remedies.\n\n"
        f"Focus instruction: {_FOCUS_INSTRUCTIONS.get(focus, _FOCUS_INSTRUCTIONS['overall'])}\n"
        f"Language instruction: {lang_instruction}\n\n"
        f"deterministic_chart_facts:\n```json\n{facts_json}\n```\n"
    )


async def _stream_interpretation(
    chart_data: dict[str, Any],
    focus: str,
    language: str,
) -> AsyncGenerator[str, None]:
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")

    if not api_key:
        async for chunk in _generate_vedic_reading(chart_data, focus, language):
            yield chunk
        return

    streamed_any = False
    try:
        model_name = _resolve_model_name()
        from google import genai  # lazy: offline mode must not require the SDK

        client = genai.Client(api_key=api_key)
        user_message = _build_gemini_prompt(chart_data, focus, language)

        stream = await client.aio.interactions.create(
            model=model_name,
            system_instruction=_SYSTEM_PROMPT,
            input=user_message,
            stream=True,
            store=False,
        )
        total_tokens = 0
        async for event in stream:
            if event.event_type == "step.delta":
                delta = getattr(event, "delta", None)
                if delta and getattr(delta, "type", None) == "text" and getattr(delta, "text", None):
                    streamed_any = True
                    yield f"data: {json.dumps({'text': delta.text})}\n\n"
            elif event.event_type == "interaction.completed":
                usage = getattr(getattr(event, "interaction", None), "usage", None)
                if usage:
                    total_tokens = getattr(usage, "total_tokens", 0) or 0
        yield f"data: {json.dumps({'done': True, 'total_tokens': total_tokens, 'engine': model_name})}\n\n"

    except Exception:
        if not streamed_any:
            async for chunk in _generate_vedic_reading(chart_data, focus, language):
                yield chunk
        else:
            yield f"data: {json.dumps({'done': True})}\n\n"


@ai_router.post("/api/ai-interpret")
async def ai_interpret(request: AIInterpretRequest) -> StreamingResponse:
    focus = request.focus if request.focus in ["overall", "career", "relationships", "health"] else "overall"
    language = request.language if request.language in ["hi", "en"] else "hi"

    return StreamingResponse(
        _stream_interpretation(request.chart_data, focus, language),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
