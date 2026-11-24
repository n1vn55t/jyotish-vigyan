"""Pure-Python Lahiri Gochar and Saturn phase calculations."""

from datetime import datetime, timedelta, timezone
from math import floor
from typing import Any

from lalKitabEngine.engine import (
    ENEMIES,
    HOUSE_ASPECTS,
    PLANETS,
    RIN_RULESET_VERSION,
    build_transit_lal_kitab_overlay,
)
from pure_ephemeris import julian_day, planetary_longitudes
from balabal_yoga_engine import get_graha_drishti_target_houses

_SIGN_NAMES = (
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
)
_FAVORABLE_HOUSES = {
    "Sun": {3, 6, 10, 11},
    "Moon": {1, 3, 6, 7, 10, 11},
    "Mars": {3, 6, 11},
    "Mercury": {2, 4, 6, 8, 10, 11},
    "Jupiter": {2, 5, 7, 9, 11},
    "Venus": {1, 2, 3, 4, 5, 8, 9, 11, 12},
    "Saturn": {3, 6, 11},
    "Rahu": {3, 6, 11},
    "Ketu": {3, 6, 11},
}
_VEDHA_HOUSES = {
    "Sun": {3: 9, 6: 12, 10: 4, 11: 3},
    "Moon": {1: 5, 3: 9, 6: 12, 7: 2, 10: 4, 11: 8},
    "Mars": {3: 12, 6: 9, 11: 5},
    "Mercury": {2: 5, 4: 3, 6: 9, 8: 1, 10: 8, 11: 7},
    "Jupiter": {2: 12, 5: 4, 7: 3, 9: 10, 11: 8},
    "Venus": {1: 8, 2: 12, 3: 9, 4: 10, 5: 11, 8: 5, 9: 2, 11: 6, 12: 7},
    "Saturn": {3: 12, 6: 9, 11: 5},
    "Rahu": {3: 12, 6: 9, 11: 5},
    "Ketu": {3: 12, 6: 9, 11: 5},
}
_VEDHA_EXEMPTIONS = {
    frozenset(("Sun", "Saturn")),
    frozenset(("Moon", "Mercury")),
}
_SATURN_PHASES = {
    12: ("SADE_SATI", "RISING", "Udaya Charan"),
    1: ("SADE_SATI", "PEAK", "Shikhar Charan"),
    2: ("SADE_SATI", "SETTING", "Ast Charan"),
    4: ("DHAIYA", "KANTAKA", "Kantaka Shani / Ardhashtama"),
    8: ("DHAIYA", "ASHTAMA", "Ashtama Shani"),
}
_SATURN_RELATIVE_HOUSES = {12, 1, 2, 4, 8}
_RETROGRADE_PLANETS = {"Mars", "Mercury", "Jupiter", "Venus", "Saturn"}
_TRANSIT_WINDOW = timedelta(days=4 * 365.25)
_BOUNDARY_STEP = timedelta(days=1)


def _sign(longitude: float) -> int:
    return int(floor((longitude % 360.0) / 30.0)) + 1


def _house(transit_sign: int, reference_sign: int) -> int:
    return (transit_sign - reference_sign) % 12 + 1


def _longitudes(instant: datetime) -> dict[str, float]:
    jd = julian_day(instant)
    _, sidereal = planetary_longitudes(jd)
    return sidereal


def _wrapped_delta(after: float, before: float) -> float:
    return (after - before + 180.0) % 360.0 - 180.0


def _boundary_between(
    left: datetime,
    right: datetime,
    left_sign: int,
) -> datetime:
    while (right - left).total_seconds() > 1:
        middle = left + (right - left) / 2
        if _sign(_longitudes(middle)["Saturn"]) == left_sign:
            left = middle
        else:
            right = middle
    return right


def _saturn_sign_interval(instant: datetime, current_sign: int) -> dict[str, str | None]:
    entry = None
    exit_time = None
    sample = instant
    limit = instant - _TRANSIT_WINDOW
    while sample > limit:
        previous = sample - _BOUNDARY_STEP
        previous_sign = _sign(_longitudes(previous)["Saturn"])
        if previous_sign != current_sign:
            entry = _boundary_between(previous, sample, previous_sign)
            break
        sample = previous

    sample = instant
    limit = instant + _TRANSIT_WINDOW
    while sample < limit:
        following = sample + _BOUNDARY_STEP
        following_sign = _sign(_longitudes(following)["Saturn"])
        if following_sign != current_sign:
            exit_time = _boundary_between(sample, following, current_sign)
            break
        sample = following

    return {
        "entry_datetime_utc": entry.isoformat().replace("+00:00", "Z") if entry else None,
        "exit_datetime_utc": exit_time.isoformat().replace("+00:00", "Z") if exit_time else None,
        "entry_date_utc": entry.date().isoformat() if entry else None,
        "exit_date_utc": exit_time.date().isoformat() if exit_time else None,
        "precision": "Boundary bisected to within one second using the same pure-Python ephemeris.",
    }


def _sade_sati_dhaiya(
    moon_sign: int,
    saturn_sign: int,
    natal_analysis: dict[str, dict[str, Any]],
    transit_jupiter_house_from_moon: int,
) -> dict[str, Any]:
    relative_house = _house(saturn_sign, moon_sign)
    classification = _SATURN_PHASES.get(relative_house)
    if classification:
        kind, phase, traditional_name = classification
        active = True
    else:
        kind, phase, traditional_name = "INACTIVE", None, "Inactive"
        active = False

    saturn_state = natal_analysis["Saturn"]["status"]
    moon_state = natal_analysis["Moon"]["status"]
    jupiter_natal_house = natal_analysis["Jupiter"]["house"]
    jupiter_aspect_houses = set(get_graha_drishti_target_houses("Jupiter", jupiter_natal_house))
    supports_moon_or_saturn = (
        natal_analysis["Moon"]["house"] in jupiter_aspect_houses
        or natal_analysis["Saturn"]["house"] in jupiter_aspect_houses
        or transit_jupiter_house_from_moon in {2, 5, 7, 9, 11}
    )
    if not active or (
        saturn_state in {"SHUBH", "DHARMI"}
        and moon_state in {"SHUBH", "DHARMI"}
    ) or supports_moon_or_saturn:
        severity = "MILD"
    elif saturn_state == "MANDA" and moon_state == "MANDA":
        severity = "HIGH"
    else:
        severity = "MODERATE"

    next_houses = sorted(
        (
            (_house(house, relative_house) - 1) % 12,
            house,
        )
        for house in _SATURN_RELATIVE_HOUSES
        if house != relative_house
    )
    signs_until_next, next_phase_house = next_houses[0]
    return {
        "active": active,
        "classification": kind,
        "phase": phase,
        "name": traditional_name,
        "saturn_house_from_natal_moon": relative_house,
        "moon_rashi_number": moon_sign,
        "saturn_rashi_number": saturn_sign,
        "moon_rashi": _SIGN_NAMES[moon_sign - 1],
        "saturn_rashi": _SIGN_NAMES[saturn_sign - 1],
        "next_dhaiya_or_sade_sati": {
            "signs_until": signs_until_next,
            "moon_house": next_phase_house,
        } if not active else None,
        "severity": severity,
        "modifiers": {
            "natal_saturn_status": saturn_state,
            "natal_moon_status": moon_state,
            "jupiter_support": supports_moon_or_saturn,
            "jupiter_house_from_moon": transit_jupiter_house_from_moon,
            "lal_kitab_ruleset_version": RIN_RULESET_VERSION,
        },
    }


def _next_saturn_phase_recurrence(
    instant: datetime,
    moon_sign: int,
    phase_kind: str,
    current_exit: str | None,
) -> dict[str, str] | None:
    if phase_kind == "INACTIVE":
        return None
    horizon = instant + timedelta(days=365.25 * 5)
    scan_start = instant
    if current_exit:
        scan_start = max(
            instant,
            datetime.fromisoformat(current_exit.replace("Z", "+00:00")) + timedelta(seconds=1),
        )
    previous = scan_start
    previous_sign = _sign(_longitudes(previous)["Saturn"])
    left_current_phase = False
    sample = previous
    while sample < horizon:
        following = min(sample + timedelta(days=14), horizon)
        following_sign = _sign(_longitudes(following)["Saturn"])
        relative_house = _house(following_sign, moon_sign)
        classification = _SATURN_PHASES.get(relative_house, ("INACTIVE", None, ""))[0]
        if classification != phase_kind:
            left_current_phase = True
        elif left_current_phase:
            ingress = (
                _boundary_between(sample, following, previous_sign)
                if following_sign != previous_sign
                else following
            )
            sign_at_entry = _sign(_longitudes(ingress + timedelta(seconds=1))["Saturn"])
            interval = _saturn_sign_interval(ingress + timedelta(seconds=1), sign_at_entry)
            return {
                "start_date": interval["entry_date_utc"] or ingress.date().isoformat(),
                "end_date": interval["exit_date_utc"] or following.date().isoformat(),
            }
        previous = sample
        previous_sign = following_sign
        sample = following
    return None


def _moon_gochar_status(
    planet: str,
    moon_house: int,
    transits: dict[str, dict[str, Any]],
) -> tuple[str, list[dict[str, Any]], int | None]:
    is_favorable = moon_house in _FAVORABLE_HOUSES[planet]
    obstructing_house = _VEDHA_HOUSES[planet].get(moon_house)
    obstructions = []
    if is_favorable and obstructing_house is not None:
        for other, transit in transits.items():
            if other == planet or transit["moon_house"] != obstructing_house:
                continue
            if frozenset((planet, other)) in _VEDHA_EXEMPTIONS:
                continue
            obstructions.append({"planet": other, "moon_house": obstructing_house})
    status = (
        "VEDHA_OBSTRUCTED" if obstructions
        else "FAVORABLE" if is_favorable
        else "UNFAVORABLE"
    )
    return status, obstructions, obstructing_house


def build_gochar_analysis(
    *,
    transit_datetime: datetime,
    natal_moon_longitude: float,
    natal_ascendant_sign: int,
    varshphal_ascendant_sign: int,
    natal_positions: dict[str, dict[str, Any]],
    natal_analysis: dict[str, dict[str, Any]],
    varshphal_positions: dict[str, dict[str, Any]],
    varshphal_analysis: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Calculate transit positions, Moon Gochar, Saturn phases, and LK overlays."""
    if transit_datetime.tzinfo is None or transit_datetime.utcoffset() is None:
        raise ValueError("Transit datetime must include a timezone.")
    if not 0.0 <= natal_moon_longitude < 360.0:
        raise ValueError("Natal Moon longitude must be in [0, 360).")
    if not 1 <= natal_ascendant_sign <= 12 or not 1 <= varshphal_ascendant_sign <= 12:
        raise ValueError("Ascendant signs must be integers from 1 to 12.")
    instant = transit_datetime.astimezone(timezone.utc)
    transit_longitudes = _longitudes(instant)
    before = _longitudes(instant - timedelta(hours=12))
    after = _longitudes(instant + timedelta(hours=12))
    moon_sign = _sign(natal_moon_longitude)

    raw_transits = {}
    for planet in PLANETS:
        longitude = transit_longitudes[planet]
        sign = _sign(longitude)
        speed = _wrapped_delta(after[planet], before[planet])
        retrograde = planet in {"Rahu", "Ketu"} or (
            planet in _RETROGRADE_PLANETS and speed < 0
        )
        raw_transits[planet] = {
            "planet": planet,
            "longitude": longitude,
            "degree_in_rashi": longitude % 30.0,
            "rashi_number": sign,
            "rashi": _SIGN_NAMES[sign - 1],
            "retrograde": retrograde,
            "speed_degrees_per_day": speed,
            "moon_house": _house(sign, moon_sign),
            "janam_house": _house(sign, natal_ascendant_sign),
            "varshphal_house": _house(sign, varshphal_ascendant_sign),
            "favorable_moon_houses": sorted(_FAVORABLE_HOUSES[planet]),
        }

    overlay = build_transit_lal_kitab_overlay(
        raw_transits,
        natal_positions,
        natal_analysis,
        varshphal_positions,
        varshphal_analysis,
    )
    planet_transits = overlay["planet_transits"]
    for item in planet_transits:
        planet = item["planet"]
        status, obstructions, obstructing_house = _moon_gochar_status(
            planet,
            item["moon_house"],
            raw_transits,
        )
        item["moon_gochar"] = status
        item["vedha"] = {
            "obstructing_house": obstructing_house,
            "obstructions": obstructions,
            "obstructed": bool(obstructions),
        }
        item["retrograde"] = raw_transits[planet]["retrograde"]
        item["degree_in_rashi"] = round(raw_transits[planet]["degree_in_rashi"], 6)
        item["longitude"] = round(raw_transits[planet]["longitude"], 6)
        item["speed_degrees_per_day"] = round(raw_transits[planet]["speed_degrees_per_day"], 6)

    saturn_sign = raw_transits["Saturn"]["rashi_number"]
    saturn_status = _sade_sati_dhaiya(
        moon_sign,
        saturn_sign,
        natal_analysis,
        raw_transits["Jupiter"]["moon_house"],
    )
    saturn_status["current_rashi_transit"] = _saturn_sign_interval(instant, saturn_sign)
    saturn_interval = saturn_status["current_rashi_transit"]
    phase_name = saturn_status["classification"]
    phase_name_hi = {"SADE_SATI": "साढ़ेसाती", "DHAIYA": "ढैय्या", "INACTIVE": "निष्क्रिय"}[phase_name]
    recurrence = _next_saturn_phase_recurrence(
        instant,
        moon_sign,
        phase_name,
        saturn_interval["exit_datetime_utc"],
    )
    saturn_status["lifecycle"] = {
        "past_trigger_date": {
            "date": saturn_interval["entry_date_utc"],
            "label": {
                "en": f"Saturn entered this sign on {saturn_interval['entry_date_utc']}" if saturn_interval["entry_date_utc"] else "No active Saturn challenge phase",
                "hi": f"शनि ने इस राशि में {saturn_interval['entry_date_utc']} को प्रवेश किया" if saturn_interval["entry_date_utc"] else "शनि की कोई सक्रिय चुनौती-अवधि नहीं",
            },
            "duration": "LONG_TERM" if saturn_status["active"] else "TEMPORARY",
            "duration_label": {
                "en": "Long-term" if saturn_status["active"] else "Temporary",
                "hi": "दीर्घकालिक" if saturn_status["active"] else "अस्थायी",
            },
        },
        "current_intensity": {
            "code": saturn_status["severity"],
            "label": {
                "en": {"HIGH": "High struggle", "MODERATE": "Moderate pressure", "MILD": "Favorable flow"}[saturn_status["severity"]],
                "hi": {"HIGH": "उच्च संघर्ष", "MODERATE": "मध्यम दबाव", "MILD": "अनुकूल प्रवाह"}[saturn_status["severity"]],
            },
            "governing_planets": {"en": "Saturn", "hi": "शनि"},
        },
        "resolution_date": {
            "date": saturn_interval["exit_date_utc"],
            "label": {
                "en": f"Current Saturn sign transit ends {saturn_interval['exit_date_utc']}" if saturn_interval["exit_date_utc"] else "No transition date available",
                "hi": f"शनि का वर्तमान राशि-गोचर {saturn_interval['exit_date_utc']} को समाप्त" if saturn_interval["exit_date_utc"] else "गोचर समाप्ति की तारीख उपलब्ध नहीं",
            },
        },
        "future_recurrence_5yr": {
            "found": bool(recurrence),
            "start_date": recurrence["start_date"] if recurrence else None,
            "end_date": recurrence["end_date"] if recurrence else None,
            "label": {
                "en": (
                    f"Yes — the Saturn {phase_name.lower()} cycle repeats {recurrence['start_date']} to {recurrence['end_date']}."
                    if recurrence else f"No repeat of the same Saturn {phase_name.lower()} phase is calculated within the next five years."
                ),
                "hi": (
                    f"हाँ — शनि की यही अवधि ({phase_name_hi}) {recurrence['start_date']} से {recurrence['end_date']} तक फिर सक्रिय होगी।"
                    if recurrence else f"अगले पाँच वर्षों में शनि की यही अवधि ({phase_name_hi}) दोबारा सक्रिय होने का संकेत नहीं है।"
                ),
            },
        },
    }
    saturn_status["remedies"] = [
        item for item in overlay["transit_remedies"]
        if item["transiting_planet"] in {"Saturn", "Moon"}
    ]

    j_house = raw_transits["Jupiter"]["janam_house"]
    s_house = raw_transits["Saturn"]["janam_house"]
    jup_influenced = sorted({
        j_house,
        ((j_house - 1 + 4) % 12) + 1,
        ((j_house - 1 + 6) % 12) + 1,
        ((j_house - 1 + 8) % 12) + 1,
    })
    sat_influenced = sorted({
        s_house,
        ((s_house - 1 + 2) % 12) + 1,
        ((s_house - 1 + 6) % 12) + 1,
        ((s_house - 1 + 9) % 12) + 1,
    })
    active_double_transit_houses = sorted(set(jup_influenced) & set(sat_influenced))
    double_transit_info = {
        "jupiter_transit_house": j_house,
        "saturn_transit_house": s_house,
        "jupiter_influenced_houses": jup_influenced,
        "saturn_influenced_houses": sat_influenced,
        "active_houses": active_double_transit_houses,
        "summary_hi": (
            f"गुरु (भाव {j_house}) व शनि (भाव {s_house}) का दोहरा गोचर भाव {', '.join(map(str, active_double_transit_houses))} को संयुक्त दृष्टि/स्थिति से सक्रिय कर रहा है।"
            if active_double_transit_houses
            else "वर्तमान गोचर में कोई भाव गुरु व शनि के संयुक्त दोहरे प्रभाव में नहीं है।"
        ),
        "summary_en": (
            f"Double transit of Jupiter (H{j_house}) and Saturn (H{s_house}) actively influences house(s) {', '.join(map(str, active_double_transit_houses))}."
            if active_double_transit_houses
            else "No house is currently under joint Jupiter-Saturn double transit."
        ),
    }

    return {
        "transit_timestamp": instant.isoformat().replace("+00:00", "Z"),
        "ayanamsha": "Lahiri (Chitrapaksha)",
        "planet_transits": planet_transits,
        "sade_sati_dhaiya": saturn_status,
        "double_transit": double_transit_info,
        "lifecycle": saturn_status["lifecycle"],
        "transit_remedies": overlay["transit_remedies"],
        "lal_kitab_ruleset_version": overlay["ruleset_version"],
        "calculation_method": {
            "ephemeris": "Pure-Python Meeus-style Lahiri sidereal ephemeris.",
            "retrograde": "Wrapped longitude difference at transit time ±12 hours.",
        },
    }
