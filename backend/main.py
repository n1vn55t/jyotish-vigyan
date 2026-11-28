import os
from datetime import date, datetime, time, timezone, timedelta
from pathlib import Path
from typing import Any, Literal
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, model_validator

load_dotenv(Path(__file__).resolve().parent / ".env")
load_dotenv()

from ask_engine import REMEDY_EN, answer_question, goal_windows
from gemini_interpreter import ai_router
from city_database import search_places
from lalKitabEngine import build_lal_kitab_report
from lalKitabEngine.engine import build_planetary_period_report
from matching_engine import build_matching_report
from dasha_engine import build_cycle_lifecycle, build_vimshottari_timeline
from gochar_engine import build_gochar_analysis
from event_predictor import build_annual_forecast, build_event_analysis
from pure_ephemeris import calculate_chart
from santana_engine import build_progeny_analysis
from life_domain_predictor import build_life_domain_predictions
from lalKitabEngine.lal_kitab_farman import get_lal_kitab_farman
from kp_engine import (
    build_kp_analysis,
    predict_kp_event,
    harmonize_kp_and_event_prediction,
    KP_EVENT_RULES,
)
from balabal_yoga_engine import build_balabal_and_yoga_report
from navamsha_engine import calculate_navamsha_chart
from varga_engine import calculate_all_divisional_charts
from ashtakavarga_engine import calculate_ashtakavarga
from lal_kitab_advanced_engine import calculate_lal_kitab_advanced
from dosha_muhurta_engine import (
    evaluate_kaalsarp_dosha,
    evaluate_manglik_dosha,
    evaluate_shani_phases_and_paya,
    calculate_choghadiya_window,
)

app = FastAPI(title="Astro Pro API", version="1.0.0")

# Secure & flexible CORS configuration (supports localhost, Vercel, Render, Netlify, Cloudflare, HF Spaces)
extra_origins = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()]
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
] + extra_origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=r"https://.*\.vercel\.app|https://.*\.onrender\.com|https://.*\.netlify\.app|https://.*\.pages\.dev|https://.*\.hf\.space|http://localhost:\d+|http://127\.0\.0\.1:\d+",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)  # JSON compresses ~10x
app.include_router(ai_router)

# Check if pre-built frontend exists (for single-container production deployment)
frontend_dist = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend", "dist"))
has_frontend_build = os.path.exists(frontend_dist) and os.path.exists(os.path.join(frontend_dist, "index.html"))

if not has_frontend_build:
    @app.get("/")
    def root():
        return HTMLResponse(
            """<!DOCTYPE html>
<html>
<head>
    <meta http-equiv="refresh" content="0; url=http://localhost:5173/" />
    <title>Astro Pro App</title>
</head>
<body style="font-family: system-ui, sans-serif; text-align: center; padding: 60px; background: #0f172a; color: #f8fafc;">
    <h2>🔮 Astro Pro App Server is Running</h2>
    <p>Opening web interface at <a href="http://localhost:5173/" style="color: #38bdf8;">http://localhost:5173/</a>...</p>
</body>
</html>"""
        )

HOUSE_PREDICTIONS = {
    "Sun": {
        1: "A focus on identity, confidence, and personal initiative may be prominent.",
        10: "Career, public contribution, and long-term goals may be emphasized.",
    },
    "Moon": {
        4: "Home, family, emotional security, and private life may be emphasized.",
        7: "Emotional awareness in close partnerships may be especially important.",
    },
    "Mercury": {
        3: "Communication, learning, and everyday connections may be active themes.",
        9: "Study, travel, and exploring different perspectives may draw attention.",
    },
    "Venus": {
        5: "Creativity, enjoyment, and affectionate expression may be highlighted.",
        7: "Cooperation, connection, and shared values may be important themes.",
    },
    "Mars": {
        1: "Initiative and direct action may be prominent; pacing can help avoid friction.",
        6: "Effort may be directed toward routines, work, and practical problem-solving.",
    },
    "Jupiter": {
        9: "Learning, exploration, and broadening horizons may feel rewarding.",
        10: "Growth may come through professional goals and public responsibilities.",
    },
    "Saturn": {
        6: "Patience and steady structure may support work and daily responsibilities.",
        10: "Long-term ambition may benefit from persistence and clear boundaries.",
    },
}
_STATE_SUPPORT = {"SHUBH": 3, "DHARMI": 3, "SLEEPING": 1, "MANDA": 0}
_PLANET_HI = {
    "Sun": "सूर्य", "Moon": "चंद्र", "Mars": "मंगल", "Mercury": "बुध",
    "Jupiter": "गुरु", "Venus": "शुक्र", "Saturn": "शनि", "Rahu": "राहु", "Ketu": "केतु",
}


def _active_life_phase(report: dict[str, Any]) -> dict[str, Any]:
    dasha = report["vimshottari_dasha"]
    active = dasha["active_period"]
    maha, antar = active["mahadasha"], active["antardasha"]
    natal_analysis = report["janam_kundali"]["planet_analysis"]
    annual_analysis = report["varshphal_kundali"]["planet_analysis"]
    states = [natal_analysis[planet]["status"] for planet in (maha["lord"], antar["lord"])]
    annual_states = [annual_analysis[planet]["status"] for planet in (maha["lord"], antar["lord"])]
    gochar = report["gochar_analysis"]["sade_sati_dhaiya"]
    active_rins = report.get("karmic_rins", [])
    chakkar = report["chakkar_info"]
    chakkar_status = chakkar["chart_status"]["janam"]["status"]
    difficult = (
        "MANDA" in states + annual_states
        or chakkar_status == "MANDA"
        or (gochar["active"] and gochar["severity"] == "HIGH")
        or bool(active_rins)
    )
    sleeping = "SLEEPING" in states + annual_states
    career_support = any(
        chart[planet]["status"] in {"SHUBH", "DHARMI"}
        and chart[planet]["house"] in {6, 10, 11}
        for planet in ("Sun", "Mercury", "Jupiter", "Saturn")
        for chart in (natal_analysis, annual_analysis)
    )
    if difficult:
        title = ("Financial reset and patience phase", "वित्तीय पुनर्गठन और धैर्य चरण")
        opportunity = ("Use this period to review obligations, build skills, and make measured plans.",
                       "इस अवधि में दायित्वों की समीक्षा करें, कौशल बढ़ाएँ और सोच-समझकर योजना बनाएं।")
        caution = ("Avoid rushed commitments; seek independent advice for health, legal, or financial decisions.",
                   "जल्दबाज़ी में प्रतिबद्धता से बचें; स्वास्थ्य, कानूनी या वित्तीय निर्णय में स्वतंत्र सलाह लें।")
    elif career_support and not sleeping:
        title = ("Career growth and opportunity phase", "करियर विस्तार व अवसर चरण")
        opportunity = ("Follow up on suitable work opportunities and document your progress.",
                       "उपयुक्त कार्य-अवसरों पर आगे बढ़ें और अपनी प्रगति का लेखा रखें।")
        caution = ("Check terms, workload, and cash flow before accepting a major change.",
                   "बड़ा बदलाव स्वीकार करने से पहले शर्तें, कार्यभार और नकदी-प्रवाह जांचें।")
    else:
        title = ("Family and wellbeing balance phase", "पारिवारिक व स्वास्थ्य संतुलन चरण")
        opportunity = ("Give steady attention to home, routines, and supportive relationships.",
                       "घर, दिनचर्या और सहायक संबंधों को नियमित समय दें।")
        caution = ("Do not treat symbolic chart indicators as a substitute for professional care.",
                   "प्रतीकात्मक कुंडली-संकेतों को पेशेवर देखभाल का विकल्प न मानें।")
    return {
        "title": {"en": title[0], "hi": title[1]},
        "primary_opportunity": {"en": opportunity[0], "hi": opportunity[1]},
        "primary_caution": {"en": caution[0], "hi": caution[1]},
        "chakkar_ruler": chakkar["ruling_planet"],
        "mahadasha_lord": maha["lord"],
        "antardasha_lord": antar["lord"],
        "active_sade_sati_or_dhaiya": gochar["active"],
        "active_rin_count": len(active_rins),
        "varshphal_house_shift": report["varshphal_kundali"]["house_shift"],
        "chakkar_ruler_status": chakkar_status,
    }


_DECISION_RULES = [
    ("loan_safety", (6, 8, 12), ("Saturn", "Rahu", "Mars", "Jupiter")),
    ("job_switch", (6, 10), ("Sun", "Saturn", "Mercury")),
    ("business_partnership", (7, 10, 11), ("Mercury", "Jupiter", "Rahu")),
    ("property_construction", (4, 8), ("Mars", "Saturn", "Ketu", "Jupiter")),
    ("vehicle_purchase", (4,), ("Venus", "Mars", "Saturn", "Rahu")),
    ("major_investment", (2, 8, 11), ("Jupiter", "Mercury", "Moon")),
]
# decision -> life goal whose Nadi remedy and timing apply
_DECISION_GOAL = {
    "loan_safety": "wealth_debt", "job_switch": "job_career", "business_partnership": "business_startup",
    "property_construction": "house_property", "vehicle_purchase": "vehicle", "major_investment": "wealth_debt",
}


def _enrich_decisions(result: dict[str, Any]) -> None:
    """Attach a Lal Kitab remedy (weak planets of that decision) and a Nadi remedy + best period (matching goal)."""
    remedies = result.get("prioritized_remedies", [])
    harmonized = result.get("harmonized_event_predictions", {})
    planets_by_decision = {key: planets for key, _, planets in _DECISION_RULES}
    for row in result["decision_matrix"]:
        planets = planets_by_decision[row["id"]]
        weak = [r for r in remedies if r["planet"] in planets and r["status"] in ("MANDA", "SLEEPING")]
        weak.sort(key=lambda r: (r["chart"] != "varshphal", r["priority"]))
        if weak:
            r = weak[0]
            row["lal_kitab"] = {
                "planet": r["planet"], "house": r["house"], "status": r["status"],
                **{lang: {"upay": r["localized"][lang]["upay"]["action"], "parhez": r["localized"][lang].get("parhez", "")}
                   for lang in ("en", "hi")},
            }
        goal = _DECISION_GOAL[row["id"]]
        pred = harmonized.get(goal) or {}
        remedy = pred.get("targeted_remedy") or {}
        windows = {lang: goal_windows(pred, lang, limit=1) for lang in ("en", "hi")}
        row["nadi"] = {
            "en": {"upay": REMEDY_EN[goal][0], "parhez": REMEDY_EN[goal][1]},
            "hi": {"upay": remedy.get("upay_hi", ""), "parhez": remedy.get("parhez_hi", "")},
            "best_period": ({lang: windows[lang][0]["label"] for lang in ("en", "hi")} if windows["en"] else None),
        }


def _decision_matrix(report: dict[str, Any]) -> list[dict[str, Any]]:
    positions = report["varshphal_kundali"]["planetary_positions"]
    analysis = report["varshphal_kundali"]["planet_analysis"]
    rules = _DECISION_RULES
    questions = {
        "loan_safety": ("Is a new loan safe this year?", "क्या इस साल नया कर्ज / लोन लेना सुरक्षित है?"),
        "job_switch": ("Is a job change or new role advisable this year?", "क्या इस साल जॉब बदलना या नई नौकरी जॉइन करना सही रहेगा?"),
        "business_partnership": ("Is a new business or partnership favorable?", "क्या नया व्यापार या साझेदारी शुरू करना शुभ है?"),
        "property_construction": ("Is it suitable to start construction or buy property?", "क्या इस साल प्रॉपर्टी / मकान निर्माण शुरू करना ठीक है?"),
        "vehicle_purchase": ("Should you buy a vehicle or rent?", "क्या नया वाहन खरीदना सही है या रेंट बेहतर रहेगा?"),
        "major_investment": ("Is a major investment safe this year?", "क्या बड़ा निवेश (शेयर/सोना/बचत) सुरक्षित है?"),
    }
    rows = []
    for key, target_houses, planets in rules:
        relevant = [analysis[planet] for planet in planets]
        relevant.extend(
            item for item in analysis.values()
            if item["house"] in target_houses and item not in relevant
        )
        good = sum(_STATE_SUPPORT[item["status"]] for item in relevant)
        ratio = good / max(1, len(relevant))
        bad = any(item["status"] == "MANDA" and item["house"] in target_houses for item in relevant)
        if ratio >= 2.4 and not bad:
            verdict = ("YES", "Yes — favorable", "हाँ — अनुकूल")
            en_reason = "Supportive Varshphal placements favor proceeding after normal practical checks."
            hi_reason = "सहायक वर्षफल स्थितियां सामान्य व्यावहारिक जांच के बाद आगे बढ़ने का संकेत देती हैं।"
        elif ratio >= 1.1:
            verdict = ("CONDITIONAL", "Proceed cautiously — review first", "सावधानी के साथ — पहले समीक्षा करें")
            en_reason = "Mixed or sleeping indicators call for careful budgeting, verified terms, and a 43-day optional remedy if desired."
            hi_reason = "मिश्रित या सुप्त संकेत सावधानी, बजट और शर्तों की जांच का सुझाव देते हैं; चाहें तो वैकल्पिक ४३-दिन का उपाय करें।"
        else:
            verdict = ("AVOID", "Avoid or defer this year", "इस वर्ष टालें")
            en_reason = "Afflicted target-house indicators suggest deferring high-risk commitments and obtaining independent advice."
            hi_reason = "लक्षित भाव के बाधित संकेत बड़े जोखिम वाले निर्णय टालने और स्वतंत्र सलाह लेने का सुझाव देते हैं।"
        rows.append({
            "id": key,
            "question": {"en": questions[key][0], "hi": questions[key][1]},
            "verdict_code": verdict[0],
            "verdict": {"en": verdict[1], "hi": verdict[2]},
            "reason": {"en": en_reason, "hi": hi_reason},
            "score": round(ratio * 100),
        })
    return rows

class BirthDetails(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    birth_date: date
    birth_time: time
    location: str = Field(min_length=1, max_length=200)
    latitude: float = Field(gt=-90, lt=90)
    longitude: float = Field(ge=-180, le=180)
    utc_offset: float | None = Field(default=None, ge=-14, le=14)
    timezone_name: str | None = Field(default=None, min_length=1, max_length=100)
    varshphal_age: int | None = Field(default=None, ge=1, le=120)
    target_date: date | None = None
    transit_datetime: datetime | None = None
    cuspal_shift: bool = True
    horizon_years: int = Field(default=7, ge=5, le=10)
    orb_deg: float = Field(default=4.0, ge=2.0, le=5.0)

    @model_validator(mode="after")
    def validate_birth_timezone(self) -> "BirthDetails":
        if (self.utc_offset is None) == (self.timezone_name is None):
            raise ValueError("Provide exactly one of utc_offset or timezone_name.")
        return self


class AskRequest(BirthDetails):
    question: str = Field(min_length=2, max_length=500)
    language: Literal["hi", "en"] = "hi"


class MatchingBirthProfile(BirthDetails):
    gender_or_role: str | None = Field(default=None, max_length=40)


class KundaliMatchRequest(BaseModel):
    partner_a: MatchingBirthProfile
    partner_b: MatchingBirthProfile


class GocharRequest(BaseModel):
    transit_datetime: datetime | None = None
    natal_moon_longitude: float = Field(ge=0, lt=360)
    natal_ascendant_sign: int = Field(ge=1, le=12)
    varshphal_ascendant_sign: int = Field(ge=1, le=12)
    natal_positions: dict[str, dict[str, Any]]
    natal_analysis: dict[str, dict[str, Any]]
    varshphal_positions: dict[str, dict[str, Any]]
    varshphal_analysis: dict[str, dict[str, Any]]

    @model_validator(mode="after")
    def validate_gochar_chart_data(self) -> "GocharRequest":
        required = {
            "Sun", "Moon", "Mars", "Mercury", "Jupiter",
            "Venus", "Saturn", "Rahu", "Ketu",
        }
        for field_name in (
            "natal_positions",
            "natal_analysis",
            "varshphal_positions",
            "varshphal_analysis",
        ):
            if set(getattr(self, field_name)) != required:
                raise ValueError(f"{field_name} must contain all nine classical planets.")
        for field_name in ("natal_positions", "varshphal_positions"):
            for planet, position in getattr(self, field_name).items():
                house = position.get("house")
                if not isinstance(house, int) or not 1 <= house <= 12:
                    raise ValueError(f"{field_name}.{planet}.house must be from 1 to 12.")
        for field_name in ("natal_analysis", "varshphal_analysis"):
            for planet, analysis in getattr(self, field_name).items():
                if analysis.get("status") not in {"SHUBH", "MANDA", "DHARMI", "SLEEPING"}:
                    raise ValueError(f"{field_name}.{planet}.status is invalid.")
                if not isinstance(analysis.get("house"), int) or not 1 <= analysis["house"] <= 12:
                    raise ValueError(f"{field_name}.{planet}.house must be from 1 to 12.")
        if self.transit_datetime is not None and (
            self.transit_datetime.tzinfo is None
            or self.transit_datetime.utcoffset() is None
        ):
            raise ValueError("transit_datetime must include a UTC offset or timezone.")
        return self


class EventPredictionRequest(BaseModel):
    profile: BirthDetails
    goal: Literal[
        "job_career", "business_startup", "child_birth", "health_recovery", "wealth_debt",
        "vehicle", "house_property", "marriage", "education", "foreign_travel",
    ]


def get_prediction(planet: str, house: int) -> str:
    return HOUSE_PREDICTIONS.get(planet, {}).get(
        house,
        f"{planet} in house {house}: this area may be a useful theme for reflection.",
    )

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/geocode")
def geocode_location(q: str = Query(min_length=2, max_length=150)) -> dict[str, Any]:
    if len(q.strip()) < 2:
        raise HTTPException(status_code=422, detail="Enter at least two characters.")
    return {
        "places": search_places(q),
        "attribution": "GeoNames",
        "license_url": "https://creativecommons.org/licenses/by/4.0/",
    }


# Sections the web UI and /api/ai-interpret never read (~1.9 MB with the two below); full report: slim=false.
_SLIM_DROP = ("life_predictions", "varshphal_kundali", "janam_kundali")


@app.post("/api/chart")
def create_chart(details: BirthDetails, slim: bool = False) -> dict[str, Any]:
    report = _calculate_birth_report(details)
    if slim:
        for key in _SLIM_DROP:
            report.pop(key, None)
        report.get("vimshottari_dasha", {}).pop("planet_profiles", None)
        # identical to report["harmonized_event_predictions"]
        report.get("kp_analysis", {}).pop("harmonized_predictions", None)
    return report


def _gochar_for_report(
    *,
    transit_datetime: datetime | None,
    natal_moon_longitude: float,
    natal_ascendant_sign: int,
    natal_positions: dict[str, dict[str, Any]],
    natal_analysis: dict[str, dict[str, Any]],
    varshphal: dict[str, Any],
) -> dict[str, Any]:
    instant = transit_datetime or datetime.now(timezone.utc)
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise HTTPException(
            status_code=422,
            detail="Transit datetime must include a UTC offset or timezone.",
        )
    varshphal_ascendant_sign = (
        (natal_ascendant_sign - 1 + varshphal["house_shift"]) % 12
    ) + 1
    try:
        return build_gochar_analysis(
            transit_datetime=instant,
            natal_moon_longitude=natal_moon_longitude,
            natal_ascendant_sign=natal_ascendant_sign,
            varshphal_ascendant_sign=varshphal_ascendant_sign,
            natal_positions=natal_positions,
            natal_analysis=natal_analysis,
            varshphal_positions=varshphal["planetary_positions"],
            varshphal_analysis=varshphal["planet_analysis"],
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Could not calculate Gochar: {exc}",
        ) from exc


@app.post("/api/gochar")
def create_gochar(request: GocharRequest) -> dict[str, Any]:
    try:
        return build_gochar_analysis(
            transit_datetime=request.transit_datetime or datetime.now(timezone.utc),
            natal_moon_longitude=request.natal_moon_longitude,
            natal_ascendant_sign=request.natal_ascendant_sign,
            varshphal_ascendant_sign=request.varshphal_ascendant_sign,
            natal_positions=request.natal_positions,
            natal_analysis=request.natal_analysis,
            varshphal_positions=request.varshphal_positions,
            varshphal_analysis=request.varshphal_analysis,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Could not calculate Gochar: {exc}",
        ) from exc


@app.post("/api/predict-event")
def predict_event(request: EventPredictionRequest) -> dict[str, Any]:
    report = _calculate_birth_report(request.profile)
    b_dt = datetime.combine(request.profile.birth_date, request.profile.birth_time)
    if request.profile.utc_offset is not None:
        b_dt = b_dt.replace(tzinfo=timezone(timedelta(hours=request.profile.utc_offset)))
    elif request.profile.timezone_name is not None:
        b_dt = b_dt.replace(tzinfo=ZoneInfo(request.profile.timezone_name))
    else:
        b_dt = b_dt.replace(tzinfo=timezone.utc)

    q_dt = datetime.now(timezone.utc)
    if request.profile.target_date:
        q_dt = datetime.combine(request.profile.target_date, time(12, 0), tzinfo=timezone.utc)

    kp_prediction = predict_kp_event(
        kp_analysis=report["kp_analysis"],
        event_goal=request.goal,
        birth_datetime=b_dt,
        query_datetime=q_dt,
        latitude=request.profile.latitude,
        longitude=request.profile.longitude,
    )

    return {
        "event_analysis": build_event_analysis(report, request.goal),
        "kp_event_prediction": kp_prediction,
        "kp_analysis": report["kp_analysis"],
        "harmonized_prediction": report.get("harmonized_event_predictions", {}).get(request.goal),
        "notice": {
            "en": "Astrological timing is symbolic and not a guarantee or substitute for professional advice.",
            "hi": "ज्योतिषीय समय-संकेत प्रतीकात्मक हैं; ये गारंटी या पेशेवर सलाह का विकल्प नहीं हैं।",
        },
    }


def _calculate_birth_report(details: BirthDetails) -> dict[str, Any]:
    if details.birth_date > date.today():
        raise HTTPException(status_code=422, detail="Birth date must not be in the future.")

    try:
        chart = calculate_chart(
            details.birth_date,
            details.birth_time,
            details.latitude,
            details.longitude,
            utc_offset_hours=details.utc_offset,
            timezone_name=details.timezone_name,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Could not calculate the sidereal chart: {exc}",
        ) from exc

    house_cusps = chart["house_cusps"]
    planets: dict[str, dict[str, Any]] = {}
    predictions: list[dict[str, Any]] = []

    for planet_name, longitude in chart["sidereal_longitudes"].items():
        house = chart["houses"][planet_name]
        planets[planet_name] = {
            "longitude": round(longitude, 6),
            "house": house,
            "is_retrograde": bool(chart.get("retrograde", {}).get(planet_name, False)),
            "speed_degrees_per_day": chart.get("speeds", {}).get(planet_name, 0.0),
        }
        predictions.append({
            "planet": planet_name,
            "house": house,
            "text": get_prediction(planet_name, house),
        })

    lal_kitab_positions = {
        planet: {
            **planets[planet],
            "house_cusp_longitude": house_cusps[planets[planet]["house"] - 1],
        }
        for planet in (
            "Sun",
            "Moon",
            "Mars",
            "Mercury",
            "Jupiter",
            "Venus",
            "Saturn",
            "Rahu",
            "Ketu",
        )
    }
    lal_kitab_report = build_lal_kitab_report(
        lal_kitab_positions,
        birth_date=details.birth_date,
        varshphal_age=details.varshphal_age,
        house_cusps=house_cusps,
        ascendant=chart["ascendant"],
        midheaven=chart["midheaven"],
        birth_datetime_utc=datetime.fromisoformat(chart["birth_datetime_utc"]),
    )
    try:
        vimshottari_dasha = build_vimshottari_timeline(
            chart["sidereal_longitudes"]["Moon"],
            datetime.fromisoformat(chart["birth_datetime_utc"]),
            target_date=details.target_date,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Could not calculate Vimshottari periods: {exc}",
        ) from exc
    for rin in lal_kitab_report["karmic_rins"]:
        relevant_planets = {
            "Pitru Rin": {"Sun", "Venus", "Rahu", "Saturn", "Ketu"},
            "Matru Rin": {"Moon", "Saturn", "Rahu", "Ketu"},
            "Stri Rin": {"Venus", "Mercury", "Rahu", "Ketu", "Sun", "Moon"},
            "Bhratri Rin": {"Mars", "Mercury", "Ketu"},
            "Kanya Rin": {"Mercury", "Venus", "Saturn", "Rahu", "Ketu"},
            "Agyat Rin": {"Rahu", "Saturn", "Ketu"},
        }[rin["name"]]
        periods = []
        for maha in vimshottari_dasha["mahadashas"]:
            for antar in maha.get("antardashas", []):
                if maha["lord"] not in relevant_planets and antar["lord"] not in relevant_planets:
                    continue
                periods.append({
                    "mahadasha_lord": maha["lord"],
                    "antardasha_lord": antar["lord"],
                    "start_date": antar["start_date"],
                    "end_date": antar["end_date"],
                })
        rin["activation_window"]["dasha_periods"] = periods
        rin["activation_window"]["en"] = (
            f"Matched Varshphal ages: {', '.join(str(item['age']) for item in rin['active_varshphal_years']) or 'none listed'}. "
            f"Related Dasha periods: {len(periods)}; see the listed exact dates."
        )
        rin["activation_window"]["hi"] = (
            f"संबंधित वर्षफल आयु: {', '.join(str(item['age']) for item in rin['active_varshphal_years']) or 'कोई नहीं'}. "
            f"संबंधित दशा-अंतरदशा अवधि: {len(periods)}; सटीक तिथियाँ नीचे देखें।"
        )
    active_lords = (
        vimshottari_dasha["active_period"]["mahadasha"]["lord"],
        vimshottari_dasha["active_period"]["antardasha"]["lord"],
    )
    period_report = build_planetary_period_report(
        lal_kitab_report["janam_kundali"]["planet_analysis"],
        lal_kitab_report["varshphal_kundali"]["planet_analysis"],
        lal_kitab_report["varshphal_kundali"]["running_age"],
        active_lords,
    )
    vimshottari_dasha["planet_profiles"] = period_report["planet_profiles"]
    vimshottari_dasha["active_period"]["lal_kitab"] = {
        "ruleset_version": period_report["ruleset_version"],
        "remedy_duration_days": period_report["remedy_duration_days"],
        "mahadasha": period_report["planet_profiles"][active_lords[0]],
        "antardasha": period_report["planet_profiles"][active_lords[1]],
    }
    vimshottari_dasha["lifecycle"] = build_cycle_lifecycle(
        vimshottari_dasha,
        lal_kitab_report["janam_kundali"]["planet_analysis"],
    )
    gochar_analysis = _gochar_for_report(
        transit_datetime=details.transit_datetime,
        natal_moon_longitude=chart["sidereal_longitudes"]["Moon"],
        natal_ascendant_sign=chart["ascendant_sign"],
        natal_positions=lal_kitab_report["janam_kundali"]["planetary_positions"],
        natal_analysis=lal_kitab_report["janam_kundali"]["planet_analysis"],
        varshphal=lal_kitab_report["varshphal_kundali"],
    )

    for planet, item in lal_kitab_report["janam_kundali"]["planet_analysis"].items():
        house = item.get("house", 1)
        item["lal_kitab_farman"] = get_lal_kitab_farman(planet, house)
    for planet, item in lal_kitab_report["varshphal_kundali"]["planet_analysis"].items():
        house = item.get("house", 1)
        item["lal_kitab_farman"] = get_lal_kitab_farman(planet, house)

    result = {
        "name": details.name,
        "birth_details": {
            "date": details.birth_date.isoformat(),
            "time": details.birth_time.isoformat(),
            "location": details.location,
            "latitude": details.latitude,
            "longitude": details.longitude,
            "utc_offset": round(chart["utc_offset_hours"], 6),
            "timezone_name": chart["timezone_name"],
        },
        "zodiac": "sidereal",
        "ayanamsha": "Lahiri (Chitrapaksha)",
        "ayanamsha_degrees": round(chart["ayanamsha"], 6),
        "julian_day": round(chart["julian_day"], 8),
        "house_system": "Whole Sign",
        "planetary_positions": planets,
        "house_cusps": [
            {"house": index + 1, "longitude": round(cusp, 6)}
            for index, cusp in enumerate(house_cusps)
        ],
        "ascendant": round(chart["ascendant"], 6),
        "ascendant_sign": chart["ascendant_sign"],
        "midheaven": round(chart["midheaven"], 6),
        "panchang": chart["panchang"],
        "vimshottari_dasha": vimshottari_dasha,
        "planetary_maturity": {
            "running_age": period_report["running_age"],
            "milestones": period_report["milestones"],
            "ruleset_version": period_report["ruleset_version"],
            "interpretation_notice": period_report["interpretation_notice"],
        },
        "gochar_analysis": gochar_analysis,
        "predictions": predictions,
        **lal_kitab_report,
        "lunar_node_method": "Mean lunar node; Ketu is 180 degrees opposite Rahu.",
        "notice": "Astrology readings are for reflection and entertainment, not scientific or professional advice.",
    }
    result["annual_forecast"] = build_annual_forecast(result)
    result["active_life_phase"] = _active_life_phase(result)
    result["decision_matrix"] = _decision_matrix(result)
    result["progeny_analysis"] = build_progeny_analysis(result)
    result["life_domain_predictions"] = build_life_domain_predictions(result)
    b_dt = datetime.combine(details.birth_date, details.birth_time)
    if details.utc_offset is not None:
        b_dt = b_dt.replace(tzinfo=timezone(timedelta(hours=details.utc_offset)))
    elif details.timezone_name is not None:
        b_dt = b_dt.replace(tzinfo=ZoneInfo(details.timezone_name))
    else:
        b_dt = b_dt.replace(tzinfo=timezone.utc)
    result["kp_analysis"] = build_kp_analysis(
        b_dt,
        details.latitude,
        details.longitude,
        details.target_date,
        cuspal_shift=details.cuspal_shift,
        horizon_years=details.horizon_years,
        orb_deg=details.orb_deg,
    )
    balabal_res = build_balabal_and_yoga_report(chart, result.get("planet_analysis", {}))
    result["balabal_analysis"] = balabal_res["balabal"]
    result["karya_siddhi_yogas"] = balabal_res["karya_siddhi_yogas"]
    result["balabal_summary"] = balabal_res["summary"]

    harmonized: dict[str, Any] = {}
    nadi_events = result["kp_analysis"].get("nadi_analysis", {}).get("events", {})
    for goal_key in KP_EVENT_RULES:
        csl = result["kp_analysis"].get("csl_promises", {}).get(goal_key, {})
        ksy = result["karya_siddhi_yogas"].get(goal_key, {})
        dates = result["kp_analysis"].get("exact_dates_by_goal", {}).get(goal_key, [])
        harmonized[goal_key] = harmonize_kp_and_event_prediction(
            goal_key,
            csl,
            ksy,
            dates,
            active_dasha=result.get("vimshottari_dasha", {}).get("active_period"),
            cusps_table=result["kp_analysis"].get("cusps_table"),
            nadi_event=nadi_events.get(goal_key),
        )

    result["kp_analysis"]["harmonized_predictions"] = harmonized
    result["harmonized_event_predictions"] = harmonized
    _enrich_decisions(result)

    # Professional & Gyani Engines Integration
    natal_pos = result.get("planetary_positions", {})
    asc_degree = float(chart.get("ascendant", 0.0))
    asc_sign = int(result.get("ascendant_sign", 1))
    running_age = int(result.get("varshphal_kundali", {}).get("running_age", 1))

    # 1. Navamsha (D9) Chart, Vargottama & Pushkar Navamsha
    result["navamsha_analysis"] = calculate_navamsha_chart(natal_pos, asc_degree)
    # Complete Divisional Charts (Varga D1 to D24)
    result["divisional_charts"] = calculate_all_divisional_charts(natal_pos, asc_degree)

    # 2. Ashtakavarga System (337 Bindus, BAV & SAV House Strength)
    result["ashtakavarga_analysis"] = calculate_ashtakavarga(natal_pos, asc_sign)

    # 3. Lal Kitab Advanced (35-Year Dasha Cycle, Masnooi Planets & Special Teva)
    result["lal_kitab_advanced"] = calculate_lal_kitab_advanced(natal_pos, running_age)

    # 4. Major Doshas (Kaalsarp, Manglik with 14 cancellations) & Remedial Choghadiya Window
    transit_saturn_sign = int(result.get("gochar_analysis", {}).get("current_positions", {}).get("Saturn", {}).get("sign", 11))
    moon_sign = int(natal_pos.get("Moon", {}).get("sign", 1))
    birth_tz = b_dt.tzinfo or timezone.utc
    now_in_birthplace = datetime.now(timezone.utc).astimezone(birth_tz)
    result["dosha_and_muhurta"] = {
        "kaalsarp_dosha": evaluate_kaalsarp_dosha(natal_pos),
        "manglik_dosha": evaluate_manglik_dosha(natal_pos, running_age),
        "shani_sade_sati": evaluate_shani_phases_and_paya(moon_sign, asc_sign, transit_saturn_sign),
        "choghadiya_muhurta": calculate_choghadiya_window(
            now_in_birthplace,
            latitude=details.latitude,
            longitude=details.longitude,
            tzinfo=birth_tz,
        ),
    }

    return result


def _matching_chart(report: dict[str, Any]) -> dict[str, Any]:
    positions = {}
    for planet, position in report["janam_kundali"]["planetary_positions"].items():
        longitude = position["longitude"]
        positions[planet] = {
            **position,
            "sign": int(longitude // 30.0) + 1,
        }
    return {
        "planetary_positions": positions,
        "planet_analysis": report["janam_kundali"]["planet_analysis"],
        "ascendant_sign": report["ascendant_sign"],
    }


@app.post("/api/ask")
def ask(request: AskRequest) -> dict[str, Any]:
    details = BirthDetails(**request.model_dump(exclude={"question", "language"}))
    return answer_question(_calculate_birth_report(details), request.question, request.language)


@app.post("/api/match-kundali")
def match_kundali(request: KundaliMatchRequest) -> dict[str, Any]:
    partner_reports = []
    for label, details in (
        ("partner_a", request.partner_a),
        ("partner_b", request.partner_b),
    ):
        try:
            report = _calculate_birth_report(details)
        except HTTPException as error:
            raise HTTPException(
                status_code=error.status_code,
                detail=f"{label}: {error.detail}",
            ) from error
        report["gender_or_role"] = details.gender_or_role
        partner_reports.append(report)

    chart_a, chart_b = map(_matching_chart, partner_reports)
    matching = build_matching_report(chart_a, chart_b)
    return {
        "partner_a": partner_reports[0],
        "partner_b": partner_reports[1],
        **matching,
        "notice": (
            "Traditional astrology interpretations are for reflection, not a "
            "scientific prediction or a substitute for informed personal choice."
        ),
    }


# Mount production frontend single-page application
if has_frontend_build:
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")

