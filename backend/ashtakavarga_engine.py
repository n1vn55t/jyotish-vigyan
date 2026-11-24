"""
Pure-Python Ashtakavarga Calculation Engine (BPHS Canonical Rules).
Computes Bhinnashtakavarga (BAV for 7 planets) and Sarvashtakavarga (SAV, 337 total points).
Zero native binary dependencies (pure Python math & standard library).
Strict Hindi formatting: हिंदी शब्द (English Term).
"""

from typing import Any

PLANET_HI = {
    "Sun": "सूर्य",
    "Moon": "चंद्र",
    "Mars": "मंगल",
    "Mercury": "बुध",
    "Jupiter": "बृहस्पति",
    "Venus": "शुक्र",
    "Saturn": "शनि",
    "Ascendant": "लग्न"
}

# Classical Brihat Parashara Hora Shastra (BPHS) Benefic House Offsets (1-based from source)
ASHTAKAVARGA_RULES: dict[str, dict[str, list[int]]] = {
    "Sun": {
        "Sun": [1, 2, 4, 7, 8, 9, 10, 11],
        "Moon": [3, 6, 10, 11],
        "Mars": [1, 2, 4, 7, 8, 9, 10, 11],
        "Mercury": [3, 5, 6, 9, 10, 11, 12],
        "Jupiter": [5, 6, 9, 11],
        "Venus": [6, 7, 12],
        "Saturn": [1, 2, 4, 7, 8, 9, 10, 11],
        "Ascendant": [3, 4, 6, 10, 11, 12]
    },
    "Moon": {
        "Sun": [3, 6, 7, 8, 10, 11],
        "Moon": [1, 3, 6, 7, 10, 11],
        "Mars": [2, 3, 5, 6, 9, 10, 11],
        "Mercury": [1, 3, 4, 5, 7, 8, 10, 11],
        "Jupiter": [1, 4, 7, 8, 10, 11, 12],
        "Venus": [3, 4, 5, 7, 9, 10, 11],
        "Saturn": [3, 5, 6, 11],
        "Ascendant": [3, 6, 10, 11]
    },
    "Mars": {
        "Sun": [3, 5, 6, 10, 11],
        "Moon": [3, 6, 11],
        "Mars": [1, 2, 4, 7, 8, 10, 11],
        "Mercury": [3, 5, 6, 11],
        "Jupiter": [6, 10, 11, 12],
        "Venus": [6, 8, 11, 12],
        "Saturn": [1, 4, 7, 8, 9, 10, 11],
        "Ascendant": [1, 3, 6, 10, 11]
    },
    "Mercury": {
        "Sun": [5, 6, 9, 11, 12],
        "Moon": [2, 4, 6, 8, 10, 11],
        "Mars": [1, 2, 4, 7, 8, 9, 10, 11],
        "Mercury": [1, 3, 5, 6, 9, 10, 11, 12],
        "Jupiter": [6, 8, 11, 12],
        "Venus": [1, 2, 3, 4, 5, 8, 9, 11],
        "Saturn": [1, 2, 4, 7, 8, 9, 10, 11],
        "Ascendant": [1, 2, 4, 6, 8, 10, 11]
    },
    "Jupiter": {
        "Sun": [1, 2, 3, 4, 7, 8, 9, 10, 11],
        "Moon": [2, 5, 7, 9, 11],
        "Mars": [1, 2, 4, 7, 8, 10, 11],
        "Mercury": [1, 2, 4, 5, 6, 9, 10, 11],
        "Jupiter": [1, 2, 3, 4, 7, 8, 10, 11],
        "Venus": [2, 5, 6, 9, 10, 11],
        "Saturn": [3, 5, 6, 12],
        "Ascendant": [1, 2, 4, 5, 6, 7, 9, 10, 11]
    },
    "Venus": {
        "Sun": [8, 11, 12],
        "Moon": [1, 2, 3, 4, 5, 8, 9, 11, 12],
        "Mars": [3, 5, 6, 9, 11, 12],
        "Mercury": [3, 5, 6, 9, 11],
        "Jupiter": [5, 8, 9, 10, 11],
        "Venus": [1, 2, 3, 4, 5, 8, 9, 10, 11],
        "Saturn": [3, 4, 5, 8, 9, 10, 11],
        "Ascendant": [1, 2, 3, 4, 5, 8, 9, 11]
    },
    "Saturn": {
        "Sun": [1, 2, 4, 7, 8, 10, 11],
        "Moon": [3, 6, 11],
        "Mars": [3, 5, 6, 10, 11, 12],
        "Mercury": [6, 8, 9, 10, 11, 12],
        "Jupiter": [5, 6, 11, 12],
        "Venus": [6, 11, 12],
        "Saturn": [3, 5, 6, 11],
        "Ascendant": [1, 3, 4, 6, 10, 11]
    }
}


def calculate_ashtakavarga(
    planetary_positions: dict[str, dict[str, Any]],
    ascendant_sign: int
) -> dict[str, Any]:
    """
    Computes:
    1. Bhinnashtakavarga (BAV): 12 signs/houses for each of the 7 planets.
    2. Sarvashtakavarga (SAV): Total points (Bindus) for each of the 12 signs/houses.
    3. Transit Evaluation Matrix: Interprets transit strength for each house.
    """
    planet_signs: dict[str, int] = {}
    for p in ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]:
        if p in planetary_positions:
            planet_signs[p] = int(planetary_positions[p].get("sign", 1))
        else:
            planet_signs[p] = 1

    planet_signs["Ascendant"] = int(ascendant_sign)

    # Initialize BAV for 7 planets: map sign 1-12 to bindus
    bav: dict[str, dict[int, int]] = {
        p: {s: 0 for s in range(1, 13)}
        for p in ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
    }

    for target_planet, contributors in ASHTAKAVARGA_RULES.items():
        for source_planet, offsets in contributors.items():
            source_sign = planet_signs.get(source_planet, 1)
            for offset in offsets:
                # target sign = ((source_sign - 1 + offset - 1) % 12) + 1
                target_sign = ((source_sign - 1 + (offset - 1)) % 12) + 1
                bav[target_planet][target_sign] += 1

    # Sarvashtakavarga (SAV): sum across all 7 planets for each sign (1-12)
    sav_by_sign: dict[int, int] = {s: 0 for s in range(1, 13)}
    for s in range(1, 13):
        sav_by_sign[s] = sum(bav[p][s] for p in bav)

    total_sav_bindus = sum(sav_by_sign.values())  # Must equal 337

    # Map sign points to natal houses (House 1 = ascendant_sign)
    sav_by_house: dict[int, int] = {}
    bav_by_house: dict[str, dict[int, int]] = {p: {} for p in bav}
    house_strengths: dict[int, dict[str, Any]] = {}

    for h in range(1, 13):
        sign = ((ascendant_sign - 1 + (h - 1)) % 12) + 1
        points = sav_by_sign[sign]
        sav_by_house[h] = points

        for p in bav:
            bav_by_house[p][h] = bav[p][sign]

        # Strength tier:
        # > 30: Very Strong / Favorable (अति शुभ / प्रबल)
        # 28 - 30: Strong / Balanced (शुभ / संतुलित)
        # 25 - 27: Moderate / Average (मध्यम)
        # < 25: Sensitive / Challenging (संवेदनशील / मंद)
        if points >= 31:
            tier_hi = "अति प्रबल व शुभ (Highly Favorable)"
            tier_en = "Highly Favorable"
            status = "STRONG"
        elif points >= 28:
            tier_hi = "प्रबल व सकारात्मक (Favorable & Strong)"
            tier_en = "Favorable"
            status = "GOOD"
        elif points >= 25:
            tier_hi = "सामान्य व संतुलित (Average / Moderate)"
            tier_en = "Moderate"
            status = "AVERAGE"
        else:
            tier_hi = "संवेदनशील / सतर्कता आवश्यक (Challenging / Low Bindus)"
            tier_en = "Challenging"
            status = "WEAK"

        house_strengths[h] = {
            "house": h,
            "sign": sign,
            "sav_points": points,
            "status": status,
            "tier_hi": tier_hi,
            "tier_en": tier_en,
            "transit_guidance_hi": (
                f"भाव {h} में {points} सर्वाष्टकवर्ग बिंदु हैं। "
                + ("गोचर के दौरान शुभ व पापी दोनों ग्रह यहां सकारात्मक व निर्बाध फल देंगे।" if points >= 28 else "गोचर में यहां ग्रहों का प्रभाव कमजोर रह सकता है, इसलिए इस भाव के कार्य में अतिरिक्त सावधानी व संबंधित उपाय रखें।")
            ),
            "transit_guidance_en": (
                f"House {h} holds {points} SAV Bindus. "
                + ("Planets transiting here operate with high strength and manifest results smoothly." if points >= 28 else "Transits here face resistance; cautious action and remedies are beneficial.")
            )
        }

    return {
        "total_bindus": total_sav_bindus,
        "is_canonical_337": (total_sav_bindus == 337),
        "sarvashtakavarga_by_sign": sav_by_sign,
        "sarvashtakavarga_by_house": sav_by_house,
        "bhinnashtakavarga_by_house": bav_by_house,
        "house_strengths": house_strengths,
        "summary": {
            "hi": f"कुल सर्वाष्टकवर्ग बिंदु: {total_sav_bindus} / ३३७ (औसत २८ बिंदु प्रति भाव)। सर्वाधिक बली भाव: भाव {max(sav_by_house, key=sav_by_house.get)} ({max(sav_by_house.values())} अंक), संवेदनशील भाव: भाव {min(sav_by_house, key=sav_by_house.get)} ({min(sav_by_house.values())} अंक)।",
            "en": f"Total SAV Bindus: {total_sav_bindus} / 337 (Average 28 per house). Peak house: House {max(sav_by_house, key=sav_by_house.get)} ({max(sav_by_house.values())} pts), Lowest house: House {min(sav_by_house, key=sav_by_house.get)} ({min(sav_by_house.values())} pts)."
        }
    }
