"""
Comprehensive Vedic Divisional Charts (Varga) Engine (D1 to D24)
Follows classical Brihat Parashara Hora Shastra (BPHS) standards.
Pure Python — zero native binary dependencies.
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

VARGA_DEFINITIONS = {
    "D1": {"name": "Rashi (Lagna)", "hi": "राशि (लग्न)", "purpose": "Physical body, vitality, overall life destiny"},
    "D2": {"name": "Hora", "hi": "होरा", "purpose": "Wealth, liquid assets, financial prosperity"},
    "D3": {"name": "Drekkana", "hi": "द्रेष्काण", "purpose": "Siblings, courage, motivation, energy"},
    "D4": {"name": "Chaturthamsha", "hi": "चतुर्थांश", "purpose": "Fixed assets, real estate, home, vehicles"},
    "D7": {"name": "Saptamsha", "hi": "सप्तांश", "purpose": "Children, progeny, creative descendants"},
    "D9": {"name": "Navamsha", "hi": "नवमांश", "purpose": "Spouse, marriage, inner strength, dharma"},
    "D10": {"name": "Dashamsha", "hi": "दशमांश", "purpose": "Career, profession, reputation, public status"},
    "D12": {"name": "Dwadashamsha", "hi": "द्वादशांश", "purpose": "Parents, ancestral lineage, heritage"},
    "D16": {"name": "Shodashamsha", "hi": "षोडशांश", "purpose": "Vehicles, conveyances, comforts, pleasures"},
    "D20": {"name": "Vimshamsha", "hi": "विंशांश", "purpose": "Spiritual inclination, upasana, religious devotion"},
    "D24": {"name": "Chaturvimshamsha", "hi": "चतुर्विंशांश (सिद्धांश)", "purpose": "Education, intellect, higher learning, knowledge"},
}


def get_varga_sign(longitude: float, varga_code: str) -> int:
    """Calculate the resulting sign (1-12) for a given sidereal longitude in a specific Varga."""
    lon = longitude % 360.0
    sign = int(lon // 30.0) + 1  # Natal sign 1 to 12
    deg_in_sign = lon % 30.0
    is_odd = (sign % 2 == 1)

    if varga_code == "D1":
        return sign

    elif varga_code == "D2":
        # Hora (15° each): Odd signs: 0-15° Sun (Leo - 5), 15-30° Moon (Cancer - 4)
        # Even signs: 0-15° Moon (Cancer - 4), 15-30° Sun (Leo - 5)
        first_half = deg_in_sign < 15.0
        if is_odd:
            return 5 if first_half else 4
        else:
            return 4 if first_half else 5

    elif varga_code == "D3":
        # Drekkana (10° each, 3 parts): 1st: same, 2nd: 5th, 3rd: 9th
        part = int(deg_in_sign // 10.0)
        part = min(2, max(0, part))
        offset = [0, 4, 8][part]
        return ((sign - 1 + offset) % 12) + 1

    elif varga_code == "D4":
        # Chaturthamsha (7°30' each, 4 parts): Kendras starting from the sign
        part = int(deg_in_sign // 7.5)
        part = min(3, max(0, part))
        return ((sign - 1 + part * 3) % 12) + 1

    elif varga_code == "D7":
        # Saptamsha (4°17'8.57" each, 7 parts):
        # Odd signs start from the sign itself, Even signs from 7th from sign
        span = 30.0 / 7.0
        part = int(deg_in_sign // span)
        part = min(6, max(0, part))
        base = sign if is_odd else ((sign - 1 + 6) % 12 + 1)
        return ((base - 1 + part) % 12) + 1

    elif varga_code == "D9":
        # Navamsha (3°20' each, 9 parts)
        span = 30.0 / 9.0
        part = int(deg_in_sign // span)
        part = min(8, max(0, part))
        if sign in [1, 5, 9]:      # Fire -> Mesha (1)
            base = 1
        elif sign in [2, 6, 10]:   # Earth -> Makara (10)
            base = 10
        elif sign in [3, 7, 11]:   # Air -> Tula (7)
            base = 7
        else:                      # Water -> Karka (4)
            base = 4
        return ((base - 1 + part) % 12) + 1

    elif varga_code == "D10":
        # Dashamsha (3° each, 10 parts):
        # Odd signs start from the sign itself, Even signs from 9th from sign
        span = 3.0
        part = int(deg_in_sign // span)
        part = min(9, max(0, part))
        base = sign if is_odd else ((sign - 1 + 8) % 12 + 1)
        return ((base - 1 + part) % 12) + 1

    elif varga_code == "D12":
        # Dwadashamsha (2°30' each, 12 parts): Starts from the sign itself
        span = 2.5
        part = int(deg_in_sign // span)
        part = min(11, max(0, part))
        return ((sign - 1 + part) % 12) + 1

    elif varga_code == "D16":
        # Shodashamsha (1°52'30" = 1.875°, 16 parts):
        # Movable signs start from Aries (1), Fixed from Leo (5), Dual from Sagittarius (9)
        span = 1.875
        part = int(deg_in_sign // span)
        part = min(15, max(0, part))
        if sign in [1, 4, 7, 10]:
            base = 1
        elif sign in [2, 5, 8, 11]:
            base = 5
        else:
            base = 9
        return ((base - 1 + part) % 12) + 1

    elif varga_code == "D20":
        # Vimshamsha (1°30' = 1.5°, 20 parts):
        # Movable start from Aries (1), Fixed from Sagittarius (9), Dual from Leo (5)
        span = 1.5
        part = int(deg_in_sign // span)
        part = min(19, max(0, part))
        if sign in [1, 4, 7, 10]:
            base = 1
        elif sign in [2, 5, 8, 11]:
            base = 9
        else:
            base = 5
        return ((base - 1 + part) % 12) + 1

    elif varga_code == "D24":
        # Chaturvimshamsha (1°15' = 1.25°, 24 parts):
        # Odd signs start from Leo (5), Even signs start from Cancer (4)
        span = 1.25
        part = int(deg_in_sign // span)
        part = min(23, max(0, part))
        base = 5 if is_odd else 4
        return ((base - 1 + part) % 12) + 1

    return sign


def calculate_divisional_chart(
    varga_code: str,
    planetary_positions: dict[str, dict[str, Any]],
    ascendant_degree: float
) -> dict[str, Any]:
    """Calculate a single complete divisional chart including lagna, planetary signs and houses."""
    varga_meta = VARGA_DEFINITIONS.get(varga_code, {"name": varga_code, "hi": varga_code, "purpose": ""})
    lagna_sign = get_varga_sign(ascendant_degree, varga_code)

    planets: dict[str, dict[str, Any]] = {}
    house_occupants: dict[int, list[str]] = {h: [] for h in range(1, 13)}

    for planet, data in planetary_positions.items():
        lon = float(data.get("longitude", 0.0))
        p_sign = get_varga_sign(lon, varga_code)
        # House relative to Varga Lagna
        house = ((p_sign - lagna_sign) % 12) + 1
        house_occupants[house].append(planet)

        planets[planet] = {
            "sign": p_sign,
            "sign_name": SIGN_NAMES_EN[p_sign - 1],
            "sign_hi": SIGN_NAMES_HI[p_sign - 1],
            "house": house,
            "longitude": round(lon, 4)
        }

    return {
        "varga": varga_code,
        "name": varga_meta["name"],
        "name_hi": varga_meta["hi"],
        "purpose": varga_meta["purpose"],
        "lagna_sign": lagna_sign,
        "lagna_name": SIGN_NAMES_EN[lagna_sign - 1],
        "lagna_hi": SIGN_NAMES_HI[lagna_sign - 1],
        "planets": planets,
        "house_occupants": house_occupants
    }


def calculate_all_divisional_charts(
    planetary_positions: dict[str, dict[str, Any]],
    ascendant_degree: float
) -> dict[str, Any]:
    """Calculate all standard Parashara Divisional Charts from D1 to D24."""
    charts: dict[str, Any] = {}
    for varga_code in VARGA_DEFINITIONS:
        charts[varga_code] = calculate_divisional_chart(
            varga_code, planetary_positions, ascendant_degree
        )
    return charts
