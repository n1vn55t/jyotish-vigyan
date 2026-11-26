"""
KP-Nadi, Degree Hit Theory, Weighted Planet Scoring & 5-10 Year DBA + Transit Engine.

Implements the full 5-layer KP-Nadi predictive pipeline:
1. Ephemeris Layer: Swiss Ephemeris (pyswisseph, KP New VP291 + Placidus + speed/retrograde)
   with automatic pure-Python Meeus fallback.
2. 3-Step Planetary Script Generator: Planet (Source) + NL (Star Lord) + SL (Sub-Lord)
   with Rahu/Ketu inheritance (Sign Lord + conjunction + aspect), Untenanted planet
   Self-Significator handling, and configurable 3°20' Cuspal Boundary Sandhi shift.
3. Event Knowledge Base: Core, Good (Core + Supporting), Bad/Negation, Delay houses & Primary Cusps per life goal.
4. Promise Evaluation & Hit Theory Scoring:
   - CSL NL+SL Promise check (Strong / Delayed / Denied)
   - Exact angular Hit Theory (60°, 120°, 90°, 180°, 45°, 135°, 0° within ±3°-5° orb)
   - Weighted Planet Score = 0.15*S_Planet + 0.50*S_NL + 0.35*S_SL (normal) or
     0.40*S_Planet + 0.25*S_NL + 0.35*S_SL (+5.0 self-significator bonus when untenanted) + Hit Modifier (clamped [-12, +12])
   - Smart SL Gatekeeper Rule for net-negative negation Sub-Lords
5. Timing Engine:
   - 5 to 10 year (MD, AD, PD) DBA scan with 0.30*MD + 0.45*AD + 0.25*PD + Collective Coverage (+5.0) >= 65%
   - Strict double slow-planet Gochar (Jupiter, Saturn, Nodal Axis Rahu/Ketu) NL/SL & positive cusp confirmation
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from typing import Any

from pure_ephemeris import (
    _mean_obliquity,
    _normalize,
    _sidereal_time,
    julian_centuries,
    julian_day,
    lahiri_ayanamsha,
    nutation,
    planetary_longitudes,
    planetary_speeds_and_retrograde,
)

try:
    import swisseph as _swe  # type: ignore[import-not-found]
    _HAS_SWISSEPH = True
except ImportError:  # pragma: no cover - pure-Python fallback exercised when absent
    _swe = None
    _HAS_SWISSEPH = False

PLANETS = (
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

PLANET_NAMES_HI = {
    "Sun": "सूर्य (Sun)",
    "Moon": "चंद्र (Moon)",
    "Mars": "मंगल (Mars)",
    "Mercury": "बुध (Mercury)",
    "Jupiter": "गुरु (Jupiter)",
    "Venus": "शुक्र (Venus)",
    "Saturn": "शनि (Saturn)",
    "Rahu": "राहु (Rahu)",
    "Ketu": "केतु (Ketu)",
}

VIMSHOTTARI_ORDER = (
    "Ketu",
    "Venus",
    "Sun",
    "Moon",
    "Mars",
    "Rahu",
    "Jupiter",
    "Saturn",
    "Mercury",
)

VIMSHOTTARI_YEARS = {
    "Ketu": 7,
    "Venus": 20,
    "Sun": 6,
    "Moon": 10,
    "Mars": 7,
    "Rahu": 18,
    "Jupiter": 16,
    "Saturn": 19,
    "Mercury": 17,
}

NAKSHATRAS_EN = (
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
    "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni",
    "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha",
    "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha",
    "Purva Bhadrapada", "Uttara Bhadrapada", "Revati",
)

SIGN_NAMES_EN = (
    "Aries", "Taurus", "Gemini", "Cancer",
    "Leo", "Virgo", "Libra", "Scorpio",
    "Sagittarius", "Capricorn", "Aquarius", "Pisces",
)

SIGN_LORDS = (
    "Mars", "Venus", "Mercury", "Moon",
    "Sun", "Mercury", "Venus", "Mars",
    "Jupiter", "Saturn", "Saturn", "Jupiter",
)

_GRAHA_DRISHTI_OFFSETS = {
    "Sun": (7,),
    "Moon": (7,),
    "Mercury": (7,),
    "Venus": (7,),
    "Mars": (4, 7, 8),
    "Jupiter": (5, 7, 9),
    "Saturn": (3, 7, 10),
    "Rahu": (5, 7, 9),
    "Ketu": (5, 7, 9),
}

_HIT_ASPECT_DEFINITIONS = (
    (0.0, "CONJUNCTION", "युति (0° Conjunction)", 0.0, "NEUTRAL"),
    (60.0, "SEXTILE", "षडाष्टक / सेक्सटाइल (60° Sextile)", 10.0, "POSITIVE"),
    (120.0, "TRINE", "नवपंचम / त्रिकोण (120° Trine)", 15.0, "POSITIVE"),
    (90.0, "SQUARE", "केंद्र / चतुष्कोण (90° Square)", -12.0, "NEGATIVE"),
    (180.0, "OPPOSITION", "समसप्तक (180° Opposition)", -15.0, "NEGATIVE"),
    (45.0, "SEMI_SQUARE", "अर्ध-केंद्र (45° Semi-Square)", -8.0, "NEGATIVE"),
    (135.0, "SESQUIQUADRATE", "त्रि-अष्टमांश (135° Sesquiquadrate)", -8.0, "NEGATIVE"),
)

NADI_EVENT_KNOWLEDGE_BASE: dict[str, dict[str, Any]] = {
    "marriage": {
        "title_hi": "विवाह व दांपत्य योग (Marriage & Matrimony)",
        "title_en": "Marriage & Matrimony",
        "core_houses": [7],
        "good_houses": [2, 7, 11],
        "bad_houses": [1, 6, 10],
        "delay_houses": [8, 12],
        "primary_cusps": [7],
    },
    "job_career": {
        "title_hi": "नौकरी व पदोन्नति (Job & Career)",
        "title_en": "Job & Career",
        "core_houses": [6, 10],
        "good_houses": [2, 6, 10, 11],
        "bad_houses": [5, 8],
        "delay_houses": [12],
        "primary_cusps": [6, 10],
    },
    "business_startup": {
        "title_hi": "नया व्यापार व साझेदारी (Business)",
        "title_en": "Business & Partnership",
        "core_houses": [7, 10],
        "good_houses": [2, 7, 10, 11],
        "bad_houses": [5, 8],
        "delay_houses": [12],
        "primary_cusps": [7, 10],
    },
    "education": {
        "title_hi": "उच्च शिक्षा व परीक्षा सफलता (Education)",
        "title_en": "Education & Exams",
        "core_houses": [4, 9],
        "good_houses": [4, 9, 11],
        "bad_houses": [6, 8],
        "delay_houses": [12],
        "primary_cusps": [4, 9],
    },
    "house_property": {
        "title_hi": "मकान व प्रॉपर्टी खरीद (Property)",
        "title_en": "Property & Real Estate",
        "core_houses": [4],
        "good_houses": [4, 11, 12],
        "bad_houses": [3, 5, 8],
        "delay_houses": [],
        "primary_cusps": [4],
    },
    "vehicle": {
        "title_hi": "नया वाहन खरीद (Vehicle)",
        "title_en": "Vehicle Purchase",
        "core_houses": [4],
        "good_houses": [4, 11],
        "bad_houses": [3, 5, 8],
        "delay_houses": [],
        "primary_cusps": [4],
    },
    "foreign_travel": {
        "title_hi": "विदेश यात्रा व प्रवास (Foreign Travel)",
        "title_en": "Foreign Travel & Settlement",
        "core_houses": [9, 12],
        "good_houses": [3, 9, 12],
        "bad_houses": [2, 4, 11],
        "delay_houses": [8],
        "primary_cusps": [9, 12],
    },
    "child_birth": {
        "title_hi": "संतान सुख व योग (Child Birth)",
        "title_en": "Child Birth & Progeny",
        "core_houses": [5],
        "good_houses": [2, 5, 11],
        "bad_houses": [1, 4, 10],
        "delay_houses": [8, 12],
        "primary_cusps": [5],
    },
    "wealth_debt": {
        "title_hi": "धन लाभ व कर्ज मुक्ति (Wealth & Debt)",
        "title_en": "Wealth & Debt Relief",
        "core_houses": [2, 11],
        "good_houses": [2, 6, 10, 11],
        "bad_houses": [5, 8],
        "delay_houses": [12],
        "primary_cusps": [2, 11],
    },
    "health_recovery": {
        "title_hi": "स्वास्थ्य लाभ व रोग मुक्ति (Health)",
        "title_en": "Health Recovery",
        "core_houses": [1, 11],
        "good_houses": [1, 5, 9, 11],
        "bad_houses": [6, 8],
        "delay_houses": [12],
        "primary_cusps": [1, 11],
    },
}

DEFAULT_CUSPAL_ORB_DEG = 10.0 / 3.0  # 3°20'
_SLOW_TRANSIT_PLANETS = ("Jupiter", "Saturn", "Rahu", "Ketu")


def _angular_diff(lon1: float, lon2: float) -> float:
    diff = abs((lon1 % 360.0) - (lon2 % 360.0))
    return diff if diff <= 180.0 else 360.0 - diff


def _kp_coordinate_basic(longitude: float) -> dict[str, Any]:
    lon = longitude % 360.0
    sign_idx = int(lon // 30.0)
    sign_lord = SIGN_LORDS[sign_idx]
    nak_span = 800.0 / 60.0
    nak_idx = min(26, int(lon // nak_span))
    star_lord = VIMSHOTTARI_ORDER[nak_idx % 9]

    rem_min = (lon - nak_idx * nak_span) * 60.0
    star_idx = VIMSHOTTARI_ORDER.index(star_lord)
    sub_lord = star_lord
    accum = 0.0
    for i in range(9):
        candidate = VIMSHOTTARI_ORDER[(star_idx + i) % 9]
        span = (VIMSHOTTARI_YEARS[candidate] / 120.0) * 800.0
        if accum + span >= rem_min - 1e-9:
            sub_lord = candidate
            break
        accum += span

    return {
        "longitude": round(lon, 6),
        "sign_index": sign_idx + 1,
        "sign_name_en": SIGN_NAMES_EN[sign_idx],
        "sign_lord": sign_lord,
        "nakshatra_index": nak_idx + 1,
        "nakshatra_en": NAKSHATRAS_EN[nak_idx],
        "star_lord": star_lord,
        "sub_lord": sub_lord,
    }


def _pure_python_placidus(jd: float, latitude: float, longitude: float, kp_ayan: float) -> dict[int, float]:
    centuries = julian_centuries(jd)
    _, delta_epsilon = nutation(jd)
    true_obliquity_deg = _mean_obliquity(centuries) + delta_epsilon
    obl_rad = math.radians(true_obliquity_deg)
    sin_obl = math.sin(obl_rad)
    cos_obl = math.cos(obl_rad)
    tan_obl = math.tan(obl_rad)

    ramc_deg = _normalize(_sidereal_time(jd) + longitude)
    r_rad = math.radians(ramc_deg)
    clamped_lat = max(-65.5, min(65.5, latitude))
    tan_lat = math.tan(math.radians(clamped_lat))

    mc_trop = math.degrees(math.atan2(math.sin(r_rad), math.cos(r_rad) * cos_obl)) % 360.0
    asc_trop = math.degrees(
        math.atan2(math.cos(r_rad), -(sin_obl * tan_lat + cos_obl * math.sin(r_rad)))
    ) % 360.0

    def solve_cusp(offset_deg: float, factor: float, sign: float) -> float:
        alpha = math.radians((ramc_deg + offset_deg) % 360.0)
        base_alpha = alpha
        for _ in range(15):
            arg = max(-0.9999999, min(0.9999999, tan_lat * tan_obl * math.sin(alpha)))
            new_alpha = base_alpha + sign * factor * math.asin(arg)
            if abs(new_alpha - alpha) < 1e-9:
                alpha = new_alpha
                break
            alpha = new_alpha
        return math.degrees(math.atan2(math.sin(alpha), math.cos(alpha) * cos_obl)) % 360.0

    c11 = solve_cusp(30.0, 1.0 / 3.0, 1.0)
    c12 = solve_cusp(60.0, 2.0 / 3.0, 1.0)
    c2 = solve_cusp(120.0, 2.0 / 3.0, -1.0)
    c3 = solve_cusp(150.0, 1.0 / 3.0, -1.0)

    trop = {
        1: asc_trop, 2: c2, 3: c3, 4: (mc_trop + 180.0) % 360.0,
        5: (c11 + 180.0) % 360.0, 6: (c12 + 180.0) % 360.0,
        7: (asc_trop + 180.0) % 360.0, 8: (c2 + 180.0) % 360.0,
        9: (c3 + 180.0) % 360.0, 10: mc_trop, 11: c11, 12: c12,
    }
    return {h: _normalize(deg - kp_ayan) for h, deg in trop.items()}


def compute_kp_ephemeris(
    dt_utc: datetime,
    latitude: float,
    longitude: float,
    *,
    use_swisseph: bool = True,
) -> dict[str, Any]:
    """
    Layer 1: Compute KP New (VP291 / Straight Line) sidereal positions,
    is_retrograde flags, daily speeds, and 12 Placidus cusps via pyswisseph
    with pure-Python Meeus fallback.
    """
    utc_val = dt_utc.astimezone(timezone.utc)
    if _HAS_SWISSEPH and use_swisseph:
        try:
            ut_hour = (
                utc_val.hour
                + utc_val.minute / 60.0
                + utc_val.second / 3600.0
                + utc_val.microsecond / 3_600_000_000.0
            )
            jd = _swe.julday(utc_val.year, utc_val.month, utc_val.day, ut_hour)
            _swe.set_sid_mode(_swe.SIDM_KRISHNAMURTI_VP291)
            kp_ayan = float(_swe.get_ayanamsa_ut(jd)) % 360.0

            swe_map = {
                "Sun": _swe.SUN,
                "Moon": _swe.MOON,
                "Mars": _swe.MARS,
                "Mercury": _swe.MERCURY,
                "Jupiter": _swe.JUPITER,
                "Venus": _swe.VENUS,
                "Saturn": _swe.SATURN,
                "Rahu": _swe.MEAN_NODE,
            }
            planet_longitudes: dict[str, float] = {}
            speeds: dict[str, float] = {}
            retrograde: dict[str, bool] = {}
            for pname, pid in swe_map.items():
                res, _ = _swe.calc_ut(jd, pid, _swe.FLG_SIDEREAL | _swe.FLG_SPEED)
                planet_longitudes[pname] = float(res[0]) % 360.0
                spd = float(res[3])
                speeds[pname] = round(spd, 6)
                if pname == "Rahu":
                    retrograde[pname] = True
                elif pname in ("Sun", "Moon"):
                    retrograde[pname] = False
                else:
                    retrograde[pname] = spd < 0.0

            planet_longitudes["Ketu"] = (planet_longitudes["Rahu"] + 180.0) % 360.0
            speeds["Ketu"] = speeds["Rahu"]
            retrograde["Ketu"] = True

            clamped_lat = max(-65.5, min(65.5, latitude))
            cusps_tuple, _ = _swe.houses_ex(jd, clamped_lat, longitude, b"P", _swe.FLG_SIDEREAL)
            cusps = {i + 1: float(cusps_tuple[i]) % 360.0 for i in range(12)}
            return {
                "engine": "pyswisseph",
                "ayanamsa_mode": "KP New (VP291 / Straight Line)",
                "julian_day": jd,
                "kp_ayanamsha": round(kp_ayan, 6),
                "planet_longitudes": planet_longitudes,
                "speeds": speeds,
                "retrograde": retrograde,
                "cusps": cusps,
            }
        except Exception:
            pass

    jd = julian_day(utc_val)
    kp_ayan = _normalize(lahiri_ayanamsha(jd) - (6.0 / 60.0))
    trop_pos, _ = planetary_longitudes(jd)
    centuries = julian_centuries(jd)
    mean_node = _normalize(125.04452 - 1934.136261 * centuries)
    planet_longitudes = {
        p: _normalize(trop_pos[p] - kp_ayan)
        for p in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")
    }
    planet_longitudes["Rahu"] = _normalize(mean_node - kp_ayan)
    planet_longitudes["Ketu"] = _normalize(planet_longitudes["Rahu"] + 180.0)
    speeds, retrograde = planetary_speeds_and_retrograde(jd)
    cusps = _pure_python_placidus(jd, latitude, longitude, kp_ayan)
    return {
        "engine": "pure_python_meeus",
        "ayanamsa_mode": "KP Straight Line (Meeus Fallback)",
        "julian_day": jd,
        "kp_ayanamsha": round(kp_ayan, 6),
        "planet_longitudes": planet_longitudes,
        "speeds": speeds,
        "retrograde": retrograde,
        "cusps": cusps,
    }


def compute_slow_transit_positions(instant_utc: datetime) -> dict[str, dict[str, Any]]:
    """Compute KP sidereal longitudes and Star/Sub-Lords for Jupiter, Saturn, Rahu, Ketu."""
    utc_val = instant_utc.astimezone(timezone.utc)
    if _HAS_SWISSEPH:
        try:
            ut_hour = (
                utc_val.hour
                + utc_val.minute / 60.0
                + utc_val.second / 3600.0
            )
            jd = _swe.julday(utc_val.year, utc_val.month, utc_val.day, ut_hour)
            _swe.set_sid_mode(_swe.SIDM_KRISHNAMURTI_VP291)
            swe_ids = {
                "Jupiter": _swe.JUPITER,
                "Saturn": _swe.SATURN,
                "Rahu": _swe.MEAN_NODE,
            }
            lons: dict[str, float] = {}
            retro_flags: dict[str, bool] = {}
            for pname, pid in swe_ids.items():
                res, _ = _swe.calc_ut(jd, pid, _swe.FLG_SIDEREAL | _swe.FLG_SPEED)
                lons[pname] = float(res[0]) % 360.0
                retro_flags[pname] = True if pname == "Rahu" else float(res[3]) < 0.0
            lons["Ketu"] = (lons["Rahu"] + 180.0) % 360.0
            retro_flags["Ketu"] = True
            return {
                p: {**_kp_coordinate_basic(lons[p]), "is_retrograde": retro_flags[p]}
                for p in _SLOW_TRANSIT_PLANETS
            }
        except Exception:
            pass

    jd = julian_day(utc_val)
    kp_ayan = _normalize(lahiri_ayanamsha(jd) - (6.0 / 60.0))
    trop_pos, _ = planetary_longitudes(jd)
    centuries = julian_centuries(jd)
    mean_node = _normalize(125.04452 - 1934.136261 * centuries)
    lons = {
        "Jupiter": _normalize(trop_pos["Jupiter"] - kp_ayan),
        "Saturn": _normalize(trop_pos["Saturn"] - kp_ayan),
        "Rahu": _normalize(mean_node - kp_ayan),
    }
    lons["Ketu"] = _normalize(lons["Rahu"] + 180.0)
    _, retro = planetary_speeds_and_retrograde(jd)
    return {
        p: {**_kp_coordinate_basic(lons[p]), "is_retrograde": retro[p]}
        for p in _SLOW_TRANSIT_PLANETS
    }


def find_placidus_bhava_with_sandhi(
    planet_lon: float,
    cusps: dict[int, float],
    *,
    cuspal_shift: bool = True,
    cuspal_orb_deg: float = DEFAULT_CUSPAL_ORB_DEG,
) -> dict[str, Any]:
    """
    Map a longitude to its geometric Placidus Bhava and check 3°20' Cuspal Boundary Sandhi.
    If within cuspal_orb_deg of the next cusp and cuspal_shift is enabled, shifts to next_bhava.
    """
    lon = planet_lon % 360.0
    geometric = 12
    for h in range(1, 13):
        start = cusps[h] % 360.0
        end = cusps[h % 12 + 1] % 360.0
        if start < end:
            if start <= lon < end:
                geometric = h
                break
        else:
            if lon >= start or lon < end:
                geometric = h
                break

    next_h = geometric % 12 + 1
    dist_to_next = (cusps[next_h] - lon) % 360.0
    near_boundary = dist_to_next <= cuspal_orb_deg
    shifted = bool(cuspal_shift and near_boundary)
    effective = next_h if shifted else geometric
    return {
        "geometric_bhava": geometric,
        "effective_bhava": effective,
        "next_bhava": next_h,
        "distance_to_next_cusp": round(dist_to_next, 4),
        "near_cusp_boundary": near_boundary,
        "cuspal_shifted": shifted,
    }


def build_nadi_significator_matrix(
    planet_longitudes: dict[str, float],
    cusps: dict[int, float],
    *,
    cuspal_shift: bool = True,
    cuspal_orb_deg: float = DEFAULT_CUSPAL_ORB_DEG,
) -> dict[str, Any]:
    """
    Layer 2: 3-Step Planetary Script Generator (Planet / NL / SL)
    Handles:
    - Cuspal boundary Sandhi (3°20' orb toggle)
    - Untenanted planets (Self-Significators)
    - Rahu & Ketu inheritance from Sign Lord, conjunct planets & aspecting planets
    """
    planet_coords = {p: _kp_coordinate_basic(planet_longitudes[p]) for p in PLANETS}
    bhava_info = {
        p: find_placidus_bhava_with_sandhi(
            planet_longitudes[p],
            cusps,
            cuspal_shift=cuspal_shift,
            cuspal_orb_deg=cuspal_orb_deg,
        )
        for p in PLANETS
    }

    houses_owned: dict[str, list[int]] = {p: [] for p in PLANETS}
    cusp_coords: dict[int, dict[str, Any]] = {}
    for h in range(1, 13):
        c_coord = _kp_coordinate_basic(cusps[h])
        cusp_coords[h] = c_coord
        lord = c_coord["sign_lord"]
        if lord in houses_owned:
            houses_owned[lord].append(h)

    # Untenanted check: planet not appearing as Star Lord (NL) of any planet in chart
    star_lords_in_chart = {planet_coords[p]["star_lord"] for p in PLANETS}
    untenanted = {p: (p not in star_lords_in_chart) for p in PLANETS}

    # Base occupied + owned houses for non-nodes first
    base_planet_houses: dict[str, list[int]] = {}
    for p in PLANETS:
        eff_h = bhava_info[p]["effective_bhava"]
        if p in ("Rahu", "Ketu"):
            base_planet_houses[p] = [eff_h]
        else:
            base_planet_houses[p] = sorted(set([eff_h] + houses_owned[p]))

    # Strict Rahu & Ketu inheritance:
    # - Conjunction orb strictly <= 5.0 deg (never blind whole-bhava merge)
    # - Aspect inheritance strictly <= 3.5 deg primary opposition (180°) + Vedic special Graha Drishti
    #   (Western 60/90/120 deg hits stay exclusively in Hit Theory)
    _VEDIC_SPECIAL_DRISHTI: dict[str, tuple[int, ...]] = {
        "Mars": (4, 8),
        "Jupiter": (5, 9),
        "Saturn": (3, 10),
    }
    _NODE_CONJUNCTION_ORB_DEG = 5.0
    _NODE_PRIMARY_ASPECT_ORB_DEG = 3.5

    node_inheritance: dict[str, dict[str, Any]] = {}
    for node in ("Rahu", "Ketu"):
        node_lon = planet_longitudes[node]
        node_bhava = bhava_info[node]["effective_bhava"]
        sign_lord = planet_coords[node]["sign_lord"]

        conjunct: list[str] = []
        aspecting: list[str] = []
        for other in PLANETS:
            if other == node or other in ("Rahu", "Ketu"):
                continue
            other_bhava = bhava_info[other]["effective_bhava"]
            ang = _angular_diff(node_lon, planet_longitudes[other])
            if ang <= _NODE_CONJUNCTION_ORB_DEG:
                conjunct.append(other)
            else:
                strict_primary_opposition = abs(ang - 180.0) <= _NODE_PRIMARY_ASPECT_ORB_DEG
                special_targets = {
                    ((other_bhava - 1 + off - 1) % 12) + 1
                    for off in _VEDIC_SPECIAL_DRISHTI.get(other, ())
                }
                if strict_primary_opposition or (node_bhava in special_targets):
                    aspecting.append(other)

        inherited_sources = []
        for src in [sign_lord, *conjunct, *aspecting]:
            if src not in inherited_sources:
                inherited_sources.append(src)

        inherited_houses = sorted({
            h
            for src in inherited_sources
            for h in base_planet_houses[src]
        } | {node_bhava})

        base_planet_houses[node] = inherited_houses
        node_inheritance[node] = {
            "sign_lord": sign_lord,
            "conjunct_planets": conjunct,
            "aspecting_planets": aspecting,
            "conjunction_orb_deg": _NODE_CONJUNCTION_ORB_DEG,
            "aspect_orb_deg": _NODE_PRIMARY_ASPECT_ORB_DEG,
            "inherited_houses": inherited_houses,
        }

    # Build 3-Step Planetary Script for all 9 planets
    scripts: dict[str, dict[str, Any]] = {}
    for p in PLANETS:
        nl = planet_coords[p]["star_lord"]
        sl = planet_coords[p]["sub_lord"]
        p_houses = base_planet_houses[p]
        nl_houses = base_planet_houses[nl]
        sl_houses = base_planet_houses[sl]
        scripts[p] = {
            "planet": p,
            "planet_hi": PLANET_NAMES_HI[p],
            "longitude": planet_coords[p]["longitude"],
            "sign_name_en": planet_coords[p]["sign_name_en"],
            "sign_lord": planet_coords[p]["sign_lord"],
            "bhava_info": bhava_info[p],
            "is_untenanted": untenanted[p],
            "planet_level": {
                "occupied": [bhava_info[p]["effective_bhava"]],
                "owned": sorted(houses_owned[p]),
                "inherited_node_houses": node_inheritance[p]["inherited_houses"] if p in node_inheritance else [],
                "houses": p_houses,
            },
            "nl_level": {
                "lord": nl,
                "lord_hi": PLANET_NAMES_HI[nl],
                "houses": nl_houses,
            },
            "sl_level": {
                "lord": sl,
                "lord_hi": PLANET_NAMES_HI[sl],
                "houses": sl_houses,
            },
            "combined_houses": sorted(set(p_houses) | set(nl_houses) | set(sl_houses)),
            "node_inheritance": node_inheritance.get(p),
        }

    return {
        "cuspal_shift_enabled": cuspal_shift,
        "cuspal_orb_deg": round(cuspal_orb_deg, 4),
        "cusp_coords": cusp_coords,
        "planet_coords": planet_coords,
        "houses_owned": houses_owned,
        "untenanted_planets": [p for p in PLANETS if untenanted[p]],
        "node_inheritance": node_inheritance,
        "scripts": scripts,
    }


def _house_set_polarity(houses: list[int], rule: dict[str, Any]) -> tuple[int, int, int]:
    good = set(rule["good_houses"])
    bad = set(rule["bad_houses"])
    delay = set(rule.get("delay_houses", []))
    g_cnt = sum(1 for h in houses if h in good)
    b_cnt = sum(1 for h in houses if h in bad and h not in good)
    d_cnt = sum(1 for h in houses if h in delay and h not in good and h not in bad)
    return g_cnt, b_cnt, d_cnt


def _score_house_set(houses: list[int], rule: dict[str, Any]) -> float:
    """Score a planet/NL/SL house set separating primary core_houses from supporting good_houses."""
    if not houses:
        return 48.0
    g_cnt, b_cnt, d_cnt = _house_set_polarity(houses, rule)
    good = set(rule["good_houses"])
    core = set(rule.get("core_houses") or rule.get("primary_cusps", [])) & good
    core_cnt = sum(1 for h in houses if h in core)
    sup_cnt = g_cnt - core_cnt

    score = 48.0
    if core_cnt > 0:
        score += 24.0 + (core_cnt - 1) * 10.0 + sup_cnt * 8.0
        score -= b_cnt * 11.0
    elif sup_cnt > 0:
        score += 18.0 + (sup_cnt - 1) * 8.0
        score -= b_cnt * 11.0
    else:
        score -= b_cnt * 20.0
    score -= d_cnt * 5.0
    return round(max(0.0, min(100.0, score)), 2)


_TRUE_RETROGRADE_CANDIDATES = frozenset({"Mars", "Mercury", "Jupiter", "Venus", "Saturn"})


def _weighted_script_score(
    s_planet: float,
    s_nl: float,
    s_sl: float,
    is_untenanted: bool,
) -> float:
    """Apply authentic KP weights (0.40/0.25/0.35 for untenanted self-significator, else 0.15/0.50/0.35)."""
    if is_untenanted:
        return (0.40 * s_planet) + (0.25 * s_nl) + (0.35 * s_sl)
    return (0.15 * s_planet) + (0.50 * s_nl) + (0.35 * s_sl)


def _planet_event_quality(
    script: dict[str, Any],
    rule: dict[str, Any],
) -> tuple[float, int, int, bool]:
    """Compute a hitting planet's raw 3-step script score, Good/Bad house counts, and net-negative polarity."""
    p_houses = script["planet_level"]["houses"]
    nl_houses = script["nl_level"]["houses"]
    sl_houses = script["sl_level"]["houses"]
    base_score = round(
        _weighted_script_score(
            _score_house_set(p_houses, rule),
            _score_house_set(nl_houses, rule),
            _score_house_set(sl_houses, rule),
            bool(script.get("is_untenanted", False)),
        ),
        2,
    )
    g_cnt, b_cnt, _ = _house_set_polarity(script["combined_houses"], rule)
    raw_negative = base_score < 50.0 and (b_cnt > g_cnt or g_cnt == 0)
    return base_score, g_cnt, b_cnt, raw_negative


def _modulate_hit_delta(
    angle: float,
    base_pts: float,
    tightness: float,
    hitter_quality: tuple[float, int, int, bool],
    *,
    is_cusp_hit: bool = False,
) -> tuple[float, str]:
    """Modulate degree-hit polarity & magnitude using raw g_cnt vs b_cnt balance and calibrated script score."""
    base_score, g_cnt, b_cnt, raw_negative = hitter_quality
    q_norm = max(-1.0, min(1.0, (base_score - 50.0) / 35.0))
    is_good = (g_cnt > b_cnt) or (base_score >= 55.0)
    is_bad = (not is_good) and (raw_negative or (b_cnt > g_cnt and base_score < 50.0) or (b_cnt > 0 and g_cnt == 0 and base_score < 50.0))
    is_strong_pure_good = (b_cnt == 0) and (g_cnt >= 2) and (base_score >= 70.0)

    if angle == 0.0:
        if is_cusp_hit:
            mod = (12.0 if (not is_bad and g_cnt >= b_cnt) else -10.0) * tightness
        elif is_good:
            mod = 10.0 * tightness
        elif is_bad:
            mod = -10.0 * tightness
        else:
            mod = 2.0 * tightness
        return mod, ("POSITIVE" if mod >= 0.0 else "NEGATIVE")

    mag = abs(base_pts)
    if angle in (60.0, 120.0):
        if is_bad:
            mod = -mag * max(0.50, abs(q_norm)) * tightness
            return mod, "NEGATIVE"
        if is_good:
            mod = mag * max(0.55, q_norm) * tightness
            return mod, "POSITIVE"
        # Neutral balanced planets retain gentle positive flow (not negative penalty flip)
        mod = mag * 0.25 * tightness
        return mod, "POSITIVE"

    # Hard / friction angles (90°, 180°, 45°, 135°)
    if is_strong_pure_good:
        mod = mag * 0.35 * tightness
        return mod, "POSITIVE"
    if is_good:
        mod = -mag * 0.35 * tightness
        return mod, "NEGATIVE"
    mod = -mag * max(0.65, abs(min(0.0, q_norm))) * tightness
    return mod, "NEGATIVE"


def calculate_hit_theory_aspects(
    planet_longitudes: dict[str, float],
    cusps: dict[int, float],
    scripts: dict[str, dict[str, Any]],
    event_goal: str,
    *,
    orb_deg: float = 4.0,
) -> dict[str, Any]:
    """
    Layer 4B: Modulated Degree Hit Theory (exact Δθ within ±orb_deg, clamped [-12, +12]):
    - Flow hits (60°, 120°): positive support from Good/Neutral significators, negative obstacle from net-Bad significators
    - Hard hits (90°, 180°, 45°, 135°): obstacle from Bad/mixed planets, effortful constructive push from strong pure Good planets
    - Conjunction (0°): polarity determined by partner/hitting planet's Good vs Bad event balance
    Evaluates both Planet-to-Planet and Planet-to-Primary-Cusp hits.
    """
    rule = NADI_EVENT_KNOWLEDGE_BASE.get(event_goal, NADI_EVENT_KNOWLEDGE_BASE["job_career"])
    primary_cusps = rule["primary_cusps"]
    per_planet_hits: dict[str, list[dict[str, Any]]] = {p: [] for p in PLANETS}
    per_planet_modifier: dict[str, float] = {p: 0.0 for p in PLANETS}
    all_hits: list[dict[str, Any]] = []
    qualities = {p: _planet_event_quality(scripts[p], rule) for p in PLANETS}

    # 1. Planet-to-Planet degree hits
    for i, p1 in enumerate(PLANETS):
        for p2 in PLANETS[i + 1:]:
            # Rahu and Ketu are always 180 deg apart; do not double-penalize fixed axis
            if {p1, p2} == {"Rahu", "Ketu"}:
                continue
            delta = _angular_diff(planet_longitudes[p1], planet_longitudes[p2])
            for angle, name, name_hi, base_pts, _polarity in _HIT_ASPECT_DEFINITIONS:
                orb_diff = abs(delta - angle)
                if orb_diff <= orb_deg:
                    tightness = max(0.35, 1.0 - (orb_diff / (orb_deg * 1.5)))
                    # Impact on p1 comes from hitting partner p2; impact on p2 comes from p1
                    mod1, pol1 = _modulate_hit_delta(angle, base_pts, tightness, qualities[p2])
                    mod2, pol2 = _modulate_hit_delta(angle, base_pts, tightness, qualities[p1])
                    pair_pol = "POSITIVE" if (mod1 + mod2) >= 0.0 else "NEGATIVE"

                    per_planet_modifier[p1] += mod1
                    per_planet_modifier[p2] += mod2
                    hit_obj = {
                        "pair_type": "PLANET_PLANET",
                        "source": p1,
                        "target": p2,
                        "aspect": name,
                        "aspect_hi": name_hi,
                        "exact_angle": angle,
                        "angular_diff": round(delta, 3),
                        "orb_diff": round(orb_diff, 3),
                        "polarity": pair_pol,
                        "source_polarity": pol1,
                        "target_polarity": pol2,
                        "score_delta_source": round(mod1, 2),
                        "score_delta_target": round(mod2, 2),
                    }
                    all_hits.append(hit_obj)
                    per_planet_hits[p1].append({**hit_obj, "partner": p2, "polarity": pol1, "score_delta": round(mod1, 2)})
                    per_planet_hits[p2].append({**hit_obj, "partner": p1, "polarity": pol2, "score_delta": round(mod2, 2)})
                    break

    # 2. Planet-to-Primary-Cusp degree hits
    for p in PLANETS:
        q_p = qualities[p]
        for cusp_num in primary_cusps:
            delta = _angular_diff(planet_longitudes[p], cusps[cusp_num])
            for angle, name, name_hi, base_pts, _polarity in _HIT_ASPECT_DEFINITIONS:
                orb_diff = abs(delta - angle)
                if orb_diff <= orb_deg:
                    tightness = max(0.35, 1.0 - (orb_diff / (orb_deg * 1.5)))
                    mod, pol = _modulate_hit_delta(angle, base_pts, tightness, q_p, is_cusp_hit=True)
                    per_planet_modifier[p] += mod
                    hit_obj = {
                        "pair_type": "PLANET_CUSP",
                        "source": p,
                        "target": f"Cusp {cusp_num}",
                        "aspect": name,
                        "aspect_hi": name_hi,
                        "exact_angle": angle,
                        "angular_diff": round(delta, 3),
                        "orb_diff": round(orb_diff, 3),
                        "polarity": pol,
                        "hitter_event_score": q_p[0],
                        "score_delta": round(mod, 2),
                    }
                    all_hits.append(hit_obj)
                    per_planet_hits[p].append({**hit_obj, "partner": f"Cusp {cusp_num}"})
                    break

    clamped_modifiers = {
        p: round(max(-12.0, min(12.0, per_planet_modifier[p])), 2)
        for p in PLANETS
    }
    return {
        "event_goal": event_goal,
        "orb_deg": orb_deg,
        "planet_hit_modifiers": clamped_modifiers,
        "planet_hits": per_planet_hits,
        "all_hits": all_hits,
    }


def evaluate_nadi_promise_and_scores(
    matrix: dict[str, Any],
    planet_longitudes: dict[str, float],
    cusps: dict[int, float],
    event_goal: str,
    *,
    orb_deg: float = 4.0,
    retrograde_map: dict[str, bool] | None = None,
) -> dict[str, Any]:
    """
    Layer 4A & 4C:
    - Chart Promise check on Primary CSL's NL & SL scripts (plus planet_level when CSL is untenanted)
    - Hit Theory modifiers (clamped [-12, +12])
    - Weighted Planet Score = 0.15*S_Planet + 0.50*S_NL + 0.35*S_SL + Hit Modifier
    - Smart SL Gatekeeper Rule for net-negative negation Sub-Lords
    - Retrograde Delay Alert tracking for retrograde primary CSLs
    """
    rule = NADI_EVENT_KNOWLEDGE_BASE.get(event_goal, NADI_EVENT_KNOWLEDGE_BASE["job_career"])
    good = set(rule["good_houses"])
    bad = set(rule["bad_houses"])
    delay = set(rule.get("delay_houses", []))
    scripts = matrix["scripts"]
    cusp_coords = matrix["cusp_coords"]
    retro_flags = retrograde_map or {}

    hits = calculate_hit_theory_aspects(
        planet_longitudes,
        cusps,
        scripts,
        event_goal,
        orb_deg=orb_deg,
    )

    # A. Chart Promise (CSL Check)
    cusp_evals: list[dict[str, Any]] = []
    any_denied = False
    any_strong = False
    any_delay = False
    retro_csl_planets: list[str] = []

    for cusp_num in rule["primary_cusps"]:
        csl = cusp_coords[cusp_num]["sub_lord"]
        csl_script = scripts[csl]
        csl_is_untenanted = bool(csl_script["is_untenanted"])
        p_houses = csl_script["planet_level"]["houses"]
        nl_houses = csl_script["nl_level"]["houses"]
        sl_houses = csl_script["sl_level"]["houses"]

        # Untenanted CSL acts as Self-Significator: include planet_level houses in promise evaluation
        eval_nl_houses = sorted(set(nl_houses) | set(p_houses)) if csl_is_untenanted else nl_houses
        eval_sl_houses = sorted(set(sl_houses) | set(p_houses)) if csl_is_untenanted else sl_houses

        nl_good = [h for h in eval_nl_houses if h in good]
        sl_good = [h for h in eval_sl_houses if h in good]
        sl_bad = [h for h in eval_sl_houses if h in bad]
        nl_delay = [h for h in eval_nl_houses if h in delay and h not in bad]
        sl_delay = [h for h in eval_sl_houses if h in delay and h not in bad]

        if not sl_good and sl_bad:
            cusp_verdict = "DENIED"
            any_denied = True
        elif nl_good and sl_good and not sl_delay and not nl_delay and not sl_bad:
            cusp_verdict = "STRONG_PROMISE"
            any_strong = True
        elif sl_good or nl_good:
            cusp_verdict = "DELAYED_STRUGGLE"
            any_delay = True
        else:
            cusp_verdict = "DENIED"
            any_denied = True

        csl_is_retro = bool(retro_flags.get(csl, False) and csl in _TRUE_RETROGRADE_CANDIDATES)
        if csl_is_retro and csl not in retro_csl_planets:
            retro_csl_planets.append(csl)

        cusp_evals.append({
            "cusp": cusp_num,
            "csl": csl,
            "csl_hi": PLANET_NAMES_HI[csl],
            "csl_is_untenanted": csl_is_untenanted,
            "csl_is_retrograde": csl_is_retro,
            "retrograde_delay_alert": csl_is_retro,
            "csl_planet_houses": p_houses,
            "nl_lord": csl_script["nl_level"]["lord"],
            "sl_lord": csl_script["sl_level"]["lord"],
            "nl_houses": nl_houses,
            "sl_houses": sl_houses,
            "effective_nl_houses": eval_nl_houses,
            "effective_sl_houses": eval_sl_houses,
            "nl_good": nl_good,
            "sl_good": sl_good,
            "sl_bad": sl_bad,
            "delay_houses_active": sorted(set(nl_delay + sl_delay)),
            "verdict": cusp_verdict,
        })

    if any_strong and not any_denied:
        promise_status = "STRONG_PROMISE"
        promise_hi = "प्रबल चार्ट प्रॉमिस (Strong Promise — NL व SL दोनों शुभ भाव)"
    elif any_delay or (any_strong and any_denied):
        promise_status = "DELAYED_STRUGGLE"
        promise_hi = "विलंब / संघर्ष के साथ प्रॉमिस (Delayed / Mixed — 8/12 या बाधा सक्रिय)"
    else:
        promise_status = "DENIED"
        promise_hi = "कमजोर / अस्वीकृत प्रॉमिस (Denied — SL केवल बाधक भाव दे रहा है)"

    retro_csl_alert = bool(retro_csl_planets)
    retro_note_hi = (
        f"वक्री उप-स्वामी (Retrograde CSL) विलंब संकेत: {', '.join(PLANET_NAMES_HI[p] for p in retro_csl_planets)} वक्री होने के कारण परिणाम दोहराव या विलंब के बाद प्राप्त होगा।"
        if retro_csl_alert else ""
    )

    # Precompute each planet's own raw 3-step script score for Smart SL Gatekeeper check
    core = set(rule.get("core_houses") or rule.get("primary_cusps", []))
    level_scores: dict[str, tuple[float, float, float]] = {}
    raw_script_scores: dict[str, float] = {}
    for p in PLANETS:
        sc = scripts[p]
        s_p = _score_house_set(sc["planet_level"]["houses"], rule)
        s_nl = _score_house_set(sc["nl_level"]["houses"], rule)
        s_sl = _score_house_set(sc["sl_level"]["houses"], rule)
        level_scores[p] = (s_p, s_nl, s_sl)
        raw_script_scores[p] = round(
            _weighted_script_score(s_p, s_nl, s_sl, bool(sc["is_untenanted"])),
            2,
        )

    # C. Weighted Planet Score + Smart SL Gatekeeper Rule
    planet_scores: dict[str, dict[str, Any]] = {}
    for p in PLANETS:
        sc = scripts[p]
        p_houses = sc["planet_level"]["houses"]
        sl_houses = sc["sl_level"]["houses"]
        sl_lord = sc["sl_level"]["lord"]
        is_unt = bool(sc["is_untenanted"])

        s_planet, s_nl, s_sl = level_scores[p]
        hit_mod = hits["planet_hit_modifiers"][p]

        # Untenanted planet uses 0.40/0.25/0.35 weights + 5.0 bonus when planet_level has core/good house
        untenanted_bonus = 5.0 if (is_unt and any((h in core or h in good) for h in p_houses)) else 0.0
        weighted_raw = _weighted_script_score(s_planet, s_nl, s_sl, is_unt) + hit_mod + untenanted_bonus

        sl_good = [h for h in sl_houses if h in good]
        sl_bad = [h for h in sl_houses if h in bad and h not in good]
        sl_net_negative = raw_script_scores[sl_lord] < 50.0
        sl_gatekeeper_blocked = bool((not sl_good) and sl_bad and sl_net_negative)

        if sl_gatekeeper_blocked:
            final_score = round(max(0.0, min(weighted_raw, 25.0)), 2)
        else:
            final_score = round(max(0.0, min(100.0, weighted_raw)), 2)

        planet_scores[p] = {
            "planet": p,
            "planet_hi": PLANET_NAMES_HI[p],
            "s_planet": s_planet,
            "s_nl": s_nl,
            "s_sl": s_sl,
            "hit_modifier": hit_mod,
            "untenanted_bonus": untenanted_bonus,
            "is_untenanted": is_unt,
            "is_retrograde": bool(retro_flags.get(p, False)),
            "sl_lord_raw_script_score": raw_script_scores[sl_lord],
            "weighted_raw": round(weighted_raw, 2),
            "sl_gatekeeper_blocked": sl_gatekeeper_blocked,
            "final_score": final_score,
            "hits": hits["planet_hits"][p],
        }

    return {
        "event_goal": event_goal,
        "rule": rule,
        "promise": {
            "status": promise_status,
            "status_hi": promise_hi,
            "retrograde_delay_alert": retro_csl_alert,
            "retrograde_csl_planets": retro_csl_planets,
            "retrograde_delay_note_hi": retro_note_hi,
            "evaluations": cusp_evals,
        },
        "retrograde_delay_alert": retro_csl_alert,
        "hit_theory": hits,
        "planet_scores": planet_scores,
    }


def _nl_sl_houses(script: dict[str, Any]) -> set[int]:
    """Return the union of NL and SL signified houses, excluding noisy planet_level occupancy/ownership."""
    if "nl_level" in script or "sl_level" in script:
        nl = script.get("nl_level", {}).get("houses", [])
        sl = script.get("sl_level", {}).get("houses", [])
        return set(nl) | set(sl)
    return set(script.get("combined_houses", []))


def _collective_union_houses(
    script: dict[str, Any],
    is_untenanted: bool,
) -> set[int]:
    """Return NL+SL houses for normal planets, plus planet_level when the DBA lord is untenanted."""
    houses = _nl_sl_houses(script)
    if is_untenanted and ("planet_level" in script):
        houses |= set(script.get("planet_level", {}).get("houses", []))
    return houses


def compute_dba_window_metrics(
    planet_scores: dict[str, dict[str, Any]],
    scripts: dict[str, dict[str, Any]],
    good_houses: set[int],
    md: str,
    ad: str,
    pd: str,
    *,
    core_houses: set[int] | None = None,
) -> dict[str, Any]:
    """
    Compute Bhukti-primary DBA alignment score (0.30*MD + 0.45*AD + 0.25*PD),
    Collective Good-House Coverage Bonus (+5.0 when union of NL+SL — plus planet_level
    for untenanted DBA lords — covers >=1 core_house, >=75% good_houses, and AD NL/SL
    contains >=1 good_house), and selective negation block.
    """
    s_md = float(planet_scores[md]["final_score"])
    s_ad = float(planet_scores[ad]["final_score"])
    s_pd = float(planet_scores[pd]["final_score"])
    base_dba = round((0.30 * s_md) + (0.45 * s_ad) + (0.25 * s_pd), 2)

    effective_core = (core_houses & good_houses) if core_houses is not None else good_houses
    dba_union: set[int] = set()
    for lord in (md, ad, pd):
        lord_script = scripts[lord]
        lord_unt = bool(
            lord_script.get("is_untenanted")
            or planet_scores.get(lord, {}).get("is_untenanted")
        )
        dba_union |= _collective_union_houses(lord_script, lord_unt)

    covered_good = sorted(dba_union & good_houses)
    covered_core = sorted(dba_union & effective_core)
    good_total = max(1, len(good_houses))
    coverage_ratio = len(covered_good) / good_total
    ad_has_good = bool(_nl_sl_houses(scripts[ad]) & good_houses)

    has_collective_coverage = bool(
        covered_core
        and (coverage_ratio >= 0.75 - 1e-9)
        and ad_has_good
    )
    collective_bonus = 5.0 if has_collective_coverage else 0.0
    dba_score = round(min(100.0, base_dba + collective_bonus), 2)

    md_sl_blocked = bool(planet_scores[md]["sl_gatekeeper_blocked"])
    ad_sl_blocked = bool(planet_scores[ad]["sl_gatekeeper_blocked"])
    negation_blocked = bool(
        (ad_sl_blocked and s_pd < 65.0)
        or (md_sl_blocked and ad_sl_blocked)
    )
    return {
        "md_score": s_md,
        "ad_score": s_ad,
        "pd_score": s_pd,
        "base_dba_score": base_dba,
        "collective_coverage_bonus": collective_bonus,
        "covered_good_houses": covered_good,
        "covered_core_houses": covered_core,
        "ad_has_good_nl_sl": ad_has_good,
        "dba_score": dba_score,
        "negation_blocked": negation_blocked,
    }


def _enumerate_pd_windows(
    birth_utc: datetime,
    moon_lon: float,
    start_utc: datetime,
    end_utc: datetime,
) -> list[dict[str, Any]]:
    """Enumerate all (MD, AD, PD) Vimshottari windows overlapping [start_utc, end_utc]."""
    nak_span = 800.0 / 60.0
    nak_idx = min(26, int((moon_lon % 360.0) // nak_span))
    elapsed_deg = (moon_lon % 360.0) - nak_idx * nak_span
    rem_frac = 1.0 - (elapsed_deg / nak_span)
    birth_lord = VIMSHOTTARI_ORDER[nak_idx % 9]
    elapsed_yrs = VIMSHOTTARI_YEARS[birth_lord] * (1.0 - rem_frac)
    cycle_start = birth_utc - timedelta(days=elapsed_yrs * 365.25)

    windows: list[dict[str, Any]] = []
    # Cover up to 2 full 120-year cycles cleanly
    md_cursor = cycle_start
    for cycle_offset in range(18):
        md_lord = VIMSHOTTARI_ORDER[(nak_idx % 9 + cycle_offset) % 9]
        md_yrs = float(VIMSHOTTARI_YEARS[md_lord])
        md_end = md_cursor + timedelta(days=md_yrs * 365.25)
        if md_end >= start_utc and md_cursor <= end_utc:
            ad_first = VIMSHOTTARI_ORDER.index(md_lord)
            ad_cursor = md_cursor
            for ad_off in range(9):
                ad_lord = VIMSHOTTARI_ORDER[(ad_first + ad_off) % 9]
                ad_yrs = md_yrs * VIMSHOTTARI_YEARS[ad_lord] / 120.0
                ad_end = ad_cursor + timedelta(days=ad_yrs * 365.25)
                if ad_end >= start_utc and ad_cursor <= end_utc:
                    pd_first = VIMSHOTTARI_ORDER.index(ad_lord)
                    pd_cursor = ad_cursor
                    for pd_off in range(9):
                        pd_lord = VIMSHOTTARI_ORDER[(pd_first + pd_off) % 9]
                        pd_yrs = ad_yrs * VIMSHOTTARI_YEARS[pd_lord] / 120.0
                        pd_end = pd_cursor + timedelta(days=pd_yrs * 365.25)
                        if pd_end >= start_utc and pd_cursor <= end_utc:
                            windows.append({
                                "md": md_lord,
                                "ad": ad_lord,
                                "pd": pd_lord,
                                "start_utc": max(pd_cursor, start_utc),
                                "end_utc": min(pd_end, end_utc),
                            })
                        pd_cursor = pd_end
                ad_cursor = ad_end
        md_cursor = md_end
        if md_cursor > end_utc:
            break
    return windows


_TIER_PRIORITY_RANK: dict[str, int] = {
    "HIGH_PROBABILITY": 4,
    "MODERATE_SUPPORT": 3,
    "PARTIAL_TRANSIT": 2,
    "FAVORABLE_DBA": 1,
    "LOW_CONFIDENCE_CANDIDATE": 0,
}


def scan_dba_and_transit_windows(
    birth_utc: datetime,
    moon_lon: float,
    query_utc: datetime,
    cusps: dict[int, float],
    matrix: dict[str, Any],
    evaluation: dict[str, Any],
    *,
    horizon_years: int = 7,
    dba_threshold: float = 60.0,
    orb_deg: float = 4.0,
    max_windows: int | None = 5,
    retrograde_map: dict[str, bool] | None = None,
    end_utc_override: datetime | None = None,
    confirm_all_shortlisted: bool = False,
) -> dict[str, Any]:
    """
    Layer 5: Timing Engine (5-10 Year DBA Alignment + 3-Point Slow-Planet Transit Confirmation):
    DBA Score = 0.30 * Score_MD + 0.45 * Score_AD + 0.25 * Score_PD (+ 5.0 Collective Bonus)
    Shortlists windows >= dba_threshold with no SL negation block, then verifies
    slow-moving transits (Jupiter, Saturn, and Nodal Axis Rahu/Ketu) at start, midpoint, and end dates.
    Optional `end_utc_override`, `confirm_all_shortlisted`, and `max_windows=None` support
    exact ±2-year backtesting spans without altering default 5-10 yr API behavior.
    """
    if end_utc_override is not None:
        end_utc = end_utc_override
        reported_horizon: int | float = round(max(0.0, (end_utc - query_utc).days / 365.25), 2)
    else:
        horizon_clamped = max(5, min(10, int(horizon_years)))
        end_utc = query_utc + timedelta(days=horizon_clamped * 365.25)
        reported_horizon = horizon_clamped
    raw_windows = _enumerate_pd_windows(birth_utc, moon_lon, query_utc, end_utc)

    p_scores = evaluation["planet_scores"]
    rule = evaluation["rule"]
    good_houses = set(rule["good_houses"])
    core_houses = set(rule.get("core_houses") or rule["primary_cusps"])
    primary_cusps = rule["primary_cusps"]
    scripts = matrix["scripts"]
    retro_flags = retrograde_map if retrograde_map is not None else {
        p: bool(p_scores[p].get("is_retrograde", False)) for p in PLANETS
    }
    csl_retro_alert = bool(evaluation.get("promise", {}).get("retrograde_delay_alert", False))

    shortlisted: list[dict[str, Any]] = []
    fallback_candidates: list[dict[str, Any]] = []

    for win in raw_windows:
        md, ad, pd = win["md"], win["ad"], win["pd"]
        dba_metrics = compute_dba_window_metrics(
            p_scores,
            scripts,
            good_houses,
            md,
            ad,
            pd,
            core_houses=core_houses,
        )
        dba_score = dba_metrics["dba_score"]
        negation_blocked = dba_metrics["negation_blocked"]
        retro_dba_lords: list[str] = []
        for lord in (md, ad, pd):
            if retro_flags.get(lord, False) and lord in _TRUE_RETROGRADE_CANDIDATES and lord not in retro_dba_lords:
                retro_dba_lords.append(lord)

        entry = {
            "md": md,
            "ad": ad,
            "pd": pd,
            "dba_label": f"{md} / {ad} / {pd}",
            "dba_label_hi": f"{PLANET_NAMES_HI[md]} → {PLANET_NAMES_HI[ad]} → {PLANET_NAMES_HI[pd]}",
            "start_date": win["start_utc"].date().isoformat(),
            "end_date": win["end_utc"].date().isoformat(),
            "start_utc": win["start_utc"],
            "midpoint_utc": win["start_utc"] + (win["end_utc"] - win["start_utc"]) / 2,
            "end_utc": win["end_utc"],
            "dba_score": dba_score,
            "base_dba_score": dba_metrics["base_dba_score"],
            "collective_coverage_bonus": dba_metrics["collective_coverage_bonus"],
            "covered_good_houses": dba_metrics["covered_good_houses"],
            "md_score": dba_metrics["md_score"],
            "ad_score": dba_metrics["ad_score"],
            "pd_score": dba_metrics["pd_score"],
            "negation_blocked": negation_blocked,
            "retrograde_dba_lords": retro_dba_lords,
            "retrograde_delay_alert": bool(retro_dba_lords or csl_retro_alert),
        }
        fallback_candidates.append(entry)
        if dba_score >= dba_threshold and not negation_blocked:
            shortlisted.append(entry)

    shortlisted.sort(key=lambda w: w["dba_score"], reverse=True)
    candidates_to_confirm = shortlisted if confirm_all_shortlisted else shortlisted[:18]
    if not candidates_to_confirm:
        fallback_candidates.sort(key=lambda w: (not w["negation_blocked"], w["dba_score"]), reverse=True)
        candidates_to_confirm = fallback_candidates[:5]

    confirmed_windows: list[dict[str, Any]] = []
    for cand in candidates_to_confirm:
        dba_lords = {cand["md"], cand["ad"], cand["pd"]}
        dba_signified_houses = {
            h
            for lord in dba_lords
            for h in scripts[lord]["combined_houses"]
        }
        target_houses = (good_houses & dba_signified_houses) or good_houses

        # Strict 3-Point Double-Transit Verification at Start, Midpoint, and End:
        # Bare bhava occupancy alone does NOT confirm; planet requires NL/SL match with active DBA
        # OR positive primary cusp hit (0/60/120 deg).
        checkpoints = (
            ("start", cand["start_utc"]),
            ("mid", cand["midpoint_utc"]),
            ("end", cand["end_utc"]),
        )
        per_planet_conf: dict[str, dict[str, Any]] = {}
        matched_checkpoint_labels: set[str] = set()

        for cp_name, cp_dt in checkpoints:
            transits = compute_slow_transit_positions(cp_dt)
            for t_planet, t_info in transits.items():
                t_bhava = find_placidus_bhava_with_sandhi(
                    t_info["longitude"], cusps, cuspal_shift=matrix["cuspal_shift_enabled"]
                )["effective_bhava"]
                nl_match = t_info["star_lord"] in dba_lords
                sl_match = t_info["sub_lord"] in dba_lords
                house_match = t_bhava in target_houses
                cusp_hit = any(
                    abs(_angular_diff(t_info["longitude"], cusps[c]) - ang) <= orb_deg
                    for c in primary_cusps
                    for ang in (0.0, 60.0, 120.0)
                )

                if nl_match or sl_match or cusp_hit:
                    matched_checkpoint_labels.add(cp_name)
                    cp_reasons: list[str] = []
                    if nl_match:
                        cp_reasons.append(f"NL={t_info['star_lord']}")
                    if sl_match:
                        cp_reasons.append(f"SL={t_info['sub_lord']}")
                    if cusp_hit:
                        cp_reasons.append("Positive Cusp Hit")
                    if house_match:
                        cp_reasons.append(f"House {t_bhava}")

                    bucket = per_planet_conf.get(t_planet)
                    if bucket is None:
                        bucket = {
                            "transit_planet": t_planet,
                            "transit_planet_hi": PLANET_NAMES_HI[t_planet],
                            "longitude": t_info["longitude"],
                            "star_lord": t_info["star_lord"],
                            "sub_lord": t_info["sub_lord"],
                            "transit_bhava": t_bhava,
                            "is_retrograde": t_info["is_retrograde"],
                            "has_nl_sl": False,
                            "has_cusp_hit": False,
                            "matched_checkpoints": [],
                            "reasons": [],
                            "_rep_cp": "",
                        }
                        per_planet_conf[t_planet] = bucket

                    if nl_match or sl_match:
                        bucket["has_nl_sl"] = True
                    if cusp_hit:
                        bucket["has_cusp_hit"] = True
                    if cp_name not in bucket["matched_checkpoints"]:
                        bucket["matched_checkpoints"].append(cp_name)
                    for reason in cp_reasons:
                        if reason not in bucket["reasons"]:
                            bucket["reasons"].append(reason)
                    # Prefer midpoint snapshot as representative coordinate if matched
                    if cp_name == "mid" or bucket["_rep_cp"] == "":
                        bucket["longitude"] = t_info["longitude"]
                        bucket["star_lord"] = t_info["star_lord"]
                        bucket["sub_lord"] = t_info["sub_lord"]
                        bucket["transit_bhava"] = t_bhava
                        bucket["is_retrograde"] = t_info["is_retrograde"]
                        bucket["_rep_cp"] = cp_name

        confirmations: list[dict[str, Any]] = []
        for bucket in per_planet_conf.values():
            bucket.pop("_rep_cp", None)
            confirmations.append(bucket)

        conf_map = {c["transit_planet"]: c for c in confirmations}
        jup_conf = conf_map.get("Jupiter")
        sat_conf = conf_map.get("Saturn")
        nodal_confs = [conf_map[p] for p in ("Rahu", "Ketu") if p in conf_map]
        heavy_confs = [c for c in (jup_conf, sat_conf) if c is not None]
        effective_confirmation_count = (
            (1 if jup_conf is not None else 0)
            + (1 if sat_conf is not None else 0)
            + (1 if nodal_confs else 0)
        )

        jup_and_sat = (jup_conf is not None) and (sat_conf is not None)
        heavy_plus_node_with_nl_sl = bool(
            heavy_confs
            and nodal_confs
            and any(c["has_nl_sl"] for c in heavy_confs + nodal_confs)
        )
        heavy_double_lock = any(
            c["has_nl_sl"] and c["has_cusp_hit"]
            for c in heavy_confs
        )
        transit_confirmed = bool(jup_and_sat or heavy_plus_node_with_nl_sl or heavy_double_lock)
        partial_transit = bool((not transit_confirmed) and effective_confirmation_count >= 1)
        passed_threshold = cand["dba_score"] >= dba_threshold and not cand["negation_blocked"]
        if passed_threshold and transit_confirmed and cand["dba_score"] >= 65.0:
            tier = "HIGH_PROBABILITY"
        elif passed_threshold and transit_confirmed and cand["dba_score"] >= 60.0:
            tier = "MODERATE_SUPPORT"
        elif passed_threshold and cand["dba_score"] >= 60.0 and not transit_confirmed:
            tier = "PARTIAL_TRANSIT" if partial_transit else "FAVORABLE_DBA"
        else:
            tier = "LOW_CONFIDENCE_CANDIDATE"
        confirmed_windows.append({
            "md": cand["md"],
            "ad": cand["ad"],
            "pd": cand["pd"],
            "dba_label": cand["dba_label"],
            "dba_label_hi": cand["dba_label_hi"],
            "start_date": cand["start_date"],
            "end_date": cand["end_date"],
            "dba_score": cand["dba_score"],
            "base_dba_score": cand["base_dba_score"],
            "collective_coverage_bonus": cand["collective_coverage_bonus"],
            "covered_good_houses": cand["covered_good_houses"],
            "md_score": cand["md_score"],
            "ad_score": cand["ad_score"],
            "pd_score": cand["pd_score"],
            "negation_blocked": cand["negation_blocked"],
            "passed_dba_threshold": passed_threshold,
            "retrograde_delay_alert": cand["retrograde_delay_alert"],
            "retrograde_dba_lords": cand["retrograde_dba_lords"],
            "transit_checkpoints_checked": ["start", "mid", "end"],
            "matched_checkpoints": [c for c in ("start", "mid", "end") if c in matched_checkpoint_labels],
            "transit_confirmed": transit_confirmed,
            "partial_transit": partial_transit,
            "confirmation_count": effective_confirmation_count,
            "slow_planet_confirmations": confirmations,
            "priority_tier": tier,
        })

    confirmed_windows.sort(
        key=lambda w: (
            _TIER_PRIORITY_RANK.get(w["priority_tier"], 0),
            w["dba_score"],
            w["confirmation_count"],
        ),
        reverse=True,
    )

    top_windows = confirmed_windows if max_windows is None else confirmed_windows[:max_windows]
    return {
        "query_datetime": query_utc.isoformat(),
        "horizon_years": reported_horizon,
        "dba_threshold": dba_threshold,
        "transit_checkpoints": ["start", "mid", "end"],
        "retrograde_delay_alert": bool(csl_retro_alert or any(w["retrograde_delay_alert"] for w in top_windows)),
        "total_pd_windows_scanned": len(raw_windows),
        "shortlisted_count": len(shortlisted),
        "windows": top_windows,
    }


def build_kp_nadi_report(
    birth_datetime: datetime,
    latitude: float,
    longitude: float,
    *,
    query_datetime: datetime | None = None,
    cuspal_shift: bool = True,
    horizon_years: int = 7,
    orb_deg: float = 4.0,
) -> dict[str, Any]:
    """Run all 5 layers of the KP-Nadi + Hit Theory + DBA + Transit engine across all events."""
    birth_utc = birth_datetime.astimezone(timezone.utc)
    query_utc = (query_datetime or datetime.now(timezone.utc)).astimezone(timezone.utc)
    ephem = compute_kp_ephemeris(birth_utc, latitude, longitude)
    cusps = ephem["cusps"]
    planet_lons = ephem["planet_longitudes"]
    retro_map = ephem["retrograde"]

    matrix = build_nadi_significator_matrix(
        planet_lons,
        cusps,
        cuspal_shift=cuspal_shift,
    )

    events: dict[str, Any] = {}
    moon_lon = planet_lons["Moon"]
    for goal_key in NADI_EVENT_KNOWLEDGE_BASE:
        eval_res = evaluate_nadi_promise_and_scores(
            matrix,
            planet_lons,
            cusps,
            goal_key,
            orb_deg=orb_deg,
            retrograde_map=retro_map,
        )
        timing_res = scan_dba_and_transit_windows(
            birth_utc,
            moon_lon,
            query_utc,
            cusps,
            matrix,
            eval_res,
            horizon_years=horizon_years,
            orb_deg=orb_deg,
            retrograde_map=retro_map,
        )
        events[goal_key] = {
            **eval_res,
            "timing": timing_res,
        }

    return {
        "query_datetime": query_utc.isoformat(),
        "ephemeris": {
            "engine": ephem["engine"],
            "ayanamsa_mode": ephem["ayanamsa_mode"],
            "kp_ayanamsha": ephem["kp_ayanamsha"],
            "retrograde": retro_map,
            "speeds": ephem["speeds"],
            "cusps": {str(h): round(deg, 6) for h, deg in cusps.items()},
        },
        "significator_matrix": matrix,
        "events": events,
    }
