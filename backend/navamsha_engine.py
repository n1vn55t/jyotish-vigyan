"""
Pure-Python Navamsha (D9) and Divisional Chart Calculation Engine.
Zero native binary dependencies (pure Python math & standard library).
Strict Hindi formatting: हिंदी शब्द (English Term).
"""

from typing import Any

SIGN_NAMES_EN = [
    "Aries", "Taurus", "Gemini", "Cancer",
    "Leo", "Virgo", "Libra", "Scorpio",
    "Sagittarius", "Capricorn", "Aquarius", "Pisces"
]

SIGN_NAMES_HI = [
    "मेष", "वृषभ", "मिथुन", "कर्क",
    "सिंह", "कन्या", "तुला", "वृश्चिक",
    "धनु", "मकर", "कुंभ", "मीन"
]

SIGN_LORDS = [
    "Mars", "Venus", "Mercury", "Moon",
    "Sun", "Mercury", "Venus", "Mars",
    "Jupiter", "Saturn", "Saturn", "Jupiter"
]

PLANET_HI = {
    "Sun": "सूर्य",
    "Moon": "चंद्र",
    "Mars": "मंगल",
    "Mercury": "बुध",
    "Jupiter": "बृहस्पति",
    "Venus": "शुक्र",
    "Saturn": "शनि",
    "Rahu": "राहु",
    "Ketu": "केतु",
    "Ascendant": "लग्न"
}

# Pushkar Navamsha Padas (0-indexed pada 0-8)
PUSHKAR_NAVAMSHA_PADAS = {
    # Fire signs: 7th pada (index 6) and 9th pada (index 8)
    1: [6, 8], 5: [6, 8], 9: [6, 8],
    # Earth signs: 3rd pada (index 2) and 5th pada (index 4)
    2: [2, 4], 6: [2, 4], 10: [2, 4],
    # Air signs: 6th pada (index 5) and 8th pada (index 7)
    3: [5, 7], 7: [5, 7], 11: [5, 7],
    # Water signs: 1st pada (index 0) and 3rd pada (index 2)
    4: [0, 2], 8: [0, 2], 12: [0, 2]
}


def calculate_navamsha_sign(longitude: float) -> tuple[int, int, float]:
    """
    Given a sidereal longitude (0° - 360°), calculate:
    (navamsha_sign 1-12, pada_index 0-8, pada_degree 0°-3°20')
    """
    lon = longitude % 360.0
    sign = int(lon // 30.0) + 1  # 1 to 12
    deg_in_sign = lon % 30.0
    pada_length = 30.0 / 9.0  # 3°20' = 3.3333333333333335°
    pada_index = int(deg_in_sign // pada_length)
    if pada_index > 8:
        pada_index = 8
    pada_degree = deg_in_sign - (pada_index * pada_length)

    # Starting sign by Tattva (Element)
    if sign in [1, 5, 9]:  # Fire -> Mesha (1)
        base = 1
    elif sign in [2, 6, 10]:  # Earth -> Makara (10)
        base = 10
    elif sign in [3, 7, 11]:  # Air -> Tula (7)
        base = 7
    else:  # Water -> Karka (4)
        base = 4

    navamsha_sign = ((base - 1 + pada_index) % 12) + 1
    return navamsha_sign, pada_index, pada_degree


def is_pushkar_navamsha(longitude: float) -> bool:
    """Check if the given sidereal degree falls in a Pushkar Navamsha."""
    lon = longitude % 360.0
    natal_sign = int(lon // 30.0) + 1
    pada_length = 30.0 / 9.0
    pada_index = int((lon % 30.0) // pada_length)
    if pada_index > 8:
        pada_index = 8
    return pada_index in PUSHKAR_NAVAMSHA_PADAS.get(natal_sign, [])


def calculate_navamsha_chart(
    planetary_positions: dict[str, dict[str, Any]],
    ascendant_degree: float
) -> dict[str, Any]:
    """
    Compute full D9 Navamsha chart:
    - Navamsha Lagna
    - 9 planets' Navamsha sign, house, lord, Vargottama status, Pushkar Navamsha
    - House occupants in Navamsha
    """
    nav_lagna_sign, nav_lagna_pada, _ = calculate_navamsha_sign(ascendant_degree)

    planets_nav: dict[str, dict[str, Any]] = {}
    vargottama_planets: list[str] = []
    pushkar_planets: list[str] = []
    nav_house_occupants: dict[int, list[str]] = {h: [] for h in range(1, 13)}

    for planet, data in planetary_positions.items():
        lon = float(data.get("longitude", 0.0))
        natal_sign = int(data.get("sign", int(lon // 30.0) + 1))
        nav_sign, pada_idx, pada_deg = calculate_navamsha_sign(lon)

        # Navamsha house relative to Navamsha Lagna
        nav_house = ((nav_sign - nav_lagna_sign) % 12) + 1
        nav_house_occupants[nav_house].append(planet)

        is_vargottama = (natal_sign == nav_sign)
        is_pushkar = is_pushkar_navamsha(lon)

        if is_vargottama:
            vargottama_planets.append(planet)
        if is_pushkar:
            pushkar_planets.append(planet)

        sign_name_en = SIGN_NAMES_EN[nav_sign - 1]
        sign_name_hi = SIGN_NAMES_HI[nav_sign - 1]
        sign_lord = SIGN_LORDS[nav_sign - 1]

        planets_nav[planet] = {
            "planet": planet,
            "planet_hi": PLANET_HI.get(planet, planet),
            "navamsha_sign": nav_sign,
            "navamsha_sign_name": sign_name_en,
            "navamsha_sign_hi": sign_name_hi,
            "navamsha_house": nav_house,
            "navamsha_lord": sign_lord,
            "navamsha_lord_hi": PLANET_HI.get(sign_lord, sign_lord),
            "pada": pada_idx + 1,
            "is_vargottama": is_vargottama,
            "is_pushkar": is_pushkar,
            "significance_hi": (
                f"{PLANET_HI.get(planet, planet)} नवमांश में {sign_name_hi} राशि (भाव {nav_house}) "
                f"में स्थित है।"
                + (" यह ग्रह वर्गोत्तम (Vargottama) होकर उच्च आंतरिक आत्मिक शक्ति प्रदान करता है।" if is_vargottama else "")
                + (" यह ग्रह पुष्कर नवमांश (Pushkar Navamsha) में होने से अत्यंत शुभ व फलदायी है।" if is_pushkar else "")
            ),
            "significance_en": (
                f"{planet} is placed in {sign_name_en} (House {nav_house}) in D9 Navamsha."
                + (" This planet is Vargottama, gaining supreme core vitality." if is_vargottama else "")
                + (" This planet is in Pushkar Navamsha, granting highly auspicious grace." if is_pushkar else "")
            )
        }

    return {
        "navamsha_lagna_sign": nav_lagna_sign,
        "navamsha_lagna_name": SIGN_NAMES_EN[nav_lagna_sign - 1],
        "navamsha_lagna_hi": SIGN_NAMES_HI[nav_lagna_sign - 1],
        "navamsha_lagna_lord": SIGN_LORDS[nav_lagna_sign - 1],
        "navamsha_lagna_lord_hi": PLANET_HI.get(SIGN_LORDS[nav_lagna_sign - 1], SIGN_LORDS[nav_lagna_sign - 1]),
        "planets": planets_nav,
        "vargottama_planets": vargottama_planets,
        "pushkar_planets": pushkar_planets,
        "house_occupants": nav_house_occupants,
        "summary": {
            "hi": f"नवमांश लग्न: {SIGN_NAMES_HI[nav_lagna_sign - 1]} ({SIGN_NAMES_EN[nav_lagna_sign - 1]}) | वर्गोत्तम ग्रह: {', '.join([PLANET_HI.get(p, p) for p in vargottama_planets]) if vargottama_planets else 'कोई नहीं'} | पुष्कर नवमांश: {', '.join([PLANET_HI.get(p, p) for p in pushkar_planets]) if pushkar_planets else 'कोई नहीं'}",
            "en": f"Navamsha Ascendant: {SIGN_NAMES_EN[nav_lagna_sign - 1]} | Vargottama: {', '.join(vargottama_planets) if vargottama_planets else 'None'} | Pushkar Navamsha: {', '.join(pushkar_planets) if pushkar_planets else 'None'}"
        }
    }
