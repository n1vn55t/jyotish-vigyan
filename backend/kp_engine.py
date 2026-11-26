"""
KP Astrology (Krishnamurti Paddhati) Exact Date & Event Engine.
100% Pure Python implementation:
- Pure-Python Placidus House Cusps (RAMC, Obliquity, semi-arc trisection iteration)
- Krishnamurti (KP) Ayanamsha & Sidereal Longitudes
- 249 KP Sub-Lord & Sub-Sub-Lord (Prana) division
- 4-Fold Significators (ABCD Hierarchy)
- Cuspal Sub-Lord (CSL) Promise & Event House Rules
- Ruling Planets (RP - Lagna/Moon Sign-Star-Sub + Day Lord)
- 5-Level Prana Dasha & Transit Exact Date Pinpointing
- Strict Hindi Localization (हिंदी शब्द (English Term))
"""

from __future__ import annotations

import math
from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Literal
from zoneinfo import ZoneInfo

from pure_ephemeris import (
    _mean_obliquity,
    _normalize,
    _sidereal_time,
    compute_local_sunrise_sunset,
    julian_centuries,
    julian_day,
    lahiri_ayanamsha,
    nutation,
    planetary_longitudes,
)
from kp_nadi_engine import (
    NADI_EVENT_KNOWLEDGE_BASE,
    _HAS_SWISSEPH,
    _swe,
    build_kp_nadi_report,
    build_nadi_significator_matrix,
    compute_kp_ephemeris,
    evaluate_nadi_promise_and_scores,
    scan_dba_and_transit_windows,
)

PLANETS = [
    "Sun",
    "Moon",
    "Mars",
    "Mercury",
    "Jupiter",
    "Venus",
    "Saturn",
    "Rahu",
    "Ketu",
]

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

VIMSHOTTARI_ORDER = [
    "Ketu",
    "Venus",
    "Sun",
    "Moon",
    "Mars",
    "Rahu",
    "Jupiter",
    "Saturn",
    "Mercury",
]

NAKSHATRAS_EN = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
    "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni",
    "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha",
    "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha",
    "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"
]

NAKSHATRAS_HI = [
    "अश्विनी (Ashwini)", "भरणी (Bharani)", "कृत्तिका (Krittika)", "रोहिणी (Rohini)",
    "मृगशिरा (Mrigashira)", "आर्द्रा (Ardra)", "पुनर्वसु (Punarvasu)", "पुष्य (Pushya)",
    "आश्लेषा (Ashlesha)", "मघा (Magha)", "पूर्वाफाल्गुनी (Purva Phalguni)", "उत्तराफाल्गुनी (Uttara Phalguni)",
    "हस्त (Hasta)", "चित्रा (Chitra)", "स्वाति (Swati)", "विशाखा (Vishakha)",
    "अनुराधा (Anuradha)", "ज्येष्ठा (Jyeshtha)", "मूल (Mula)", "पूर्वाषाढ़ा (Purva Ashadha)",
    "उत्तराषाढ़ा (Uttara Ashadha)", "श्रवण (Shravana)", "धनिष्ठा (Dhanishta)", "शतभिषा (Shatabhisha)",
    "पूर्वाभाद्रपद (Purva Bhadrapada)", "उत्तराभाद्रपद (Uttara Bhadrapada)", "रेवती (Revati)"
]

SIGN_NAMES_EN = [
    "Aries", "Taurus", "Gemini", "Cancer",
    "Leo", "Virgo", "Libra", "Scorpio",
    "Sagittarius", "Capricorn", "Aquarius", "Pisces"
]

SIGN_NAMES_HI = [
    "मेष (Aries)", "वृषभ (Taurus)", "मिथुन (Gemini)", "कर्क (Cancer)",
    "सिंह (Leo)", "कन्या (Virgo)", "तुला (Libra)", "वृश्चिक (Scorpio)",
    "धनु (Sagittarius)", "मकर (Capricorn)", "कुंभ (Aquarius)", "मीन (Pisces)"
]

SIGN_LORDS = [
    "Mars", "Venus", "Mercury", "Moon",
    "Sun", "Mercury", "Venus", "Mars",
    "Jupiter", "Saturn", "Saturn", "Jupiter"
]

WEEKDAY_LORDS = [
    "Moon",     # Monday
    "Mars",     # Tuesday
    "Mercury",  # Wednesday
    "Jupiter",  # Thursday
    "Venus",    # Friday
    "Saturn",   # Saturday
    "Sun",      # Sunday
]

WEEKDAY_NAMES_HI = {
    "Moon": "सोमवार (Monday)",
    "Mars": "मंगलवार (Tuesday)",
    "Mercury": "बुधवार (Wednesday)",
    "Jupiter": "गुरुवार (Thursday)",
    "Venus": "शुक्रवार (Friday)",
    "Saturn": "शनिवार (Saturday)",
    "Sun": "रविवार (Sunday)",
}

# Canonical KP Event Definitions
KP_EVENT_RULES: dict[str, dict[str, Any]] = {
    "job_career": {
        "title_hi": "नौकरी व पदोन्नति (Job & Promotion)",
        "title_en": "Job & Career Promotion",
        "primary_cusps": [6, 10],
        "supportive_houses": [2, 6, 10, 11],
        "obstruction_houses": [5, 8, 12],
        "karakas": ["Sun", "Saturn", "Mercury"],
        "default_upay": "सूर्य को तांबे के लोटे से अर्घ्य दें और कार्यस्थल पर वाणी में संतुलन रखें।"
    },
    "business_startup": {
        "title_hi": "नया व्यापार व साझेदारी (Business Launch & Partnership)",
        "title_en": "Business Launch & Expansion",
        "primary_cusps": [7, 10],
        "supportive_houses": [2, 7, 10, 11],
        "obstruction_houses": [5, 8, 12],
        "karakas": ["Mercury", "Jupiter"],
        "default_upay": "हरे वस्त्र या मूंग दाल का दान करें और व्यापारिक स्थान पर कपूर जलाएं।"
    },
    "marriage": {
        "title_hi": "विवाह व दांपत्य योग (Marriage & Relationship)",
        "title_en": "Marriage & Matrimony",
        "primary_cusps": [7],
        "supportive_houses": [2, 7, 11],
        "obstruction_houses": [1, 6, 10],
        "karakas": ["Venus", "Jupiter"],
        "default_upay": "चांदी का चौकोर टुकड़ा अपने पास रखें और शुक्रवार को मंदिर में सफेद मिठाई चढ़ाएं।"
    },
    "child_birth": {
        "title_hi": "संतान प्राप्ति योग (Child Birth & Progeny)",
        "title_en": "Child Birth & Progeny",
        "primary_cusps": [5],
        "supportive_houses": [2, 5, 11],
        "obstruction_houses": [1, 4, 10],
        "karakas": ["Jupiter", "Ketu"],
        "default_upay": "काले-सफेद कंबल या तिल का दान करें; कुत्ते को रोटी दें।"
    },
    "house_property": {
        "title_hi": "मकान व भूमि खरीद (House & Property Purchase)",
        "title_en": "House & Land Property",
        "primary_cusps": [4],
        "supportive_houses": [4, 11, 12],
        "obstruction_houses": [3, 8],
        "karakas": ["Mars", "Saturn"],
        "default_upay": "मंगलवार को रेवड़ी या बताशे जलप्रवाह करें और भूमि पर मीठी रोटी अर्पित करें।"
    },
    "vehicle": {
        "title_hi": "वाहन खरीद योग (Vehicle Purchase)",
        "title_en": "Vehicle Purchase",
        "primary_cusps": [4],
        "supportive_houses": [4, 9, 11],
        "obstruction_houses": [3, 8],
        "karakas": ["Venus", "Mars"],
        "default_upay": "सफेद गाय को चारा खिलाएं और चांदी के बर्तन से जल ग्रहण करें।"
    },
    "wealth_debt": {
        "title_hi": "धन लाभ व कर्ज मुक्ति (Wealth & Debt Relief)",
        "title_en": "Wealth Gain & Debt Clearance",
        "primary_cusps": [2, 11],
        "supportive_houses": [2, 6, 11],
        "obstruction_houses": [5, 8, 12],
        "karakas": ["Jupiter", "Mercury"],
        "default_upay": "पीले चने की दाल गुरुवार को मंदिर में दें; केसर का तिलक नाभि व माथे पर लगाएं।"
    },
    "foreign_travel": {
        "title_hi": "विदेश यात्रा व प्रवास (Foreign Travel & Settlement)",
        "title_en": "Foreign Travel & Relocation",
        "primary_cusps": [12],
        "supportive_houses": [3, 9, 12],
        "obstruction_houses": [4, 11],
        "karakas": ["Moon", "Rahu"],
        "default_upay": "पानी में बहते जल में नारियल प्रवाहित करें और पक्षियों को बाजरा डालें।"
    },
    "health_recovery": {
        "title_hi": "स्वास्थ्य लाभ व रोग मुक्ति (Health Recovery & Vitality)",
        "title_en": "Health Recovery & Vitality",
        "primary_cusps": [1, 11],
        "supportive_houses": [1, 5, 11],
        "obstruction_houses": [6, 8, 12],
        "karakas": ["Sun", "Mars"],
        "default_upay": "सूर्य नमस्कार करें और बहते पानी में गुड़ प्रवाहित करें।"
    },
    "education": {
        "title_hi": "उच्च शिक्षा व परीक्षा सफलता (Education & Exams)",
        "title_en": "Education & Exams",
        "primary_cusps": [4, 9],
        "supportive_houses": [4, 9, 11],
        "obstruction_houses": [6, 8, 12],
        "karakas": ["Mercury", "Jupiter"],
        "default_upay": "बुधवार को हरे फल या मूंग का दान करें और अध्ययन कक्ष में केसर का तिलक लगाएं।"
    },
}


def calculate_kp_ayanamsha(jd: float) -> float:
    """
    Calculate Krishnamurti (KP) Ayanamsha for a given Julian Day.
    Standard Krishnamurti Ayanamsha is ~6 arcminutes (0.1 deg) less than Lahiri.
    """
    lahiri = lahiri_ayanamsha(jd)
    return _normalize(lahiri - (6.0 / 60.0))


def calculate_placidus_cusps(
    jd: float,
    latitude: float,
    longitude: float,
    kp_ayanamsha: float,
) -> dict[int, float]:
    """
    Calculate exact 12 Placidus House Cusps in KP Sidereal Longitude.
    Uses RAMC, true obliquity, MC/Asc trigonometry, and iterative semi-arc trisection.
    """
    centuries = julian_centuries(jd)
    delta_psi, delta_epsilon = nutation(jd)
    true_obliquity_deg = _mean_obliquity(centuries) + delta_epsilon
    obl_rad = math.radians(true_obliquity_deg)
    sin_obl = math.sin(obl_rad)
    cos_obl = math.cos(obl_rad)
    tan_obl = math.tan(obl_rad)

    ramc_deg = _normalize(_sidereal_time(jd) + longitude)
    r_rad = math.radians(ramc_deg)

    # Clamp latitude to avoid polar singularity (Placidus holds up to ~66°)
    clamped_lat = max(-65.5, min(65.5, latitude))
    lat_rad = math.radians(clamped_lat)
    tan_lat = math.tan(lat_rad)

    # 10th Cusp (MC) Tropical
    mc_tropical = math.degrees(
        math.atan2(math.sin(r_rad), math.cos(r_rad) * cos_obl)
    ) % 360.0

    # 1st Cusp (Ascendant) Tropical
    asc_tropical = math.degrees(
        math.atan2(
            math.cos(r_rad),
            -(sin_obl * tan_lat + cos_obl * math.sin(r_rad))
        )
    ) % 360.0

    def solve_intermediate_cusp(
        offset_deg: float,
        factor: float,
        sign: float,
    ) -> float:
        """Iterative solution of Placidus semi-arc trisection."""
        alpha = math.radians((ramc_deg + offset_deg) % 360.0)
        base_alpha = math.radians((ramc_deg + offset_deg) % 360.0)
        for _ in range(15):
            sin_a = math.sin(alpha)
            tan_delta = tan_obl * sin_a
            arg = max(-0.9999999, min(0.9999999, tan_lat * tan_delta))
            ad = math.asin(arg)
            new_alpha = base_alpha + sign * factor * ad
            if abs(new_alpha - alpha) < 1e-9:
                alpha = new_alpha
                break
            alpha = new_alpha
        lam = math.atan2(math.sin(alpha), math.cos(alpha) * cos_obl)
        return math.degrees(lam) % 360.0

    # Diurnal & Nocturnal intermediate cusps
    c11_trop = solve_intermediate_cusp(30.0, 1.0 / 3.0, 1.0)
    c12_trop = solve_intermediate_cusp(60.0, 2.0 / 3.0, 1.0)
    c2_trop = solve_intermediate_cusp(120.0, 2.0 / 3.0, -1.0)
    c3_trop = solve_intermediate_cusp(150.0, 1.0 / 3.0, -1.0)

    # Symmetrical opposite cusps (180° opposite)
    tropical_cusps = {
        1: asc_tropical,
        2: c2_trop,
        3: c3_trop,
        4: (mc_tropical + 180.0) % 360.0,
        5: (c11_trop + 180.0) % 360.0,
        6: (c12_trop + 180.0) % 360.0,
        7: (asc_tropical + 180.0) % 360.0,
        8: (c2_trop + 180.0) % 360.0,
        9: (c3_trop + 180.0) % 360.0,
        10: mc_tropical,
        11: c11_trop,
        12: c12_trop,
    }

    # Convert to KP Sidereal Longitudes
    return {
        h: _normalize(deg - kp_ayanamsha)
        for h, deg in tropical_cusps.items()
    }


def get_kp_coordinate(longitude: float) -> dict[str, Any]:
    """
    Given any sidereal longitude (0°–360°), return:
    - Degree within Sign formatted
    - Sign Lord, Star Lord (Nakshatra), Sub-Lord, Sub-Sub-Lord (Prana)
    """
    lon = longitude % 360.0
    sign_idx = int(lon // 30)
    deg_in_sign = lon - (sign_idx * 30.0)
    deg_int = int(deg_in_sign)
    min_float = (deg_in_sign - deg_int) * 60.0
    min_int = int(min_float)
    sec_int = int((min_float - min_int) * 60.0)

    sign_name_en = SIGN_NAMES_EN[sign_idx]
    sign_name_hi = SIGN_NAMES_HI[sign_idx]
    sign_lord = SIGN_LORDS[sign_idx]

    # Nakshatra (800 arcminutes = 13° 20')
    nak_span_deg = 800.0 / 60.0  # 13.333333333333334
    nak_idx = min(26, int(lon // nak_span_deg))
    nak_name_en = NAKSHATRAS_EN[nak_idx]
    nak_name_hi = NAKSHATRAS_HI[nak_idx]
    star_lord = VIMSHOTTARI_ORDER[nak_idx % 9]

    # Remainder in minutes inside current Nakshatra
    nak_start = nak_idx * nak_span_deg
    rem_min = (lon - nak_start) * 60.0

    # Sub-Lord calculation (proportional to Dasha years in 800')
    star_lord_idx = VIMSHOTTARI_ORDER.index(star_lord)
    sub_lord = None
    sub_sub_lord = None
    accum_sub = 0.0
    sub_span = 0.0

    for i in range(9):
        curr_sub = VIMSHOTTARI_ORDER[(star_lord_idx + i) % 9]
        curr_sub_span = (VIMSHOTTARI_YEARS[curr_sub] / 120.0) * 800.0
        if accum_sub + curr_sub_span >= rem_min - 1e-9:
            sub_lord = curr_sub
            sub_span = curr_sub_span

            # Sub-Sub-Lord (Prana) calculation
            rem_inside_sub = rem_min - accum_sub
            sub_lord_idx = VIMSHOTTARI_ORDER.index(sub_lord)
            accum_ss = 0.0
            for j in range(9):
                curr_ss = VIMSHOTTARI_ORDER[(sub_lord_idx + j) % 9]
                curr_ss_span = (VIMSHOTTARI_YEARS[curr_ss] / 120.0) * sub_span
                if accum_ss + curr_ss_span >= rem_inside_sub - 1e-9:
                    sub_sub_lord = curr_ss
                    break
                accum_ss += curr_ss_span
            break
        accum_sub += curr_sub_span

    sub_lord = sub_lord or star_lord
    sub_sub_lord = sub_sub_lord or sub_lord

    degree_formatted = f"{deg_int:02d}° {min_int:02d}' {sec_int:02d}\""

    return {
        "longitude": round(lon, 6),
        "degree_formatted": degree_formatted,
        "sign_index": sign_idx + 1,
        "sign_name_en": sign_name_en,
        "sign_name_hi": sign_name_hi,
        "sign_lord": sign_lord,
        "sign_lord_hi": PLANET_NAMES_HI[sign_lord],
        "nakshatra_index": nak_idx + 1,
        "nakshatra_en": nak_name_en,
        "nakshatra_hi": nak_name_hi,
        "star_lord": star_lord,
        "star_lord_hi": PLANET_NAMES_HI[star_lord],
        "sub_lord": sub_lord,
        "sub_lord_hi": PLANET_NAMES_HI[sub_lord],
        "sub_sub_lord": sub_sub_lord,
        "sub_sub_lord_hi": PLANET_NAMES_HI[sub_sub_lord],
    }


def find_placidus_bhava(planet_lon: float, cusps: dict[int, float]) -> int:
    """Find which Placidus Bhava (1..12) a given longitude falls in."""
    lon = planet_lon % 360.0
    for h in range(1, 13):
        start = cusps[h]
        end = cusps[h % 12 + 1]
        if start < end:
            if start <= lon < end:
                return h
        else:
            if lon >= start or lon < end:
                return h
    return 12


def calculate_kp_significators(
    planet_longitudes: dict[str, float],
    cusps: dict[int, float],
) -> dict[str, Any]:
    """
    Compute 4-Fold KP Significators (ABCD Hierarchy):
    - Level A: Houses occupied by planet's Star Lord
    - Level B: House occupied by planet itself
    - Level C: Houses owned by planet's Star Lord
    - Level D: Houses owned by planet itself
    """
    # 1. Coordinate info for all 9 planets
    planet_coords: dict[str, dict[str, Any]] = {}
    planet_bhavas: dict[str, int] = {}
    for p in PLANETS:
        lon = planet_longitudes.get(p, 0.0)
        coord = get_kp_coordinate(lon)
        planet_coords[p] = coord
        planet_bhavas[p] = find_placidus_bhava(lon, cusps)

    # 2. Cusp info & house ownership
    cusp_coords: dict[int, dict[str, Any]] = {}
    houses_owned: dict[str, list[int]] = {p: [] for p in PLANETS}
    for h in range(1, 13):
        c_lon = cusps[h]
        c_coord = get_kp_coordinate(c_lon)
        cusp_coords[h] = c_coord
        ruler = c_coord["sign_lord"]
        if ruler in houses_owned:
            houses_owned[ruler].append(h)

    # 3. 4-Fold significators for every planet
    planet_significators: dict[str, dict[str, Any]] = {}
    for p in PLANETS:
        star_lord = planet_coords[p]["star_lord"]
        occ_house = planet_bhavas[p]
        star_occ_house = planet_bhavas.get(star_lord, occ_house)

        level_a = [star_occ_house]
        level_b = [occ_house]
        level_c = sorted(houses_owned.get(star_lord, []))
        level_d = sorted(houses_owned.get(p, []))

        all_signified = sorted(set(level_a + level_b + level_c + level_d))

        planet_significators[p] = {
            "planet": p,
            "planet_hi": PLANET_NAMES_HI[p],
            "bhava": occ_house,
            "star_lord": star_lord,
            "star_lord_hi": PLANET_NAMES_HI[star_lord],
            "sub_lord": planet_coords[p]["sub_lord"],
            "sub_lord_hi": PLANET_NAMES_HI[planet_coords[p]["sub_lord"]],
            "level_a": level_a,
            "level_b": level_b,
            "level_c": level_c,
            "level_d": level_d,
            "all_signified_houses": all_signified,
        }

    # 4. Significators mapped by house (1..12)
    house_significators: dict[int, dict[str, list[str]]] = {}
    for h in range(1, 13):
        house_significators[h] = {
            "level_a": [p for p in PLANETS if h in planet_significators[p]["level_a"]],
            "level_b": [p for p in PLANETS if h in planet_significators[p]["level_b"]],
            "level_c": [p for p in PLANETS if h in planet_significators[p]["level_c"]],
            "level_d": [p for p in PLANETS if h in planet_significators[p]["level_d"]],
        }

    return {
        "planet_coords": planet_coords,
        "planet_bhavas": planet_bhavas,
        "cusp_coords": cusp_coords,
        "houses_owned": houses_owned,
        "planet_significators": planet_significators,
        "house_significators": house_significators,
    }


def calculate_ruling_planets(
    query_datetime: datetime,
    latitude: float,
    longitude: float,
) -> dict[str, Any]:
    """
    Calculate live Ruling Planets (RP - तात्कालिक शासक ग्रह) at query time using
    Swiss Ephemeris KP New (VP291) with Meeus fallback and birthplace local sunrise Vaar:
    1. Lagna Sign Lord, Lagna Star Lord, Lagna Sub-Lord
    2. Moon Sign Lord, Moon Star Lord, Moon Sub-Lord
    3. Day Lord (सूर्योदय आधारित वार स्वामी)
    """
    query_utc = query_datetime.astimezone(timezone.utc)
    ephem = compute_kp_ephemeris(query_utc, latitude, longitude)

    # 1. Query Lagna (Placidus Cusp 1 under KP New VP291 / fallback)
    lagna_kp = ephem["cusps"][1]
    lagna_coord = get_kp_coordinate(lagna_kp)

    # 2. Query Moon (KP New VP291 / fallback)
    moon_kp = ephem["planet_longitudes"]["Moon"]
    moon_coord = get_kp_coordinate(moon_kp)

    # 3. Birthplace local sunrise-based Weekday Lord (Vaar)
    # Python weekday: 0 = Monday, ..., 6 = Sunday
    solar = compute_local_sunrise_sunset(query_utc, latitude, longitude)
    day_idx = solar["vedic_weekday"]
    vaar_basis = solar["vaar_basis"]
    sunrise_utc = solar["sunrise_utc"].isoformat() if solar["sunrise_utc"] else None
    sunset_utc = solar["sunset_utc"].isoformat() if solar["sunset_utc"] else None
    day_lord = WEEKDAY_LORDS[day_idx]

    # Combine distinct Ruling Planets ordered by strength:
    # Lagna Star Lord > Moon Star Lord > Lagna Sign Lord > Moon Sign Lord > Day Lord > Sub-Lords
    ruling_order = [
        lagna_coord["star_lord"],
        moon_coord["star_lord"],
        lagna_coord["sign_lord"],
        moon_coord["sign_lord"],
        day_lord,
        lagna_coord["sub_lord"],
        moon_coord["sub_lord"],
    ]
    distinct_rps = []
    for rp in ruling_order:
        if rp not in distinct_rps:
            distinct_rps.append(rp)

    return {
        "query_datetime": query_datetime.isoformat(),
        "ephemeris_engine": ephem["engine"],
        "ayanamsa_mode": ephem["ayanamsa_mode"],
        "vaar_basis": vaar_basis,
        "sunrise_utc": sunrise_utc,
        "sunset_utc": sunset_utc,
        "weekday_lord": day_lord,
        "weekday_name_hi": WEEKDAY_NAMES_HI[day_lord],
        "lagna": {
            "longitude": lagna_coord["longitude"],
            "degree_formatted": lagna_coord["degree_formatted"],
            "sign_name_hi": lagna_coord["sign_name_hi"],
            "sign_lord": lagna_coord["sign_lord"],
            "sign_lord_hi": lagna_coord["sign_lord_hi"],
            "star_lord": lagna_coord["star_lord"],
            "star_lord_hi": lagna_coord["star_lord_hi"],
            "sub_lord": lagna_coord["sub_lord"],
            "sub_lord_hi": lagna_coord["sub_lord_hi"],
        },
        "moon": {
            "longitude": moon_coord["longitude"],
            "degree_formatted": moon_coord["degree_formatted"],
            "sign_name_hi": moon_coord["sign_name_hi"],
            "sign_lord": moon_coord["sign_lord"],
            "sign_lord_hi": moon_coord["sign_lord_hi"],
            "star_lord": moon_coord["star_lord"],
            "star_lord_hi": moon_coord["star_lord_hi"],
            "sub_lord": moon_coord["sub_lord"],
            "sub_lord_hi": moon_coord["sub_lord_hi"],
        },
        "ruling_planets_list": distinct_rps,
        "ruling_planets_hi": [PLANET_NAMES_HI[p] for p in distinct_rps],
    }


def evaluate_csl_promise(
    cusp_coords: dict[int, dict[str, Any]],
    planet_significators: dict[str, dict[str, Any]],
    event_goal: str,
) -> dict[str, Any]:
    """
    Evaluate Cuspal Sub-Lord (CSL) Promise for the requested event goal:
    Check primary Cusp Sub-Lord's Star Lord significations.
    """
    rule = KP_EVENT_RULES.get(event_goal, KP_EVENT_RULES["job_career"])
    primary_cusps = rule["primary_cusps"]
    supportive = rule["supportive_houses"]
    obstruction = rule["obstruction_houses"]

    # Evaluate the primary CSL
    evaluations = []
    overall_support_score = 0
    overall_obstruct_score = 0

    for cusp_num in primary_cusps:
        csl = cusp_coords[cusp_num]["sub_lord"]
        csl_star = planet_significators[csl]["star_lord"]
        csl_star_houses = planet_significators[csl_star]["all_signified_houses"]

        sup_matches = [h for h in csl_star_houses if h in supportive]
        obs_matches = [h for h in csl_star_houses if h in obstruction]

        support_score = len(sup_matches) * 2
        obstruct_score = len(obs_matches) * 2

        evaluations.append({
            "cusp": cusp_num,
            "cuspal_sub_lord": csl,
            "csl_hi": PLANET_NAMES_HI[csl],
            "csl_star_lord": csl_star,
            "csl_star_lord_hi": PLANET_NAMES_HI[csl_star],
            "signified_houses": csl_star_houses,
            "supportive_connected": sup_matches,
            "obstruction_connected": obs_matches,
        })
        overall_support_score += support_score
        overall_obstruct_score += obstruct_score

    # Determine Verdict
    if overall_support_score >= 4 and overall_obstruct_score <= 1:
        verdict_code = "PROMISED_STRONG"
        verdict_hi = "हाँ — प्रबल योग (Promised — Strong Signification)"
        verdict_en = "Promised — Strong Signification"
        summary_hi = (
            f"केपी नियमानुसार भाव {primary_cusps[0]} का उप-नक्षत्र स्वामी ({PLANET_NAMES_HI[evaluations[0]['cuspal_sub_lord']]}) "
            f"अपने नक्षत्र स्वामी ({PLANET_NAMES_HI[evaluations[0]['csl_star_lord']]}) के माध्यम से शुभ भाव "
            f"({', '.join(str(h) for h in supportive)}) को पूर्ण बल दे रहा है। कार्य की सिद्धि निश्चित है।"
        )
    elif overall_support_score > 0 and overall_support_score >= overall_obstruct_score:
        verdict_code = "PROMISED_DELAY"
        verdict_hi = "विलंब / शर्त के साथ योग (Promised with Delay / Effort)"
        verdict_en = "Promised with Delay / Effort"
        summary_hi = (
            f"भाव {primary_cusps[0]} का उप-नक्षत्र स्वामी शुभ भावों के साथ-साथ बाधा भावों "
            f"({', '.join(str(h) for h in evaluations[0]['obstruction_connected']) or 'मिश्रित प्रभाव'}) "
            f"से भी जुड़ा है। कुछ अतिरिक्त प्रयास व उपाय के पश्चात सफलता प्राप्त होगी।"
        )
    else:
        verdict_code = "DENIED_WEAK"
        verdict_hi = "अस्वीकृत / अभी अनुकूल नहीं (Denied / Weak Signification)"
        verdict_en = "Denied / Currently Unfavorable"
        summary_hi = (
            f"भाव {primary_cusps[0]} का उप-नक्षत्र स्वामी प्राथमिक रूप से बाधा भावों "
            f"({', '.join(str(h) for h in obstruction)}) को सक्रिय कर रहा है। वर्तमान समय में धैर्य और लाल किताब उपाय अनिवार्य हैं।"
        )

    return {
        "event_goal": event_goal,
        "title_hi": rule["title_hi"],
        "primary_cusps": primary_cusps,
        "supportive_houses": supportive,
        "obstruction_houses": obstruction,
        "verdict_code": verdict_code,
        "verdict_hi": verdict_hi,
        "verdict_en": verdict_en,
        "summary_hi": summary_hi,
        "evaluations": evaluations,
        "default_upay": rule["default_upay"],
    }


def get_5_level_dasha_chain(
    birth_datetime: datetime,
    moon_longitude: float,
    target_instant: datetime,
) -> dict[str, Any]:
    """
    Determine the exact 5-level Vimshottari Dasha chain active at target_instant:
    Mahadasha -> Antardasha -> Pratyantardasha -> Sukshma -> Prana
    """
    birth_utc = birth_datetime.astimezone(timezone.utc)
    target_utc = target_instant.astimezone(timezone.utc)

    nak_idx = min(26, int(moon_longitude // (800.0 / 60.0)))
    elapsed_deg = moon_longitude - nak_idx * (800.0 / 60.0)
    rem_frac = 1.0 - (elapsed_deg / (800.0 / 60.0))
    b_lord = VIMSHOTTARI_ORDER[nak_idx % 9]
    b_balance_yrs = VIMSHOTTARI_YEARS[b_lord] * rem_frac
    b_elapsed_yrs = VIMSHOTTARI_YEARS[b_lord] - b_balance_yrs
    cycle_start = birth_utc - timedelta(days=b_elapsed_yrs * 365.25)

    # 1. Mahadasha
    curr_start = cycle_start
    m_lord, m_start, m_dur = b_lord, cycle_start, float(VIMSHOTTARI_YEARS[b_lord])
    for off in range(9):
        l = VIMSHOTTARI_ORDER[(nak_idx % 9 + off) % 9]
        dur = float(VIMSHOTTARI_YEARS[l])
        end = curr_start + timedelta(days=dur * 365.25)
        if curr_start <= target_utc < end:
            m_lord, m_start, m_dur = l, curr_start, dur
            break
        curr_start = end

    # 2. Antardasha
    curr_start = m_start
    a_first = VIMSHOTTARI_ORDER.index(m_lord)
    a_lord, a_start, a_dur = m_lord, m_start, m_dur * VIMSHOTTARI_YEARS[m_lord] / 120.0
    for off in range(9):
        l = VIMSHOTTARI_ORDER[(a_first + off) % 9]
        dur = m_dur * VIMSHOTTARI_YEARS[l] / 120.0
        end = curr_start + timedelta(days=dur * 365.25)
        if curr_start <= target_utc < end:
            a_lord, a_start, a_dur = l, curr_start, dur
            break
        curr_start = end

    # 3. Pratyantardasha
    curr_start = a_start
    p_first = VIMSHOTTARI_ORDER.index(a_lord)
    p_lord, p_start, p_dur = a_lord, a_start, a_dur * VIMSHOTTARI_YEARS[a_lord] / 120.0
    for off in range(9):
        l = VIMSHOTTARI_ORDER[(p_first + off) % 9]
        dur = a_dur * VIMSHOTTARI_YEARS[l] / 120.0
        end = curr_start + timedelta(days=dur * 365.25)
        if curr_start <= target_utc < end:
            p_lord, p_start, p_dur = l, curr_start, dur
            break
        curr_start = end

    # 4. Sukshma Dasha
    curr_start = p_start
    s_first = VIMSHOTTARI_ORDER.index(p_lord)
    s_lord, s_start, s_dur = p_lord, p_start, p_dur * VIMSHOTTARI_YEARS[p_lord] / 120.0
    for off in range(9):
        l = VIMSHOTTARI_ORDER[(s_first + off) % 9]
        dur = p_dur * VIMSHOTTARI_YEARS[l] / 120.0
        end = curr_start + timedelta(days=dur * 365.25)
        if curr_start <= target_utc < end:
            s_lord, s_start, s_dur = l, curr_start, dur
            break
        curr_start = end

    # 5. Prana Dasha
    curr_start = s_start
    pr_first = VIMSHOTTARI_ORDER.index(s_lord)
    pr_lord, pr_start, pr_end = s_lord, s_start, s_start + timedelta(days=s_dur * VIMSHOTTARI_YEARS[s_lord] / 120.0 * 365.25)
    for off in range(9):
        l = VIMSHOTTARI_ORDER[(pr_first + off) % 9]
        dur = s_dur * VIMSHOTTARI_YEARS[l] / 120.0
        end = curr_start + timedelta(days=dur * 365.25)
        if curr_start <= target_utc < end:
            pr_lord, pr_start, pr_end = l, curr_start, end
            break
        curr_start = end

    chain_hi = (
        f"{PLANET_NAMES_HI[m_lord]} (महा) → {PLANET_NAMES_HI[a_lord]} (अंतर) → "
        f"{PLANET_NAMES_HI[p_lord]} (प्रत्यंतर) → {PLANET_NAMES_HI[s_lord]} (सूक्ष्म) → "
        f"{PLANET_NAMES_HI[pr_lord]} (प्राण)"
    )

    return {
        "mahadasha": m_lord,
        "antardasha": a_lord,
        "pratyantardasha": p_lord,
        "sukshma_dasha": s_lord,
        "prana_dasha": pr_lord,
        "mahadasha_hi": PLANET_NAMES_HI[m_lord],
        "antardasha_hi": PLANET_NAMES_HI[a_lord],
        "pratyantardasha_hi": PLANET_NAMES_HI[p_lord],
        "sukshma_dasha_hi": PLANET_NAMES_HI[s_lord],
        "prana_dasha_hi": PLANET_NAMES_HI[pr_lord],
        "prana_start": pr_start.isoformat(),
        "prana_end": pr_end.isoformat(),
        "chain_hi": chain_hi,
    }


def _nadi_timing_to_exact_dates(
    nadi_timing: dict[str, Any],
    birth_datetime: datetime,
    moon_longitude: float,
    ruling_planets: list[str],
    event_goal: str,
) -> list[dict[str, Any]]:
    """
    Convert primary KP-Nadi 5-10 Year DBA + 3-Point Transit windows into 3 actionable
    `exact_dates` windows without relying on arbitrary hardcoded date offsets.
    """
    windows = list(nadi_timing.get("windows") or [])
    triggers = RITUAL_TRIGGERS_BY_GOAL.get(event_goal, RITUAL_TRIGGERS_BY_GOAL["job_career"])
    birth_utc = birth_datetime.astimezone(timezone.utc)
    formatted: list[dict[str, Any]] = []

    for i, w in enumerate(windows[:3]):
        start_d = date.fromisoformat(w["start_date"])
        end_d = date.fromisoformat(w["end_date"])
        span_days = max(0, (end_d - start_d).days)
        mid_dt = datetime.combine(start_d + timedelta(days=span_days // 2), time(12, 0), tzinfo=timezone.utc)
        dasha_chain = get_5_level_dasha_chain(birth_utc, moon_longitude, mid_dt)
        dba_lords = [w["md"], w["ad"], w["pd"]]
        rp_matches = [lp for lp in dba_lords if lp in ruling_planets]
        confs = w.get("slow_planet_confirmations") or []
        if confs:
            conf_summary = " · ".join(
                f"{c['transit_planet_hi']} ({', '.join(c['reasons'])})"
                for c in confs[:2]
            )
            transit_trigger = f"3-Point गोचर पुष्टि: {conf_summary}"
        else:
            transit_trigger = f"KP-Nadi DBA सक्रियता: {w['dba_label_hi']} ({w['dba_score']}%)"

        formatted.append({
            "target_date": w["start_date"],
            "end_date": w["end_date"],
            "target_window": f"{start_d.strftime('%d %b %Y')} से {end_d.strftime('%d %b %Y')} ({w['dba_label_hi']})",
            "exact_hour_window": f"{dasha_chain['prana_start'][11:16]} - {dasha_chain['prana_end'][11:16]} UTC",
            "confidence_percent": max(25, min(98, round(w["dba_score"]))),
            "dba_score": w["dba_score"],
            "passed_dba_threshold": w.get("passed_dba_threshold", True),
            "priority_tier": w.get("priority_tier", "CONFIRMED_DBA"),
            "transit_confirmed": w.get("transit_confirmed", False),
            "retrograde_delay_alert": w.get("retrograde_delay_alert", False),
            "slow_planet_confirmations": confs,
            "dasha_chain": dasha_chain,
            "matching_ruling_planets": [PLANET_NAMES_HI[lp] for lp in rp_matches] or [PLANET_NAMES_HI[w["md"]]],
            "transit_trigger_hi": transit_trigger,
            "remedy_unlock_hi": triggers[i % len(triggers)],
            "timing_source": "kp_nadi",
        })

    if formatted and len(formatted) < 3:
        base_win = formatted[0]
        base_start = date.fromisoformat(base_win["target_date"])
        base_end = date.fromisoformat(base_win["end_date"])
        total_days = max(6, (base_end - base_start).days)
        while len(formatted) < 3:
            slot_idx = len(formatted)
            slot_day = base_start + timedelta(days=(total_days * slot_idx) // 3)
            slot_dt = datetime.combine(slot_day, time(12, 0), tzinfo=timezone.utc)
            d_chain = get_5_level_dasha_chain(birth_utc, moon_longitude, slot_dt)
            formatted.append({
                **base_win,
                "target_date": slot_day.isoformat(),
                "target_window": f"{slot_day.strftime('%d %b %Y')} ({d_chain['sukshma_dasha']} सूक्ष्म/प्राण काल)",
                "exact_hour_window": f"{d_chain['prana_start'][11:16]} - {d_chain['prana_end'][11:16]} UTC",
                "dasha_chain": d_chain,
                "remedy_unlock_hi": triggers[slot_idx % len(triggers)],
            })

    return formatted[:3]


def pinpoint_kp_event_dates(
    birth_datetime: datetime,
    moon_longitude: float,
    query_datetime: datetime,
    planet_significators: dict[str, dict[str, Any]],
    ruling_planets: list[str],
    event_goal: str,
) -> list[dict[str, Any]]:
    """
    [DEPRECATED — Legacy 18-month Prana Dasha scanner]
    Retained for backward compatibility when called standalone without KP-Nadi context.
    Primary event timing now flows from `kp_nadi_engine.scan_dba_and_transit_windows`.
    Uses progressive Dasha agreement scoring (without hardcoded +45/+60 day fallbacks).
    """
    rule = KP_EVENT_RULES.get(event_goal, KP_EVENT_RULES["job_career"])
    supportive = set(rule["supportive_houses"])

    # Rank planets by supportive signification score
    planet_scores: dict[str, int] = {}
    for p in PLANETS:
        sig = planet_significators[p]["all_signified_houses"]
        score = sum(3 if h in supportive else 0 for h in sig)
        if p in ruling_planets:
            score += 4
        planet_scores[p] = score

    # Scan 18 months ahead in steps of 3 days
    windows: list[dict[str, Any]] = []
    relaxed_candidates: list[tuple[int, int, datetime, dict[str, Any], list[str]]] = []
    step_days = 3
    total_steps = 180

    curr = query_datetime
    seen_dates: set[str] = set()
    triggers = RITUAL_TRIGGERS_BY_GOAL.get(event_goal, RITUAL_TRIGGERS_BY_GOAL["job_career"])

    for _ in range(total_steps):
        curr += timedelta(days=step_days)
        dasha_chain = get_5_level_dasha_chain(birth_datetime, moon_longitude, curr)
        m = dasha_chain["mahadasha"]
        a = dasha_chain["antardasha"]
        p = dasha_chain["pratyantardasha"]
        s = dasha_chain["sukshma_dasha"]
        pr = dasha_chain["prana_dasha"]

        chain_lords = [m, a, p, s, pr]
        sup_count = sum(1 for lord in chain_lords if planet_scores.get(lord, 0) >= 3)
        rp_matches = [lord for lord in chain_lords if lord in ruling_planets]

        if sup_count >= 3 and len(rp_matches) >= 2:
            target_date_str = curr.strftime("%Y-%m-%d")
            if target_date_str not in seen_dates:
                seen_dates.add(target_date_str)
                transit_trigger = f"गोचर सूर्य व चंद्र का शुभ उप-स्वामी नक्षत्र संपर्क ({PLANET_NAMES_HI[pr]} प्राण काल)"
                trig_text = triggers[min(len(windows), len(triggers) - 1)]
                windows.append({
                    "target_date": target_date_str,
                    "target_window": f"{curr.strftime('%d %b %Y')} ({dasha_chain['prana_start'][:10]} से {dasha_chain['prana_end'][:10]})",
                    "exact_hour_window": f"{dasha_chain['prana_start'][11:16]} - {dasha_chain['prana_end'][11:16]} UTC",
                    "confidence_percent": min(95, 65 + sup_count * 5 + len(rp_matches) * 5),
                    "dasha_chain": dasha_chain,
                    "matching_ruling_planets": [PLANET_NAMES_HI[lp] for lp in rp_matches],
                    "transit_trigger_hi": transit_trigger,
                    "remedy_unlock_hi": trig_text,
                    "timing_source": "legacy_prana_deprecated",
                })
                if len(windows) >= 3:
                    break
        else:
            relaxed_candidates.append((sup_count, len(rp_matches), curr, dasha_chain, rp_matches))

    # Deterministic Dasha-alignment fill (no hardcoded +45/+60 day jump)
    if len(windows) < 3 and relaxed_candidates:
        relaxed_candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
        for sup_count, _, cand_dt, d_chain, rp_matches in relaxed_candidates:
            date_str = cand_dt.strftime("%Y-%m-%d")
            # Keep distinct dates spaced at least 14 days apart
            if date_str in seen_dates or any(abs((cand_dt.date() - date.fromisoformat(s)).days) < 14 for s in seen_dates):
                continue
            seen_dates.add(date_str)
            idx = len(windows)
            windows.append({
                "target_date": date_str,
                "target_window": f"{cand_dt.strftime('%d %b %Y')} ({d_chain['prana_start'][:10]} से {d_chain['prana_end'][:10]})",
                "exact_hour_window": f"{d_chain['prana_start'][11:16]} - {d_chain['prana_end'][11:16]} UTC",
                "confidence_percent": max(45, min(78, 45 + sup_count * 6)),
                "dasha_chain": d_chain,
                "matching_ruling_planets": [PLANET_NAMES_HI[lp] for lp in rp_matches] or [PLANET_NAMES_HI[d_chain["mahadasha"]]],
                "transit_trigger_hi": f"दशा अनुक्रम संकेत ({PLANET_NAMES_HI[d_chain['pratyantardasha']]})",
                "remedy_unlock_hi": triggers[idx % len(triggers)],
                "timing_source": "legacy_prana_deprecated",
            })
            if len(windows) >= 3:
                break

    return windows[:3]


def build_kp_analysis(
    birth_datetime: datetime,
    latitude: float,
    longitude: float,
    target_date: date | None = None,
    *,
    cuspal_shift: bool = True,
    horizon_years: int = 7,
    orb_deg: float = 4.0,
) -> dict[str, Any]:
    """
    Build complete KP Astrology Analysis:
    - KP Ayanamsha & Sidereal Positions (Swiss Ephemeris KP New / Meeus fallback)
    - 12 Placidus Cusps (Degree, Sign, Star, Sub, Sub-Sub)
    - 4-Fold ABCD Significators & 3-Step KP-Nadi Script Matrix
    - Live Ruling Planets (RP)
    - Cuspal Sub-Lord (CSL) Promise, Hit Theory, Weighted Scoring & 5-10 yr DBA + 3-Point Transit
    """
    birth_utc = birth_datetime.astimezone(timezone.utc)
    ephem = compute_kp_ephemeris(birth_utc, latitude, longitude)
    kp_ayan = ephem["kp_ayanamsha"]
    planet_longitudes = ephem["planet_longitudes"]
    cusps_kp = ephem["cusps"]
    retro_map = ephem["retrograde"]
    speed_map = ephem["speeds"]

    # 3. 4-Fold Significators
    sig_data = calculate_kp_significators(planet_longitudes, cusps_kp)

    # 4. Ruling Planets at current query time
    now_utc = datetime.now(timezone.utc)
    ruling_planets = calculate_ruling_planets(now_utc, latitude, longitude)

    # 5. CSL Promises for standard events
    csl_promises: dict[str, Any] = {}
    for goal in KP_EVENT_RULES:
        csl_promises[goal] = evaluate_csl_promise(
            sig_data["cusp_coords"],
            sig_data["planet_significators"],
            goal,
        )

    # 5b. Full 5-Layer KP-Nadi + Hit Theory + DBA + 3-Point Transit Confirmation
    moon_lon = planet_longitudes["Moon"]
    query_dt = datetime.combine(target_date, time(12, 0), tzinfo=timezone.utc) if target_date else now_utc
    nadi_analysis = build_kp_nadi_report(
        birth_utc,
        latitude,
        longitude,
        query_datetime=query_dt,
        cuspal_shift=cuspal_shift,
        horizon_years=horizon_years,
        orb_deg=orb_deg,
    )
    nadi_scripts = nadi_analysis["significator_matrix"]["scripts"]

    # 6. Format cusps table for UI
    cusps_table = []
    for h in range(1, 13):
        coord = sig_data["cusp_coords"][h]
        occ_planets = [p for p in PLANETS if sig_data["planet_bhavas"][p] == h]
        cusps_table.append({
            "house": h,
            "house_label": f"भाव {h} (Cusp {h})",
            "longitude": coord["longitude"],
            "degree_formatted": coord["degree_formatted"],
            "sign_name_hi": coord["sign_name_hi"],
            "sign_lord": coord["sign_lord"],
            "sign_lord_hi": coord["sign_lord_hi"],
            "star_lord": coord["star_lord"],
            "star_lord_hi": coord["star_lord_hi"],
            "sub_lord": coord["sub_lord"],
            "sub_lord_hi": coord["sub_lord_hi"],
            "sub_sub_lord": coord["sub_sub_lord"],
            "sub_sub_lord_hi": coord["sub_sub_lord_hi"],
            "occupant_planets": occ_planets,
            "occupant_planets_hi": [PLANET_NAMES_HI[p] for p in occ_planets],
            "significator_planets_level_a": [PLANET_NAMES_HI[p] for p in sig_data["house_significators"][h]["level_a"]],
            "significator_planets_level_b": [PLANET_NAMES_HI[p] for p in sig_data["house_significators"][h]["level_b"]],
            "significator_planets_level_c": [PLANET_NAMES_HI[p] for p in sig_data["house_significators"][h]["level_c"]],
            "significator_planets_level_d": [PLANET_NAMES_HI[p] for p in sig_data["house_significators"][h]["level_d"]],
        })

    # 7. Format planets table for UI (enriched with retrograde + 3-step Nadi script)
    planets_table = []
    for p in PLANETS:
        coord = sig_data["planet_coords"][p]
        sig = sig_data["planet_significators"][p]
        nadi_sc = nadi_scripts[p]
        planets_table.append({
            "planet": p,
            "planet_hi": PLANET_NAMES_HI[p],
            "bhava": nadi_sc["bhava_info"]["effective_bhava"],
            "geometric_bhava": nadi_sc["bhava_info"]["geometric_bhava"],
            "cuspal_shifted": nadi_sc["bhava_info"]["cuspal_shifted"],
            "distance_to_next_cusp": nadi_sc["bhava_info"]["distance_to_next_cusp"],
            "is_retrograde": retro_map[p],
            "speed_degrees_per_day": speed_map[p],
            "is_untenanted": nadi_sc["is_untenanted"],
            "longitude": coord["longitude"],
            "degree_formatted": coord["degree_formatted"],
            "sign_name_hi": coord["sign_name_hi"],
            "sign_lord": coord["sign_lord"],
            "sign_lord_hi": coord["sign_lord_hi"],
            "star_lord": coord["star_lord"],
            "star_lord_hi": coord["star_lord_hi"],
            "sub_lord": coord["sub_lord"],
            "sub_lord_hi": coord["sub_lord_hi"],
            "sub_sub_lord": coord["sub_sub_lord"],
            "sub_sub_lord_hi": coord["sub_sub_lord_hi"],
            "level_a_houses": sig["level_a"],
            "level_b_houses": sig["level_b"],
            "level_c_houses": sig["level_c"],
            "level_d_houses": sig["level_d"],
            "all_signified_houses": nadi_sc["combined_houses"],
            "nadi_script": {
                "planet_houses": nadi_sc["planet_level"]["houses"],
                "nl_lord": nadi_sc["nl_level"]["lord"],
                "nl_houses": nadi_sc["nl_level"]["houses"],
                "sl_lord": nadi_sc["sl_level"]["lord"],
                "sl_houses": nadi_sc["sl_level"]["houses"],
                "node_inheritance": nadi_sc["node_inheritance"],
            },
        })

    # 8. Primary timing per goal from KP-Nadi 5-10 yr DBA + 3-Point Transit engine
    exact_dates_by_goal: dict[str, list[dict[str, Any]]] = {}
    for goal in KP_EVENT_RULES:
        nadi_ev = nadi_analysis["events"].get(goal)
        if nadi_ev and nadi_ev.get("timing", {}).get("windows"):
            exact_dates_by_goal[goal] = _nadi_timing_to_exact_dates(
                nadi_ev["timing"],
                birth_utc,
                moon_lon,
                ruling_planets["ruling_planets_list"],
                goal,
            )
        else:
            exact_dates_by_goal[goal] = pinpoint_kp_event_dates(
                birth_datetime=birth_utc,
                moon_longitude=moon_lon,
                query_datetime=query_dt,
                planet_significators=sig_data["planet_significators"],
                ruling_planets=ruling_planets["ruling_planets_list"],
                event_goal=goal,
            )

    return {
        "kp_ayanamsha": round(kp_ayan, 6),
        "kp_ayanamsha_formatted": f"{int(kp_ayan)}° {int((kp_ayan*60)%60):02d}' {int((kp_ayan*3600)%60):02d}\"",
        "ephemeris_engine": ephem["engine"],
        "ayanamsa_mode": ephem["ayanamsa_mode"],
        "cusps_table": cusps_table,
        "planets_table": planets_table,
        "ruling_planets": ruling_planets,
        "csl_promises": csl_promises,
        "exact_dates_by_goal": exact_dates_by_goal,
        "nadi_analysis": nadi_analysis,
        "system_notice": {
            "hi": "केपी-नाड़ी ज्योतिष (KP-Nadi): Placidus Cusps, 249 Sub-Lord, Hit Theory व 5-10 वर्षीय DBA + गोचर प्रणाली।",
            "en": "KP-Nadi Astrology with Placidus Cusps, 249 Sub-Lords, Hit Theory, Weighted DBA & Transit Confirmation.",
        },
    }


def predict_kp_event(
    kp_analysis: dict[str, Any],
    event_goal: str,
    birth_datetime: datetime,
    query_datetime: datetime | None = None,
    latitude: float = 28.6139,
    longitude: float = 77.2090,
) -> dict[str, Any]:
    """
    Produce exact KP Event Prediction combining KP-Nadi DBA + 3-Point Transit windows
    as the primary timing source, alongside Cuspal Sub-Lord Promise and Ruling Planets.
    """
    query_dt = (query_datetime or datetime.now(timezone.utc)).astimezone(timezone.utc)
    birth_utc = birth_datetime.astimezone(timezone.utc)
    csl_promise = kp_analysis.get("csl_promises", {}).get(
        event_goal,
        KP_EVENT_RULES.get(event_goal, KP_EVENT_RULES["job_career"])
    )
    if not isinstance(csl_promise, dict) or "verdict_hi" not in csl_promise:
        csl_promise = evaluate_csl_promise(
            {c["house"]: c for c in kp_analysis["cusps_table"]},
            {p["planet"]: p for p in kp_analysis["planets_table"]},
            event_goal,
        )

    moon_lon = next(
        p["longitude"] for p in kp_analysis["planets_table"] if p["planet"] == "Moon"
    )
    ruling_planets_list = kp_analysis["ruling_planets"]["ruling_planets_list"]

    # Primary Timing Source: KP-Nadi 5-10 Yr DBA + 3-Point Transit Windows
    nadi_analysis = kp_analysis.get("nadi_analysis")
    nadi_event = (nadi_analysis or {}).get("events", {}).get(event_goal)
    nadi_timing: dict[str, Any] | None = None
    nadi_promise: dict[str, Any] | None = None

    if nadi_analysis and nadi_event:
        nadi_promise = nadi_event.get("promise")
        analysis_q_iso = nadi_analysis.get("query_datetime") or nadi_event.get("timing", {}).get("query_datetime")
        reuse_cached = False
        if analysis_q_iso:
            try:
                cached_q = datetime.fromisoformat(analysis_q_iso)
                reuse_cached = abs((query_dt - cached_q).total_seconds()) <= 86400
            except ValueError:
                reuse_cached = False
        if reuse_cached and nadi_event.get("timing", {}).get("windows"):
            nadi_timing = nadi_event["timing"]
        else:
            raw_cusps = nadi_analysis.get("ephemeris", {}).get("cusps")
            matrix = nadi_analysis.get("significator_matrix")
            retro_map = nadi_analysis.get("ephemeris", {}).get("retrograde")
            if raw_cusps and matrix:
                cusps_int = {int(k): float(v) for k, v in raw_cusps.items()}
                nadi_timing = scan_dba_and_transit_windows(
                    birth_utc,
                    moon_lon,
                    query_dt,
                    cusps_int,
                    matrix,
                    nadi_event,
                    retrograde_map=retro_map,
                )

    if nadi_timing is None:
        fresh_nadi = build_kp_nadi_report(birth_utc, latitude, longitude, query_datetime=query_dt)
        fresh_ev = fresh_nadi["events"].get(event_goal, fresh_nadi["events"]["job_career"])
        nadi_timing = fresh_ev["timing"]
        nadi_promise = fresh_ev["promise"]

    exact_dates = _nadi_timing_to_exact_dates(
        nadi_timing,
        birth_utc,
        moon_lon,
        ruling_planets_list,
        event_goal,
    )

    return {
        "event_goal": event_goal,
        "csl_promise": csl_promise,
        "ruling_planets": kp_analysis["ruling_planets"],
        "timing_source": "kp_nadi",
        "nadi_promise": nadi_promise,
        "nadi_timing": nadi_timing,
        "retrograde_delay_alert": bool(
            (nadi_promise or {}).get("retrograde_delay_alert", False)
            or (nadi_timing or {}).get("retrograde_delay_alert", False)
        ),
        "exact_dates": exact_dates,
    }



# ---------------------------------------------------------------------------
# PROFESSIONAL KARYA POORTI 7-PILLAR REMEDIES & WINDOW TRIGGERS
# ---------------------------------------------------------------------------

RITUAL_TRIGGERS_BY_GOAL: dict[str, list[str]] = {
    "job_career": [
        "प्राण-काल कार्यसिद्धि ट्रिगर #1 (सर्वोत्तम काल): प्रातः सूर्योदय के समय तांबे के लोटे से सूर्यदेव को रोली-अक्षत मिश्रित जल अर्पित करें और कार्यस्थल पर वरिष्ठों का सम्मान कर महत्वपूर्ण निर्णय लें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #2 (सहायक काल): इस शुभ अवधि में किसी जरूरतमंद को गेहूं या तांबे का सिक्का स्वैच्छिक दान दें तथा सहकर्मियों के प्रति वाणी में पूर्ण विनम्रता रखें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #3 (बाधा-निवारक काल): कार्यसिद्धि के लिए संध्या समय पीपल के नीचे तिल के तेल का दीपक प्रज्वलित करें और शनिवार को काले तिल बहते जल में प्रवाहित करें।",
    ],
    "business_startup": [
        "प्राण-काल कार्यसिद्धि ट्रिगर #1 (सर्वोत्तम काल): इस कालखंड के आरंभ में व्यापारिक स्थल पर कपूर जलाएं और पक्षियों को साबुत हरी मूंग की दाल डालकर नए अनुबंध/साझेदारी पर हस्ताक्षर करें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #2 (सहायक काल): गौशाला में गाय को हरा चारा खिलाएं और उत्तर दिशा (कुबेर स्थान) में 5 हरी इलायची व चांदी का चौकोर सिक्का स्थापित करें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #3 (बाधा-निवारक काल): बुधवार को छोटी कन्याओं को हरी चूड़ियां या फल भेंट करें और व्यापार में किसी से भी अस्पष्ट या असत्य वादा न करें।",
    ],
    "marriage": [
        "प्राण-काल कार्यसिद्धि ट्रिगर #1 (सर्वोत्तम काल): शुक्रवार प्रातः गंगाजल से स्नान कर चांदी का चौकोर टुकड़ा अपने पास रखें और सफेद गाय को मीठी रोटी खिलाकर रिश्ते की बात आगे बढ़ाएं।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #2 (सहायक काल): किसी देवी मंदिर में सफेद मिठाई, खीर व इत्र अर्पित करें तथा कन्याओं को मिश्री बांटकर शुभ विवाह वार्ता का निर्णय लें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #3 (बाधा-निवारक काल): संध्याकाल में शिवलिंग पर कच्चा दूध व जल चढ़ाकर 'ॐ नमः शिवाय' जपें; दांपत्य व संबंधों में कटुता का पूर्ण परित्याग करें।",
    ],
    "child_birth": [
        "प्राण-काल कार्यसिद्धि ट्रिगर #1 (सर्वोत्तम काल): इस अवधि में दोरंगे काले-सफेद कुत्ते को सरसों का तेल लगी मीठी रोटी खिलाएं और केसर का तिलक नाभि व माथे पर लगाएं।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #2 (सहायक काल): गुरुवार को चने की दाल व पीले फल मंदिर में अर्पित करें और संतान गोपाल मंत्र (ॐ श्रीं ह्रीं क्लीं ग्लौं देवकीसुत गोविन्द...) का 11 बार पाठ करें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #3 (बाधा-निवारक काल): बरगद के वृक्ष पर दूध व जल अर्पित करें और बड़े-बुजुर्गों का चरण स्पर्श कर संतान प्राप्ति का शुभाशीर्वाद लें।",
    ],
    "house_property": [
        "प्राण-काल कार्यसिद्धि ट्रिगर #1 (सर्वोत्तम काल): मंगलवार दोपहर बहते जल में रेवड़ी या बताशे प्रवाहित करें और भूमि पर थोड़ा कच्चा दूध छिड़ककर रजिस्ट्री/बयाना का कार्य करें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #2 (सहायक काल): हनुमान जी को चमेली के तेल का सिंदूर और गुड़-चना अर्पित करें तथा घर के दक्षिण-पश्चिम कोने को सदैव स्वच्छ रखें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #3 (बाधा-निवारक काल): शनिवार को किसी मजदूर या लोहार को लोहे का बर्तन अथवा तवा दान करें ताकि कागजी व कानूनी रुकावटें समाप्त हों।",
    ],
    "vehicle": [
        "प्राण-काल कार्यसिद्धि ट्रिगर #1 (सर्वोत्तम काल): शुक्रवार को सफेद गाय को हरा चारा व रोटी खिलाएं और वाहन डिलीवरी के समय चांदी का सिक्का व मोरपंख वाहन में स्थापित करें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #2 (सहायक काल): मंदिर में सुगंधित सफेद पुष्प व इत्र अर्पित करें और वाहन के अंदर कभी काले रंग का वस्त्र न बिछाएं।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #3 (बाधा-निवारक काल): शनिवार को 4 जटा वाले सूखे नारियल बहते जल में प्रवाहित करें ताकि दुर्घटना व तकनीकी खराबी से पूर्ण रक्षा हो।",
    ],
    "wealth_debt": [
        "प्राण-काल कार्यसिद्धि ट्रिगर #1 (सर्वोत्तम काल): गुरुवार को पीले चने की दाल व गुड़ मंदिर में दान करें और केसर का तिलक माथे पर लगाकर धन संबंधी महत्वपूर्ण निर्णय लें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #2 (सहायक काल): संध्या समय तिजोरी के समीप घी का दीपक जलाकर कनकधारा स्तोत्र का पाठ करें; गोधूलि वेला में किसी को नकद ऋण न दें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #3 (बाधा-निवारक काल): शनिवार को पीपल के नीचे सरसों के तेल का चौमुखा दीपक रखें और 8वें व 12वें भाव के व्यय/ऋण मुक्ति की प्रार्थना करें।",
    ],
    "foreign_travel": [
        "प्राण-काल कार्यसिद्धि ट्रिगर #1 (सर्वोत्तम काल): 4 सूखे नारियल बहते जल में प्रवाहित करें और पक्षियों को ज्वार या बाजरा डालकर वीज़ा व विदेश यात्रा की अर्जी दें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #2 (सहायक काल): चांदी के बर्तन में रखा जल ग्रहण करें और भैरव मंदिर में सरसों के तेल का दीपदान कर सुगम प्रवास का संकल्प लें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #3 (बाधा-निवारक काल): शनिवार को उड़द की दाल का स्वैच्छिक दान करें और किसी भी अनैतिक या फर्जी दस्तावेज से पूरी तरह बचें।",
    ],
    "health_recovery": [
        "प्राण-काल कार्यसिद्धि ट्रिगर #1 (सर्वोत्तम काल): प्रातःकाल तांबे के पात्र में रखा जल 11 बार महामृत्युंजय मंत्र जपकर ग्रहण करें और उगते सूर्य को अर्घ्य दें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #2 (सहायक काल): सोमवार को शिवलिंग पर कच्चा दूध व बिल्वपत्र अर्पित करें और रोगी को किसी अस्पताल में मुफ्त जल-सेवा कराएं।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #3 (बाधा-निवारक काल): शनिवार को सात प्रकार के अनाज (सप्तधान्य) का दान करें और रात्रि में देर से भारी भोजन का त्याग करें।",
    ],
    "education": [
        "प्राण-काल कार्यसिद्धि ट्रिगर #1 (सर्वोत्तम काल): बुधवार प्रातः हरी मूंग व विद्या सामग्री (पेन/पुस्तक) जरूरतमंद छात्र को भेंट कर अध्ययन शुरू करें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #2 (सहायक काल): गुरुवार को केसर या हल्दी का तिलक माथे पर लगाएं और गुरु मंत्र का 11 बार पाठ करें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #3 (बाधा-निवारक काल): एकाग्रता बढ़ाने हेतु अध्ययन मेज को पूर्व या उत्तर दिशा में रखें और रात्रि में देर तक स्क्रीन से बचें।",
    ],
}

PROFESSIONAL_KARYA_POORTI_PRESCRIPTIONS: dict[str, dict[str, Any]] = {
    "job_career": {
        "primary_43_day_upay": "तांबे के लोटे में रोली व अक्षत मिलाकर 43 दिन तक नित्य प्रातः सूर्योदय के समय उगते सूर्य को अर्घ्य दें (जल किसी पौधे में गिरे)। साथ ही रविवार से आरंभ कर किसी जरूरतमंद को तांबे का सिक्का अथवा गेहूं का स्वैच्छिक दान दें।",
        "procedure_hi": "नित्य प्रातः 43 दिन बिना नागा सूर्योदय से 1 घंटे के भीतर पूर्व दिशा मुख करके करें। शुद्ध तांबे के पात्र का ही उपयोग करें।",
        "strict_parhez_list": [
            "शराब, मांस और पराए धन के लालच से पूर्ण दूरी रखें।",
            "शनिवार के दिन अधीनस्थ कर्मचारियों, सेवकों या सफाई कर्मियों से कटु वचन न बोलें और उन्हें प्रताड़ित न करें।",
            "कार्यस्थल पर झूठी गवाही, गबन अथवा दूसरों के श्रेय को हड़पने से बचें।",
        ],
        "obstacle_neutralizer_hi": "पंचम, अष्टम व द्वादश भाव की रुकावटों (नौकरी में अस्थिरता/षड्यंत्र) को शांत करने हेतु शनिवार को काले तिल बहते जल में प्रवाहित करें अथवा सरसों के तेल का छायापात्र दान करें।",
        "auspicious_direction_hi": "उत्तर-पूर्व (ईशान कोण) एवं पूर्व दिशा",
        "auspicious_metal_hi": "तांबा (Copper) व सोना/पीतल (Gold/Brass)",
        "auspicious_color_hi": "केसरिया, पीला व हल्का नारंगी (गहरे नीले व काले रंग से बचें)",
        "sankalp_muhurat_hi": "रविवार अथवा गुरुवार, सूर्योदय की प्रथम होरा में ४३-दिवसीय संकल्प लें।",
        "mantra_japa_hi": "ॐ घृणि सूर्याय नमः (नित्य 108 जप) अथवा आदित्य हृदय स्तोत्र पाठ।",
    },
    "business_startup": {
        "primary_43_day_upay": "साबुत हरी मूंग की दाल और कांसे का एक गोल सिक्का 43 दिन तक प्रतिदिन पक्षियों को डालें। व्यापारिक स्थल के उत्तर (कुबेर) कोण में गंगाजल में कपूर डालकर रखें।",
        "procedure_hi": "बुधवार प्रातः 43 दिन नियमित रूप से उत्तर दिशा की ओर मुख करके व्यापारिक वृद्धि का संकल्प लें।",
        "strict_parhez_list": [
            "साझेदारों, ग्राहकों और आपूर्तिकर्ताओं से किसी भी प्रकार का छल अथवा झूठा वादा न करें।",
            "बहन, बेटी अथवा बुआ का अनादर न करें; बुधवार को उन्हें मिष्ठान्न या उपहार दें।",
            "व्यापारिक स्थल पर टूटे-फूटे इलेक्ट्रॉनिक उपकरण अथवा जंग लगा लोहा जमा न होने दें।",
        ],
        "obstacle_neutralizer_hi": "अष्टम व द्वादश भाव की अप्रत्याशित हानि व रुकावट से बचाव हेतु मंगलवार को बताशे बहते जल में प्रवाहित करें।",
        "auspicious_direction_hi": "उत्तर दिशा (North — कुबेर व बुध का स्थान)",
        "auspicious_metal_hi": "कांस्य (Bronze) व चांदी (Silver)",
        "auspicious_color_hi": "हरा (Green), हल्का पीला व श्वेत",
        "sankalp_muhurat_hi": "शुक्ल पक्ष के बुधवार अथवा शुक्रवार को व्यापारिक मुहूर्त में संकल्प करें।",
        "mantra_japa_hi": "ॐ बुं बुधाय नमः (108 जप) अथवा श्री सूक्त का पाठ।",
    },
    "marriage": {
        "primary_43_day_upay": "चांदी का एक ठोस चौकोर टुकड़ा (बिना जोड़ का) सदैव अपनी जेब या पर्स में रखें। 43 दिन तक शुक्रवार के दिन किसी धर्मस्थान में सफेद मिठाई, खीर अथवा इत्र का स्वैच्छिक दान करें।",
        "procedure_hi": "शुक्रवार प्रातः स्नान के पश्चात चांदी के टुकड़े को गंगाजल व कच्चे दूध से पवित्र कर सदैव अपने पास धारण करें।",
        "strict_parhez_list": [
            "जीवनसाथी, कन्या अथवा ससुराल पक्ष का कभी भूलकर भी अपमान न करें।",
            "शुक्रवार के दिन खट्टी चीजों का सेवन न करें।",
            "चरित्र की शुचिता बनाए रखें और अनैतिक संबंधों व पर-स्त्री/पर-पुरुष आकर्षण से पूर्ण दूरी रखें।",
        ],
        "obstacle_neutralizer_hi": "छठे व दसवें भाव की रुकावटों (विवाह वार्ता टूटने/मनमुटाव) को शांत करने हेतु शुक्रवार को 7 छोटी कन्याओं को मिश्री व फल वितरित करें।",
        "auspicious_direction_hi": "दक्षिण-पूर्व (आग्नेय कोण) व उत्तर-पश्चिम (वायव्य कोण)",
        "auspicious_metal_hi": "चांदी (Silver) व स्फटिक (Quartz)",
        "auspicious_color_hi": "श्वेत (White), हल्का गुलाबी व क्रीम (काले व कत्थई रंग से बचें)",
        "sankalp_muhurat_hi": "शुक्ल पक्ष का शुक्रवार, शुक्र की होरा में संकल्प प्रारंभ करें।",
        "mantra_japa_hi": "ॐ शुं शुक्राय नमः (नित्य 108 जप) अथवा ॐ नमः शिवाय।",
    },
    "child_birth": {
        "primary_43_day_upay": "काले-सफेद दोरंगे कुत्ते को 43 दिन तक लगातार सरसों का तेल लगी मीठी रोटी अथवा दूध-ब्रेड खिलाएं। साथ ही 43 दिन तक शुद्ध केसर का तिलक नाभि, जीभ व माथे पर लगाएं।",
        "procedure_hi": "प्रतिदिन दोपहर अथवा संध्या पूर्व कुत्ते को रोटी खिलाएं; कुत्ता स्वयं आकर खाए तो अत्यंत शुभ व शीघ्र फलदायी है।",
        "strict_parhez_list": [
            "गुरु, संत, पिता व परिवार के वृद्धजनों का कभी निरादर न करें।",
            "घर में या गली के पालतू कुत्ते को कभी कष्ट न दें और न ही डंडे से मारें।",
            "पीपल अथवा बरगद का वृक्ष न काटें और न ही उनका अनादर करें।",
        ],
        "obstacle_neutralizer_hi": "प्रथम, चतुर्थ व दशम भाव की बाधक ऊर्जा दूर करने हेतु 43 दिन तक बरगद के वृक्ष पर कच्चा दूध व जल अर्पित करें।",
        "auspicious_direction_hi": "उत्तर-पूर्व (ईशान कोण)",
        "auspicious_metal_hi": "सोना (Gold) व पीतल (Brass)",
        "auspicious_color_hi": "पीला (Yellow), केसरिया व सुनहरी",
        "sankalp_muhurat_hi": "गुरुवार प्रातः गुरु की होरा में दंपत्ति मिलकर संकल्प लें।",
        "mantra_japa_hi": "ॐ श्रीं ह्रीं क्लीं ग्लौं देवकीसुत गोविन्द वासुदेव जगत्पते। देहि मे तनयं कृष्ण त्वामहं शरणं गतः॥ (108 जप)",
    },
    "house_property": {
        "primary_43_day_upay": "मंगलवार के दिन रेवड़ी अथवा बताशे बहते जल में प्रवाहित करें। 43 दिन तक नित्य भूमि पर थोड़ा कच्चा दूध व जल छिड़कें और हनुमान चालीसा का 3 बार पाठ करें।",
        "procedure_hi": "मंगलवार दोपहर के समय बहते साफ जल में रेवड़ी प्रवाहित करें और घर के नैऋत्य (दक्षिण-पश्चिम) कोने को स्वच्छ रखें।",
        "strict_parhez_list": [
            "घर की दक्षिण या पश्चिम दिशा में कभी कबाड़, जंग लगा लोहा या गंदगी न रहने दें।",
            "भाइयों अथवा साझेदारों से भूमि/मकान संबंधी बात में कटुता या धोखाधड़ी न करें।",
            "शराब व तामसिक भोजन से पूर्ण परहेज रखें।",
        ],
        "obstacle_neutralizer_hi": "तृतीय व अष्टम भाव की रुकावटों (कागजी अड़चनें/ऋण बाधा) के निवारण हेतु शनिवार को लोहे का तवा या चिमटा जरूरतमंद को दान करें।",
        "auspicious_direction_hi": "दक्षिण (South) व पश्चिम (West)",
        "auspicious_metal_hi": "तांबा (Copper) व अष्टधातु",
        "auspicious_color_hi": "लाल (Red), सिंदूरी व भूरा",
        "sankalp_muhurat_hi": "मंगलवार प्रातः अथवा शनिवार, मंगल की होरा में संकल्प करें।",
        "mantra_japa_hi": "ॐ धरणीगर्भसंभूतं विद्युत्कान्तिसमप्रभम्। कुमारं शक्तिहस्तं च मङ्गलं प्रणमाम्यहम्॥ (108 जप)",
    },
    "vehicle": {
        "primary_43_day_upay": "सफेद गाय को 43 दिन तक नित्य हरा चारा अथवा गेहूं के आटे का पेड़ा बनाकर खिलाएं। वाहन में सदैव चांदी का एक छोटा सिक्का अथवा मोरपंख स्थापित रखें।",
        "procedure_hi": "प्रातः स्नान के बाद गाय को दोनों हाथों से प्रणाम कर चारा खिलाएं।",
        "strict_parhez_list": [
            "वाहन के भीतर कभी काले या गहरे नीले रंग का वस्त्र न बिछाएं।",
            "तेज गति, उतावलेपन अथवा अनियंत्रित ड्राइविंग से पूर्ण परहेज रखें।",
            "वाहन में कभी अशुद्ध वस्तुएं, मदिरा या कचरा न रखें।",
        ],
        "obstacle_neutralizer_hi": "दुर्घटना व अचानक तकनीकी टूट-फूट से बचाव हेतु शनिवार को 4 जटा वाले सूखे नारियल बहते पानी में प्रवाहित करें।",
        "auspicious_direction_hi": "उत्तर-पश्चिम (वायव्य कोण)",
        "auspicious_metal_hi": "चांदी (Silver) व एल्युमीनियम/स्टील",
        "auspicious_color_hi": "सफेद (White), सिल्वर व हल्का आसमानी नीला",
        "sankalp_muhurat_hi": "शुक्ल पक्ष का शुक्रवार, दोपहर 12 बजे से पूर्व संकल्प लें।",
        "mantra_japa_hi": "ॐ शुं शुक्राय नमः अथवा ॐ हनुमते नमः।",
    },
    "wealth_debt": {
        "primary_43_day_upay": "43 दिन तक नित्य शुद्ध केसर का तिलक अपनी नाभि और माथे पर लगाएं। गुरुवार को पीले चने की दाल व गुड़ मंदिर में दान करें और श्री सूक्त का पाठ करें।",
        "procedure_hi": "प्रतिदिन प्रातः स्नान के उपरांत चांदी की कटोरी में थोड़ा केसर व गंगाजल मिलाकर तिलक लगाएं।",
        "strict_parhez_list": [
            "संध्या काल (गोधूलि वेला) में किसी को भी नकद ऋण न दें और न ही झाड़ू लगाएं।",
            "घर की तिजोरी या धन स्थान पर कभी फटे पर्स, अनावश्यक पर्चियां अथवा फालतू बिल न रखें।",
            "गुरुवार को बाल या नाखून काटने से पूर्ण परहेज रखें।",
        ],
        "obstacle_neutralizer_hi": "द्वादश भाव के व्यय व अष्टम के कर्ज निवारण हेतु 43 दिन तक कौवों व कुत्तों को भोजन दें तथा शनिवार को पीपल के नीचे दीपक जलाएं।",
        "auspicious_direction_hi": "उत्तर (North) — धन कुबेर कोण",
        "auspicious_metal_hi": "सोना (Gold), पीतल (Brass) व चांदी (Silver)",
        "auspicious_color_hi": "पीला (Yellow), सुनहरा व हरा (काले रंग से बचें)",
        "sankalp_muhurat_hi": "शुक्ल पक्ष का गुरुवार, प्रातःकाल गुरु की होरा में संकल्प करें।",
        "mantra_japa_hi": "ॐ श्रीं ह्रीं क्लीं त्रिभुवन महालक्ष्म्यै अस्मांक दारिद्र्य नाशय प्रचुर धन देहि देहि क्लीं ह्रीं श्रीं ॐ॥ (108 जप)",
    },
    "foreign_travel": {
        "primary_43_day_upay": "पानी वाले 4 सूखे नारियल बहते जल में 43 दिन के भीतर 4 बार प्रवाहित करें। पक्षियों को नित्य प्रातः ज्वार या बाजरा डालें और भैरव मंदिर में सरसों के तेल का दीपक जलाएं।",
        "procedure_hi": "बुधवार अथवा शनिवार की संध्या को स्वच्छ बहते जल में नारियल प्रवाहित करें।",
        "strict_parhez_list": [
            "विदेशी संपर्कों या वीज़ा प्रक्रिया में किसी भी प्रकार का जाली दस्तावेज प्रयोग न करें।",
            "नशा व मदिरा से पूर्ण दूरी रखें।",
            "ससुराल पक्ष से बिजली के उपकरण मुफ्त में न लें।",
        ],
        "obstacle_neutralizer_hi": "चतुर्थ भाव (स्वदेश मोह) व एकादश के विघ्न दूर करने हेतु शनिवार को उड़द की दाल का स्वैच्छिक दान करें।",
        "auspicious_direction_hi": "उत्तर-पश्चिम (वायव्य कोण) व दक्षिण-पश्चिम",
        "auspicious_metal_hi": "चांदी (Silver) व सीसा (Lead)",
        "auspicious_color_hi": "धूम्र (Smoky grey), नीला व सफेद",
        "sankalp_muhurat_hi": "बुधवार अथवा शनिवार, चंद्र अथवा राहु काल को छोड़कर।",
        "mantra_japa_hi": "ॐ भ्रां भ्रीं भ्रौं सः राहवे नमः (108 जप)।",
    },
    "health_recovery": {
        "primary_43_day_upay": "तांबे के बर्तन में रात भर रखा जल प्रातःकाल खाली पेट ग्रहण करें। 43 दिन तक लगातार तांबे का एक छोटा सिक्का अथवा गुड़ बहते जल में प्रवाहित करें और महामृत्युंजय मंत्र का पाठ करें।",
        "procedure_hi": "नित्य प्रातः सूर्योदय के समय पूर्व मुख होकर 11 बार महामृत्युंजय मंत्र जपते हुए जल ग्रहण करें।",
        "strict_parhez_list": [
            "रात्रि में देर से भारी या बासी भोजन न करें।",
            "क्रोध व मानसिक तनाव से बचें; तामसिक भोजन (मांस, मदिरा) का पूर्ण त्याग करें।",
            "दवाइयों का कभी अनादर न करें; समय पर सेवन करें।",
        ],
        "obstacle_neutralizer_hi": "षष्ठ व अष्टम भाव के असाध्य रोग निवारण हेतु शनिवार को सात प्रकार के अनाज (सप्तधान्य) का दान करें।",
        "auspicious_direction_hi": "पूर्व (East) व उत्तर-पूर्व (ईशान कोण)",
        "auspicious_metal_hi": "तांबा (Copper) व स्वर्ण (Gold)",
        "auspicious_color_hi": "नारंगी (Orange), केसरिया व श्वेत",
        "sankalp_muhurat_hi": "शुक्ल पक्ष का सोमवार अथवा रविवार, प्रातः सूर्योदय काल में संकल्प करें।",
        "mantra_japa_hi": "ॐ त्र्यम्बकं यजामहे सुगन्धिं पुष्टिवर्धनम्। उर्वारुकमिव बन्धनान्मृत्योर्मुक्षीय मामृतात्॥ (108 जप)",
    },
    "education": {
        "primary_43_day_upay": "43 दिन तक प्रतिदिन अध्ययन से पूर्व नाभि व माथे पर शुद्ध केसर या हल्दी का छोटा तिलक लगाएं तथा बुधवार को पक्षियों को हरी मूंग की दाल डालें।",
        "procedure_hi": "प्रातः स्नान के पश्चात पूर्व या उत्तर दिशा की ओर मुख करके विद्या व एकाग्रता का संकल्प लें।",
        "strict_parhez_list": [
            "पुस्तकों, गुरुजनों और शिक्षा सामग्री का कभी अनादर न करें।",
            "अध्ययन कक्ष में टूटे पेन, अव्यवस्था या कबाड़ न जमा होने दें।",
            "तामसिक आहार व अति रात्रि जागरण से बचें।",
        ],
        "obstacle_neutralizer_hi": "षष्ठ, अष्टम व द्वादश भाव की एकाग्रता बाधा दूर करने हेतु गुरुवार को जरूरतमंद विद्यार्थी को पुस्तकें या स्टेशनरी दान करें।",
        "auspicious_direction_hi": "उत्तर-पूर्व (ईशान कोण) व पूर्व दिशा",
        "auspicious_metal_hi": "सोना (Gold), पीतल व कांस्य (Bronze)",
        "auspicious_color_hi": "पीला (Yellow) व हल्का हरा",
        "sankalp_muhurat_hi": "शुक्ल पक्ष का बुधवार अथवा गुरुवार, प्रातः काल में संकल्प लें।",
        "mantra_japa_hi": "ॐ ऐं सरस्वत्यै नमः अथवा ॐ बुं बुधाय नमः (108 जप)।",
    },
}


def build_professional_karya_poorti_prescription(
    goal_key: str,
    csl_promise: dict[str, Any],
    karya_siddhi_goal: dict[str, Any],
    active_dasha: dict[str, Any] | None = None,
    cusps_table: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    Build a comprehensive, 7-pillar professional Karya Poorti prescription
    combining authentic 43-day Lal Kitab remedies, strict parhez, active Dasha lord
    pacification, KP Cuspal Sub-Lord harmonization, obstacle neutralization,
    and auspicious timing/direction guidance.
    """
    base = PROFESSIONAL_KARYA_POORTI_PRESCRIPTIONS.get(
        goal_key,
        PROFESSIONAL_KARYA_POORTI_PRESCRIPTIONS["job_career"],
    )

    # 1. Dynamic Dasha Lord harmonization
    maha_lord = "Rahu"
    antar_lord = "Jupiter"
    if active_dasha:
        maha = active_dasha.get("mahadasha", {})
        antar = active_dasha.get("antardasha", {})
        maha_lord = maha.get("lord", maha_lord)
        antar_lord = antar.get("lord", antar_lord)

    maha_hi = PLANET_NAMES_HI.get(maha_lord, maha_lord)
    antar_hi = PLANET_NAMES_HI.get(antar_lord, antar_lord)
    dasha_remedy_hi = (
        f"वर्तमान महादशा स्वामी {maha_hi} व अंतर्दशा स्वामी {antar_hi} हैं। "
        f"कार्यसिद्धि की गति तेज करने के लिए {maha_hi} की शांति हेतु संबंधित दान करें तथा "
        f"{antar_hi} के बीज मंत्र का नित्य 1 माला जप कर शुभ ऊर्जा को जागृत रखें।"
    )

    # 2. Dynamic KP Cuspal Sub-Lord (CSL) harmonization
    evaluations = csl_promise.get("evaluations", [])
    if evaluations:
        csl_info = evaluations[0]
        csl_planet = csl_info.get("cuspal_sub_lord") or csl_info.get("csl") or "Jupiter"
        csl_star = csl_info.get("csl_star_lord") or csl_info.get("nl_lord") or "Sun"
        csl_bhav = csl_info.get("cusp", 1)
        csl_planet_hi = csl_info.get("csl_hi") or PLANET_NAMES_HI.get(csl_planet, csl_planet)
        csl_star_hi = csl_info.get("csl_star_lord_hi") or PLANET_NAMES_HI.get(csl_star, csl_star)
        csl_harmonization_hi = (
            f"लक्षित भाव {csl_bhav} का उप-नक्षत्र स्वामी (CSL) {csl_planet_hi} है और इसका नक्षत्र स्वामी {csl_star_hi} है। "
            f"इस भाव संधि को फलदायी बनाने के लिए {csl_planet_hi} से संबंधित धातु ({base['auspicious_metal_hi']}) "
            f"व शुभ रंग ({base['auspicious_color_hi']}) का उपयोग महत्वपूर्ण कार्यों में अनिवार्य रूप से करें।"
        )
    else:
        csl_harmonization_hi = (
            f"लक्षित भाव के उप-स्वामी (CSL) की अनुकूलता हेतु संबंधित शुभ धातु ({base['auspicious_metal_hi']}) "
            f"व रंग ({base['auspicious_color_hi']}) का उपयोग करें।"
        )

    return {
        "goal_key": goal_key,
        "title_hi": csl_promise.get("title_hi", goal_key),
        "primary_43_day_upay": base["primary_43_day_upay"],
        "procedure_hi": base["procedure_hi"],
        "strict_parhez_list": base["strict_parhez_list"],
        "dasha_remedy_hi": dasha_remedy_hi,
        "csl_harmonization_hi": csl_harmonization_hi,
        "obstacle_neutralizer_hi": base["obstacle_neutralizer_hi"],
        "auspicious_direction_hi": base["auspicious_direction_hi"],
        "auspicious_metal_hi": base["auspicious_metal_hi"],
        "auspicious_color_hi": base["auspicious_color_hi"],
        "sankalp_muhurat_hi": base["sankalp_muhurat_hi"],
        "mantra_japa_hi": base["mantra_japa_hi"],
        "daily_rule_hi": "सभी लाल किताब उपाय दिन के समय (सूर्योदय से सूर्यास्त के बीच) ही करें। 43 दिन में कोई नागा न हो; यदि नागा हो जाए तो पुनः नए सिरे से आरंभ करें।",
    }


def harmonize_kp_and_event_prediction(
    goal_key: str,
    csl_promise: dict[str, Any],
    karya_siddhi_goal: dict[str, Any],
    kp_exact_dates: list[dict[str, Any]],
    active_dasha: dict[str, Any] | None = None,
    cusps_table: list[dict[str, Any]] | None = None,
    nadi_event: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Harmonize KP Cuspal Sub-Lord (CSL), KP-Nadi Hit Theory & DBA scores,
    Vedic Karya Siddhi Yogas, and Lal Kitab Varshphal into a unified verdict.
    """
    csl_code = csl_promise.get("verdict_code", "NEUTRAL")
    csl_score = 85.0 if csl_code in ("SUCCESS", "PROMISED_STRONG") else (58.0 if csl_code == "PROMISED_DELAY" else 35.0)
    if nadi_event:
        n_status = nadi_event.get("promise", {}).get("status")
        if n_status == "STRONG_PROMISE":
            csl_score = max(csl_score, 88.0)
        elif n_status == "DELAYED_STRUGGLE":
            csl_score = 60.0
        elif n_status == "DENIED":
            csl_score = min(csl_score, 28.0)

    yoga_score = float(karya_siddhi_goal.get("yoga_score", 50.0))

    # Harmonized composite score (50% KP-Nadi CSL Signification + 50% Vedic Karya Siddhi Yogas)
    unified_score = round(0.50 * csl_score + 0.50 * yoga_score, 1)

    title_hi = csl_promise.get("title_hi") or karya_siddhi_goal.get("title_hi") or goal_key

    if unified_score >= 70.0:
        verdict_code = "STRONG_SUCCESS"
        verdict_hi = "पूर्ण कार्यसिद्धि योग (Full Success Promised)"
        verdict_en = "Promised and Strong Success"
        verdict_class = "success-full"
        summary_hi = (
            f"केपी उप-स्वामी (CSL) और वैदिक कार्यसिद्धि योग दोनों एकमत होकर {title_hi} "
            f"की सफलता की पुष्टि करते हैं। अनुकूल दशा व गोचर में कार्य बिना बाधा सिद्ध होगा।"
        )
    elif unified_score >= 48.0:
        verdict_code = "EFFORT_AND_UPAY"
        verdict_hi = "प्रयास व ४३-दिन उपाय से सिद्धि (Success with Effort and Upay)"
        verdict_en = "Moderate Success with Effort and Upay"
        verdict_class = "success-moderate"
        trigger = karya_siddhi_goal.get("activation_trigger", "दशा-गोचर")
        summary_hi = (
            f"केपी व वैदिक दोनों गणनाओं में शुभ योगों के साथ-साथ कुछ विलंब/बाधा कारक मौजूद हैं। "
            f"{trigger} एवं ४३-दिवसीय लाल किताब उपाय करने पर कार्य सिद्ध होगा।"
        )
    else:
        verdict_code = "CHALLENGING_DELAY"
        verdict_hi = "बाधा व विलंब काल — पूर्व उपाय अनिवार्य (Challenging Delay — Upay Required)"
        verdict_en = "Challenging / Delay — Upay Required"
        verdict_class = "success-challenging"
        summary_hi = (
            f"केपी उप-स्वामी एवं वैदिक कार्येश दोनों पर विपरीत प्रभाव हैं। इस समय किसी बड़े जोखिम अथवा जल्दबाजी से बचें; "
            f"नीचे दिए गए अचूक लाल किताब उपाय व सख्त परहेज़ का पालन करें।"
        )

    targeted_remedy = karya_siddhi_goal.get("targeted_remedy", {})
    if not targeted_remedy or not targeted_remedy.get("upay_hi"):
        targeted_remedy = {
            "upay_hi": csl_promise.get("default_upay", "दैनिक प्रार्थना व अपने इष्टदेव का ध्यान करें।"),
            "parhez_hi": "कटु वाणी, क्रोध और अनैतिक आचरण से पूर्ण परहेज़ रखें।",
        }

    prescription = build_professional_karya_poorti_prescription(
        goal_key=goal_key,
        csl_promise=csl_promise,
        karya_siddhi_goal=karya_siddhi_goal,
        active_dasha=active_dasha,
        cusps_table=cusps_table,
    )
    targeted_remedy.update({
        "primary_43_day_upay": prescription["primary_43_day_upay"],
        "procedure_hi": prescription["procedure_hi"],
        "strict_parhez_list": prescription["strict_parhez_list"],
        "dasha_remedy_hi": prescription["dasha_remedy_hi"],
        "csl_harmonization_hi": prescription["csl_harmonization_hi"],
        "obstacle_neutralizer_hi": prescription["obstacle_neutralizer_hi"],
        "auspicious_direction_hi": prescription["auspicious_direction_hi"],
        "auspicious_metal_hi": prescription["auspicious_metal_hi"],
        "auspicious_color_hi": prescription["auspicious_color_hi"],
        "sankalp_muhurat_hi": prescription["sankalp_muhurat_hi"],
        "mantra_japa_hi": prescription["mantra_japa_hi"],
        "daily_rule_hi": prescription["daily_rule_hi"],
    })

    return {
        "goal_key": goal_key,
        "title_hi": title_hi,
        "unified_score": unified_score,
        "verdict_code": verdict_code,
        "verdict_hi": verdict_hi,
        "verdict_en": verdict_en,
        "verdict_class": verdict_class,
        "summary_hi": summary_hi,
        "kp_csl_evaluation": {
            "primary_cusps": csl_promise.get("primary_cusps", []),
            "verdict_hi": csl_promise.get("verdict_hi", ""),
            "summary_hi": csl_promise.get("summary_hi", ""),
            "supportive_houses": csl_promise.get("supportive_houses", []),
            "obstruction_houses": csl_promise.get("obstruction_houses", []),
            "evaluations": csl_promise.get("evaluations", []),
        },
        "vedic_karya_siddhi": {
            "yoga_score": yoga_score,
            "verdict_hi": karya_siddhi_goal.get("verdict_hi", ""),
            "formed_yogas": karya_siddhi_goal.get("formed_yogas", []),
            "blockers": karya_siddhi_goal.get("blockers", []),
            "activation_trigger": karya_siddhi_goal.get("activation_trigger", ""),
        },
        "targeted_remedy": targeted_remedy,
        "professional_prescription": prescription,
        "exact_dates": kp_exact_dates,
        "kp_nadi": nadi_event,
    }

