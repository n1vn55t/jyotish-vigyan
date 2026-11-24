"""
Balabal & Karya Siddhi Yoga Engine (balabal_yoga_engine.py)
100% Pure Python implementation:
- 9-Planet Composite Balabal Calculator (0–100 Score per Planet)
  - Sthan Bala (Exaltation, Mooltrikona, Own, Friend, Neutral, Enemy, Neech + Neechabhanga)
  - Awastha Bala (Baal, Kumar, Yuva, Vriddha, Mrit by degree 0°–30° for odd/even signs)
  - Dig Bala (Directional strength by house distance from peak)
  - Cheshta / Vakri Bala (Retrograde / speed strength)
  - Ast (Combustion) & Paap Kartari Modifiers
  - Lal Kitab Dignity Modifiers (Pakka Ghar, Dharmi, Soya, Manda, Andha)
- Karya Siddhi Yoga & Panchadha Sambandh Evaluator for 8 Major Life Domains
  - Rashi Parivartan Yoga (+30 pts)
  - Yuti Yoga (+22 pts)
  - Paraspar Drishti Yoga (+20 pts)
  - Ek-Tarfa Drishti Yoga (+15 pts)
  - Kendra-Trikona Rajayoga (+18 pts)
  - Yoga Blockers (Trik 6/8/12, Combust, Debilitated, Paap Kartari, Soya/Manda)
  - Dasha & Transit Activation Triggers
  - 43-Day Authentic Lal Kitab Remedies & Parhez
- Strict Hindi Localization (हिंदी शब्द (English Term) format)
"""

from __future__ import annotations

import math
from typing import Any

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

# Exaltation (Uchch) signs (1-indexed)
EXALTATION_SIGNS = {
    "Sun": 1,        # Aries
    "Moon": 2,       # Taurus
    "Mars": 10,      # Capricorn
    "Mercury": 6,     # Virgo
    "Jupiter": 4,     # Cancer
    "Venus": 12,      # Pisces
    "Saturn": 7,      # Libra
    "Rahu": 2,        # Taurus / Gemini
    "Ketu": 8,        # Scorpio / Sagittarius
}

# Debilitation (Neech) signs (1-indexed)
DEBILITATION_SIGNS = {
    "Sun": 7,        # Libra
    "Moon": 8,       # Scorpio
    "Mars": 4,        # Cancer
    "Mercury": 12,    # Pisces
    "Jupiter": 10,    # Capricorn
    "Venus": 6,       # Virgo
    "Saturn": 1,      # Aries
    "Rahu": 8,        # Scorpio
    "Ketu": 2,        # Taurus
}

# Own (Swakshetra) signs (1-indexed)
OWN_SIGNS = {
    "Sun": [5],
    "Moon": [4],
    "Mars": [1, 8],
    "Mercury": [3, 6],
    "Jupiter": [9, 12],
    "Venus": [2, 7],
    "Saturn": [10, 11],
    "Rahu": [11],
    "Ketu": [8],
}

# Mooltrikona sign and degree bounds
MOOLTRIKONA_DEFINITIONS = {
    "Sun": (5, 0.0, 20.0),
    "Moon": (2, 3.0, 30.0),
    "Mars": (1, 0.0, 12.0),
    "Mercury": (6, 15.0, 20.0),
    "Jupiter": (9, 0.0, 10.0),
    "Venus": (7, 0.0, 15.0),
    "Saturn": (11, 0.0, 20.0),
}

# Natural Relationships (Mitra, Sama, Shatru)
NATURAL_FRIENDS = {
    "Sun": {"Moon", "Mars", "Jupiter"},
    "Moon": {"Sun", "Mercury"},
    "Mars": {"Sun", "Moon", "Jupiter"},
    "Mercury": {"Sun", "Venus"},
    "Jupiter": {"Sun", "Moon", "Mars"},
    "Venus": {"Mercury", "Saturn", "Rahu"},
    "Saturn": {"Mercury", "Venus", "Rahu"},
    "Rahu": {"Venus", "Saturn", "Mercury"},
    "Ketu": {"Mars", "Venus", "Jupiter"},
}

NATURAL_ENEMIES = {
    "Sun": {"Venus", "Saturn", "Rahu", "Ketu"},
    "Moon": {"Rahu", "Ketu"},
    "Mars": {"Mercury", "Rahu"},
    "Mercury": {"Moon"},
    "Jupiter": {"Mercury", "Venus"},
    "Venus": {"Sun", "Moon"},
    "Saturn": {"Sun", "Moon", "Mars"},
    "Rahu": {"Sun", "Moon", "Mars"},
    "Ketu": {"Sun", "Moon"},
}

# Digbala Peak Houses (1-indexed)
DIGBALA_PEAK_HOUSES = {
    "Jupiter": 1,
    "Mercury": 1,
    "Moon": 4,
    "Venus": 4,
    "Saturn": 7,
    "Sun": 10,
    "Mars": 10,
    "Rahu": 10,
    "Ketu": 4,
}

# Combustion Orbs from Sun in degrees
COMBUSTION_ORBS = {
    "Moon": 12.0,
    "Mars": 17.0,
    "Mercury": 14.0,  # 12.0 if retrograde
    "Jupiter": 11.0,
    "Venus": 10.0,    # 8.0 if retrograde
    "Saturn": 15.0,
}

# Exact Planet-Specific Graha Drishti Offsets (Vedic)
GRAHA_DRISHTI_OFFSETS: dict[str, list[int]] = {
    "Sun": [7],
    "Moon": [7],
    "Mars": [4, 7, 8],
    "Mercury": [7],
    "Jupiter": [5, 7, 9],
    "Venus": [7],
    "Saturn": [3, 7, 10],
    "Rahu": [5, 7, 9],
    "Ketu": [5, 7, 9],
}


def get_graha_drishti_target_houses(planet: str, house: int) -> list[int]:
    """
    Computes exact Vedic planet-specific aspects from occupied house H (1 to 12).
    Formula: target_house = ((H - 1 + (offset - 1)) % 12) + 1
    """
    offsets = GRAHA_DRISHTI_OFFSETS.get(planet, [7])
    return [((house - 1 + (offset - 1)) % 12) + 1 for offset in offsets]


def calculate_graha_drishti_details(planet: str, house: int) -> dict[str, Any]:
    """
    Computes detailed Graha Drishti structure with exact Hindi and English labels.
    """
    offsets = GRAHA_DRISHTI_OFFSETS.get(planet, [7])
    targets = []
    aspect_items = []
    ordinal_hi = {3: "3री", 4: "4थी", 5: "5वीं", 7: "7वीं", 8: "8वीं", 9: "9वीं", 10: "10वीं"}
    ordinal_en = {3: "3rd", 4: "4th", 5: "5th", 7: "7th", 8: "8th", 9: "9th", 10: "10th"}
    labels_hi = []
    labels_en = []

    for off in offsets:
        t_house = ((house - 1 + (off - 1)) % 12) + 1
        targets.append(t_house)
        o_hi = ordinal_hi.get(off, f"{off}वीं")
        o_en = ordinal_en.get(off, f"{off}th")
        lbl_hi = f"भाव {t_house} ({o_hi} दृष्टि)"
        lbl_en = f"House {t_house} ({o_en} aspect)"
        labels_hi.append(lbl_hi)
        labels_en.append(lbl_en)
        aspect_items.append({
            "target_house": t_house,
            "offset": off,
            "offset_label_hi": o_hi,
            "offset_label_en": o_en,
            "label_hi": lbl_hi,
            "label_en": lbl_en,
        })

    return {
        "planet": planet,
        "planet_hi": PLANET_NAMES_HI.get(planet, planet),
        "source_house": house,
        "target_houses": targets,
        "aspects": aspect_items,
        "summary_hi": ", ".join(labels_hi),
        "summary_en": ", ".join(labels_en),
    }


def calculate_drishti_modifier_on_planet(
    planet: str,
    planet_house: int,
    houses_map: dict[str, int],
    planet_analysis: dict[str, Any] | None = None,
) -> tuple[float, list[str], dict[str, Any]]:
    """
    Calculate Vedic Graha Drishti aspect modifiers on a planet:
    - Benefic aspects from Jupiter (5, 7, 9), Venus (7), unafflicted Mercury (7) -> +pts
    - Malefic aspects from Mars (4, 7, 8), Saturn (3, 7, 10), Rahu (5, 7, 9), Ketu (5, 7, 9) -> -pts
    Returns (aspect_modifier_pts, aspect_badges, aspect_details_dict).
    """
    modifier = 0.0
    badges = []
    aspecting_planets = []

    for other_p, other_h in houses_map.items():
        if other_p == planet:
            continue
        targets = get_graha_drishti_target_houses(other_p, other_h)
        if planet_house in targets:
            offsets = GRAHA_DRISHTI_OFFSETS.get(other_p, [7])
            matching_offset = 7
            for off in offsets:
                if ((other_h - 1 + (off - 1)) % 12) + 1 == planet_house:
                    matching_offset = off
                    break

            ordinal_hi = {3: "3री", 4: "4थी", 5: "5वीं", 7: "7वीं", 8: "8वीं", 9: "9वीं", 10: "10वीं"}
            off_lbl = ordinal_hi.get(matching_offset, f"{matching_offset}वीं")

            if other_p == "Jupiter":
                modifier += 5.0
                badges.append(f"गुरु अमृत दृष्टि (+5) [{other_p} भाव {other_h} से {off_lbl}]")
                aspecting_planets.append({"planet": other_p, "type": "BENEFIC", "points": 5.0, "offset": matching_offset})
            elif other_p == "Venus":
                modifier += 3.0
                badges.append(f"शुक्र शुभ दृष्टि (+3) [{other_p} भाव {other_h} से {off_lbl}]")
                aspecting_planets.append({"planet": other_p, "type": "BENEFIC", "points": 3.0, "offset": matching_offset})
            elif other_p == "Mercury":
                is_afflicted = False
                if planet_analysis:
                    m_info = planet_analysis.get("Mercury", {})
                    if m_info.get("status") == "MANDA" or m_info.get("is_combust"):
                        is_afflicted = True
                if not is_afflicted:
                    modifier += 2.0
                    badges.append(f"बुध सौम्य दृष्टि (+2) [{other_p} भाव {other_h} से {off_lbl}]")
                    aspecting_planets.append({"planet": other_p, "type": "BENEFIC", "points": 2.0, "offset": matching_offset})
            elif other_p == "Mars":
                modifier -= 4.0
                badges.append(f"मंगल क्रूर दृष्टि (-4) [{other_p} भाव {other_h} से {off_lbl}]")
                aspecting_planets.append({"planet": other_p, "type": "MALEFIC", "points": -4.0, "offset": matching_offset})
            elif other_p == "Saturn":
                modifier -= 4.0
                badges.append(f"शनि दृष्टि (-4) [{other_p} भाव {other_h} से {off_lbl}]")
                aspecting_planets.append({"planet": other_p, "type": "MALEFIC", "points": -4.0, "offset": matching_offset})
            elif other_p == "Rahu":
                modifier -= 3.0
                badges.append(f"राहु दृष्टि (-3) [{other_p} भाव {other_h} से {off_lbl}]")
                aspecting_planets.append({"planet": other_p, "type": "MALEFIC", "points": -3.0, "offset": matching_offset})
            elif other_p == "Ketu":
                modifier -= 2.0
                badges.append(f"केतु दृष्टि (-2) [{other_p} भाव {other_h} से {off_lbl}]")
                aspecting_planets.append({"planet": other_p, "type": "MALEFIC", "points": -2.0, "offset": matching_offset})

    details = {
        "aspect_modifier": modifier,
        "aspecting_planets": aspecting_planets,
        "badges": badges,
    }
    return modifier, badges, details


def _vedic_graha_aspects_and_clashes(
    positions: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Computes all pairwise Vedic Graha Drishti interactions between planets.
    """
    interactions = []
    ordinal_hi = {3: "3री", 4: "4थी", 5: "5वीं", 7: "7वीं", 8: "8वीं", 9: "9वीं", 10: "10वीं"}
    ordinal_en = {3: "3rd", 4: "4th", 5: "5th", 7: "7th", 8: "8th", 9: "9th", 10: "10th"}

    malefics = {"Mars", "Saturn", "Rahu", "Ketu"}
    benefics = {"Jupiter", "Venus", "Moon", "Mercury"}

    for source in PLANETS:
        if source not in positions:
            continue
        s_house = positions[source]["house"]
        offsets = GRAHA_DRISHTI_OFFSETS.get(source, [7])

        for off in offsets:
            t_house = ((s_house - 1 + (off - 1)) % 12) + 1
            o_hi = ordinal_hi.get(off, f"{off}वीं")
            o_en = ordinal_en.get(off, f"{off}th")

            for target in PLANETS:
                if target == source or target not in positions:
                    continue
                if positions[target]["house"] == t_house:
                    if source in malefics or target in NATURAL_ENEMIES.get(source, set()):
                        quality = "BAD"
                    elif source in benefics or target in NATURAL_FRIENDS.get(source, set()):
                        quality = "GOOD"
                    else:
                        quality = "MEDIUM"

                    type_name_hi = f"{o_hi} दृष्टि"
                    type_name_en = f"{o_en} Aspect"

                    impact_hi = f"{PLANET_NAMES_HI.get(source, source)} भाव {s_house} से {PLANET_NAMES_HI.get(target, target)} (भाव {t_house}) पर {o_hi} वैदिक दृष्टि डाल रहा है।"
                    impact_en = f"{source} in house {s_house} casts its {o_en} Vedic aspect on {target} in house {t_house}."

                    interactions.append({
                        "source_planet": source,
                        "source_house": s_house,
                        "target_planet": target,
                        "target_house": t_house,
                        "offset": off,
                        "offset_label_hi": o_hi,
                        "offset_label_en": o_en,
                        "drishti_category": "GRAHA_DRISHTI",
                        "interaction_type": type_name_en,
                        "strength_percent": 100 if off == 7 else 75,
                        "drishti_quality": quality,
                        "localized": {
                            "type": {"en": type_name_en, "hi": type_name_hi},
                            "quality": {
                                "en": {"GOOD": "Good / Benefic Aspect", "MEDIUM": "Medium / Support Aspect", "BAD": "Bad / Inimical Aspect"}[quality],
                                "hi": {"GOOD": "शुभ / मित्र दृष्टि (Good Aspect)", "MEDIUM": "मध्यम / सामान्य दृष्टि (Medium Aspect)", "BAD": "अशुभ / शत्रु दृष्टि (Bad Aspect)"}[quality],
                            },
                            "impact": {"en": impact_en, "hi": impact_hi},
                        },
                    })
    return interactions

# 8 Major Life Domains & Associated Significations
KARYA_SIDDHI_DOMAINS = {
    "job_career": {
        "title_hi": "आजीविका व नौकरी कार्यसिद्धि (Career & Job Success)",
        "title_en": "Career & Job Success",
        "target_bhava": 10,
        "secondary_bhava": 6,
        "karakas": ["Saturn", "Sun"],
        "default_upay": "सूर्य को तांबे के लोटे से जल अर्पित करें और कार्यस्थल पर वरिष्ठों का सम्मान रखें।",
        "parhez": "शनिवार को किसी भी अधीनस्थ कर्मचारी से कटु वचन न बोलें।"
    },
    "business_startup": {
        "title_hi": "व्यापार व उद्यम कार्यसिद्धि (Business & Entrepreneurship)",
        "title_en": "Business & Entrepreneurship",
        "target_bhava": 7,
        "secondary_bhava": 10,
        "karakas": ["Mercury", "Jupiter"],
        "default_upay": "पक्षियों को हरी मूंग दाल खिलाएं और उत्तर दिशा में हरा पौधा लगाएं।",
        "parhez": "झूठे वादे या अनुबंध में अस्पष्टता से बचें।"
    },
    "wealth_debt": {
        "title_hi": "धन लाभ व ऋण मुक्ति (Wealth & Debt Relief)",
        "title_en": "Wealth & Debt Clearance",
        "target_bhava": 2,
        "secondary_bhava": 11,
        "karakas": ["Jupiter", "Mercury"],
        "default_upay": "केसर का तिलक माथे व नाभि पर लगाएं और पीले चंदन का उपयोग करें।",
        "parhez": "संध्या समय किसी को भी नकद ऋण न दें।"
    },
    "marriage": {
        "title_hi": "विवाह व दांपत्य सुख (Marriage & Relationship)",
        "title_en": "Marriage & Matrimonial Harmony",
        "target_bhava": 7,
        "secondary_bhava": 2,
        "karakas": ["Venus", "Jupiter"],
        "default_upay": "चांदी का एक ठोस चौकोर टुकड़ा अपने पास रखें।",
        "parhez": "जीवनसाथी अथवा कन्या का अपमान कभी न करें।"
    },
    "child_birth": {
        "title_hi": "संतान सुख व वंश वृद्धि (Progeny & Child Happiness)",
        "title_en": "Progeny & Child Happiness",
        "target_bhava": 5,
        "secondary_bhava": 2,
        "karakas": ["Jupiter", "Ketu"],
        "default_upay": "काले-सफेद कुत्ते को तेल लगी मीठी रोटी खिलाएं।",
        "parhez": "गुरुजनों अथवा वृद्ध संतों का निरादर न करें।"
    },
    "house_property": {
        "title_hi": "गृह व भूमि संपत्ति (House & Property Acquisition)",
        "title_en": "House & Land Property Acquisition",
        "target_bhava": 4,
        "secondary_bhava": 11,
        "karakas": ["Mars", "Saturn"],
        "default_upay": "मंगलवार को रेवड़ी या बताशे बहते जल में प्रवाहित करें।",
        "parhez": "घर की पश्चिम या दक्षिण दिशा में कबाड़ न रखें।"
    },
    "vehicle": {
        "title_hi": "वाहन सुख व सुरक्षा (Vehicle Purchase & Safety)",
        "title_en": "Vehicle Acquisition & Safety",
        "target_bhava": 4,
        "secondary_bhava": 9,
        "karakas": ["Venus", "Mars"],
        "default_upay": "सफेद गाय को हरा चारा व रोटी खिलाएं।",
        "parhez": "वाहन के भीतर नीले अथवा काले रंग का वस्त्र अनावश्यक न रखें।"
    },
    "health_recovery": {
        "title_hi": "आरोग्य व स्वास्थ्य लाभ (Health Recovery & Vitality)",
        "title_en": "Health Recovery & Vitality",
        "target_bhava": 1,
        "secondary_bhava": 11,
        "karakas": ["Sun", "Mars"],
        "default_upay": "तांबे के बर्तन में रखा जल प्रातःकाल ग्रहण करें।",
        "parhez": "रात्रि में देर से भोजन करना बंद करें।"
    },
}


def calculate_sthan_bala(
    planet: str,
    sign: int,
    deg_in_sign: float,
    houses_map: dict[str, int],
    asc_sign: int,
    moon_sign: int,
) -> tuple[float, str, str, bool]:
    """
    Calculate Sthan Bala (Positional Strength) out of 30 points.
    Evaluates Exaltation, Mooltrikona, Own, Friendships, and Debilitation (+ Neechabhanga).
    Returns (score, dignity_key, dignity_hi, is_neechabhanga).
    """
    sign_lord = SIGN_LORDS[sign - 1]
    is_neechabhanga = False

    # 1. Exaltation (Uchch) -> 30 pts
    if EXALTATION_SIGNS.get(planet) == sign:
        return 30.0, "UCHCH", "उच्च राशि (Exalted)", False

    # 2. Debilitation (Neech) -> 0 pts (or 18 pts if Neechabhanga)
    if DEBILITATION_SIGNS.get(planet) == sign:
        # Check Neechabhanga Rajayoga conditions:
        # 1. Lord of debilitated sign is in Kendra (1, 4, 7, 10) from Lagna
        dispositor = sign_lord
        disp_house = houses_map.get(dispositor, 0)
        disp_in_kendra = disp_house in [1, 4, 7, 10]

        # 2. Planet exalted in this sign is in Kendra
        exalted_planet = next((p for p, s in EXALTATION_SIGNS.items() if s == sign), None)
        exalted_in_kendra = houses_map.get(exalted_planet, 0) in [1, 4, 7, 10] if exalted_planet else False

        # 3. Debilitated planet itself in Kendra
        planet_house = houses_map.get(planet, 0)
        planet_in_kendra = planet_house in [1, 4, 7, 10]

        if disp_in_kendra or exalted_in_kendra or planet_in_kendra:
            is_neechabhanga = True
            return 18.0, "NEECHABHANGA", "नीचभंग राजयोग (Debilitation Cancelled)", True
        return 0.0, "NEECH", "नीच राशि (Debilitated)", False

    # 3. Mooltrikona -> 25 pts
    if planet in MOOLTRIKONA_DEFINITIONS:
        m_sign, m_start, m_end = MOOLTRIKONA_DEFINITIONS[planet]
        if sign == m_sign and m_start <= deg_in_sign <= m_end:
            return 25.0, "MOOLTRIKONA", "मूलत्रिकोण (Mooltrikona)", False

    # 4. Own Sign (Swakshetra) -> 22 pts
    if sign in OWN_SIGNS.get(planet, []):
        return 22.0, "SWAKSHETRA", "स्वक्षेत्र / स्वराशि (Own Sign)", False

    # 5. Planetary Relationship (Natural + Temporal Tatkalik)
    # Temporal: planets in 2, 3, 4, 10, 11, 12 from each other are temporal friends
    p_house = houses_map.get(planet, 1)
    disp_house = houses_map.get(sign_lord, 1)
    rel_house_dist = (disp_house - p_house) % 12
    is_temporal_friend = rel_house_dist in [1, 2, 3, 9, 10, 11]

    is_natural_friend = sign_lord in NATURAL_FRIENDS.get(planet, set())
    is_natural_enemy = sign_lord in NATURAL_ENEMIES.get(planet, set())

    # Combined Panchadha Maitri:
    if is_natural_friend and is_temporal_friend:
        return 18.0, "ADHI_MITRA", "परम मित्र राशि (Great Friend)", False
    elif is_natural_friend or is_temporal_friend:
        if is_natural_enemy:
            return 12.0, "SAMA", "सम राशि (Neutral)", False
        return 15.0, "MITRA", "मित्र राशि (Friendly)", False
    elif is_natural_enemy:
        return 4.0, "ADHI_SHATRU", "शत्रु राशि (Great Enemy)", False
    else:
        return 7.0, "SHATRU", "शत्रु राशि (Enemy)", False


def calculate_awastha_bala(sign: int, deg_in_sign: float) -> tuple[float, str, str]:
    """
    Calculate Awastha Bala (State by Degree) out of 20 points.
    Distinguishes odd signs (1, 3, 5, 7, 9, 11) from even signs (2, 4, 6, 8, 10, 12).
    Returns (score, awastha_key, awastha_hi).
    """
    is_odd = (sign % 2) != 0
    d = deg_in_sign % 30.0

    if is_odd:
        if d < 6.0:
            return 5.0, "BAAL", "बाल अवस्था (Infant - 5 pts)"
        elif d < 12.0:
            return 12.0, "KUMAR", "कुमार अवस्था (Youthful - 12 pts)"
        elif d < 18.0:
            return 20.0, "YUVA", "युवा अवस्था (Prime Youth - 20 pts)"
        elif d < 24.0:
            return 8.0, "VRIDDHA", "वृद्ध अवस्था (Old - 8 pts)"
        else:
            return 2.0, "MRIT", "मृत अवस्था (Dormant - 2 pts)"
    else:  # Even sign (reversed order)
        if d < 6.0:
            return 2.0, "MRIT", "मृत अवस्था (Dormant - 2 pts)"
        elif d < 12.0:
            return 8.0, "VRIDDHA", "वृद्ध अवस्था (Old - 8 pts)"
        elif d < 18.0:
            return 20.0, "YUVA", "युवा अवस्था (Prime Youth - 20 pts)"
        elif d < 24.0:
            return 12.0, "KUMAR", "कुमार अवस्था (Youthful - 12 pts)"
        else:
            return 5.0, "BAAL", "बाल अवस्था (Infant - 5 pts)"


def calculate_dig_bala(planet: str, house: int) -> tuple[float, str]:
    """
    Calculate Dig Bala (Directional Strength) out of 20 points.
    Formula: 20 * (1 - min_distance(house, peak_house) / 6.0).
    """
    peak = DIGBALA_PEAK_HOUSES.get(planet, 1)
    dist = min(abs(house - peak), 12 - abs(house - peak))
    pts = round(20.0 * (1.0 - (dist / 6.0)), 1)
    peak_labels = {
        1: "प्रथम भाव / पूर्व (Ascendant / East)",
        4: "चतुर्थ भाव / उत्तर (4th House / North)",
        7: "सप्तम भाव / पश्चिम (7th House / West)",
        10: "दशम भाव / दक्षिण (10th House / South)",
    }
    label = f"{pts}/20 (सर्वोच्च: {peak_labels.get(peak, '')})"
    return pts, label


def calculate_cheshta_bala(planet: str, is_retrograde: bool) -> tuple[float, str]:
    """
    Calculate Cheshta / Vakri Bala out of 15 points.
    Award 15 pts if retrograde for Mars, Mercury, Jupiter, Venus, Saturn; 10 pts if direct.
    Sun & Moon are given 8 pts standard.
    """
    if planet in ["Sun", "Moon"]:
        return 8.0, "स्वाभाविक गति (Direct - 8 pts)"
    if planet in ["Rahu", "Ketu"]:
        return 8.0, "स्वाभाविक वक्री (Natural Retrograde - 8 pts)"

    if is_retrograde:
        return 15.0, "वक्री बली (Retrograde Power - 15 pts)"
    return 10.0, "मार्गी शुभ (Direct - 10 pts)"


def calculate_combustion_and_kartari(
    planet: str,
    planet_lon: float,
    sun_lon: float,
    planet_house: int,
    houses_map: dict[str, int],
    is_retrograde: bool,
) -> tuple[float, bool, bool, bool, list[str]]:
    """
    Calculate Ast (Combustion) and Paap Kartari / Shubh Kartari modifiers (-25 to +15 pts).
    Returns (modifier_pts, is_combust, is_paap_kartari, is_shubh_kartari, badges_list).
    """
    modifier = 0.0
    is_combust = False
    is_paap_kartari = False
    is_shubh_kartari = False
    badges = []

    # 1. Combustion Check (अस्त)
    if planet in COMBUSTION_ORBS:
        orb_limit = COMBUSTION_ORBS[planet]
        if is_retrograde and planet in ["Mercury", "Venus"]:
            orb_limit -= 2.0  # Reduced orb for retrograde inner planets

        dist = min(abs(planet_lon - sun_lon), 360.0 - abs(planet_lon - sun_lon))
        if dist <= orb_limit:
            is_combust = True
            modifier -= 18.0
            badges.append(f"अस्त ग्रह (Combust - सूर्य से {dist:.1f}°)")

    # 2. Paap Kartari / Shubh Kartari Check
    malefics = {"Sun", "Mars", "Saturn", "Rahu", "Ketu"}
    benefics = {"Jupiter", "Venus", "Moon", "Mercury"}

    prev_house = (planet_house - 2) % 12 + 1
    next_house = planet_house % 12 + 1

    prev_planets = [p for p, h in houses_map.items() if h == prev_house and p != planet]
    next_planets = [p for p, h in houses_map.items() if h == next_house and p != planet]

    prev_has_malefic = any(p in malefics for p in prev_planets)
    next_has_malefic = any(p in malefics for p in next_planets)
    prev_has_benefic = any(p in benefics for p in prev_planets)
    next_has_benefic = any(p in benefics for p in next_planets)

    if prev_has_malefic and next_has_malefic and not (prev_has_benefic or next_has_benefic):
        is_paap_kartari = True
        modifier -= 10.0
        badges.append("पापकर्तरी योग (Hemmed by Malefics)")
    elif prev_has_benefic and next_has_benefic:
        is_shubh_kartari = True
        modifier += 10.0
        badges.append("शुभकर्तरी योग (Hemmed by Benefics)")

    return modifier, is_combust, is_paap_kartari, is_shubh_kartari, badges


def calculate_composite_balabal(
    chart: dict[str, Any],
    planet_analysis: dict[str, Any],
) -> dict[str, Any]:
    """
    Calculate 9-Planet Composite Balabal (0–100 Score per Planet)
    Combining Sthan, Awastha, Dig, Cheshta, Combustion/Kartari, and Lal Kitab state.
    """
    longitudes = chart.get("sidereal_longitudes", {})
    houses_map = chart.get("houses", {})
    asc_sign = chart.get("ascendant_sign", 1)
    sun_lon = longitudes.get("Sun", 0.0)
    moon_lon = longitudes.get("Moon", 0.0)
    moon_sign = int(moon_lon // 30.0) + 1

    results: dict[str, Any] = {}

    for planet in PLANETS:
        p_lon = longitudes.get(planet, 0.0)
        p_house = houses_map.get(planet, 1)
        sign = int(p_lon // 30.0) + 1
        deg_in_sign = p_lon % 30.0

        p_info = planet_analysis.get(planet, {})
        is_retrograde = p_info.get("is_retrograde", False)

        # 1. Sthan Bala (Max 30 pts)
        sthan_pts, sthan_key, sthan_label_hi, is_neechabhanga = calculate_sthan_bala(
            planet, sign, deg_in_sign, houses_map, asc_sign, moon_sign
        )

        # 2. Awastha Bala (Max 20 pts)
        awastha_pts, awastha_key, awastha_label_hi = calculate_awastha_bala(sign, deg_in_sign)

        # 3. Dig Bala (Max 20 pts)
        dig_pts, dig_label = calculate_dig_bala(planet, p_house)

        # 4. Cheshta / Vakri Bala (Max 15 pts)
        cheshta_pts, cheshta_label = calculate_cheshta_bala(planet, is_retrograde)

        # 5. Combustion & Kartari Modifiers (-25 to +15 pts)
        modifier_pts, is_combust, is_paap_kartari, is_shubh_kartari, mod_badges = calculate_combustion_and_kartari(
            planet, p_lon, sun_lon, p_house, houses_map, is_retrograde
        )

        # 6. Vedic Graha Drishti Aspect Modifiers (Jupiter, Venus, Mercury vs Mars, Saturn, Rahu, Ketu)
        drishti_mod, drishti_badges, drishti_details = calculate_drishti_modifier_on_planet(
            planet, p_house, houses_map, planet_analysis
        )

        # 7. Lal Kitab Modifiers
        lk_modifier = 0.0
        lk_badges = []
        if p_info.get("is_pakka_ghar"):
            lk_modifier += 8.0
            lk_badges.append("पक्का घर (Pakka Ghar +8)")
        if p_info.get("is_dharmi"):
            lk_modifier += 6.0
            lk_badges.append("धर्मी ग्रह (Dharmi +6)")
        if p_info.get("is_sleeping"):
            lk_modifier -= 12.0
            lk_badges.append("सोया हुआ ग्रह (Sleeping -12)")
        if p_info.get("is_andha"):
            lk_modifier -= 10.0
            lk_badges.append("अंधा ग्रह (Blind -10)")
        if p_info.get("status") == "MANDA":
            lk_modifier -= 8.0
            lk_badges.append("मंदा फल (Manda -8)")
        elif p_info.get("status") == "SHUBH":
            lk_modifier += 6.0
            lk_badges.append("शुभ फल (Shubh +6)")

        raw_score = (
            sthan_pts
            + awastha_pts
            + dig_pts
            + cheshta_pts
            + modifier_pts
            + drishti_mod
            + lk_modifier
        )
        composite_score = round(max(5.0, min(100.0, raw_score)), 1)

        # Verdict
        if composite_score >= 70.0:
            verdict_code = "VERY_STRONG"
            verdict_hi = "अति बली (Very Strong)"
            verdict_en = "Very Strong"
        elif composite_score >= 45.0:
            verdict_code = "MODERATE"
            verdict_hi = "मध्यम बली (Moderate)"
            verdict_en = "Moderate"
        else:
            verdict_code = "WEAK_DORMANT"
            verdict_hi = "कमजोर या सुप्त (Weak or Dormant)"
            verdict_en = "Weak or Dormant"

        all_badges = mod_badges + drishti_badges + lk_badges
        if is_neechabhanga:
            all_badges.insert(0, "नीचभंग राजयोग (Neechabhanga)")

        results[planet] = {
            "planet": planet,
            "planet_hi": PLANET_NAMES_HI[planet],
            "house": p_house,
            "sign": sign,
            "sign_name_hi": SIGN_NAMES_HI[sign - 1],
            "deg_in_sign": round(deg_in_sign, 2),
            "composite_score": composite_score,
            "verdict_code": verdict_code,
            "verdict_hi": verdict_hi,
            "verdict_en": verdict_en,
            "graha_drishti": calculate_graha_drishti_details(planet, p_house),
            "incoming_drishti": drishti_details,
            "sthan_bala": {
                "points": sthan_pts,
                "key": sthan_key,
                "label_hi": sthan_label_hi,
            },
            "awastha_bala": {
                "points": awastha_pts,
                "key": awastha_key,
                "label_hi": awastha_label_hi,
            },
            "dig_bala": {
                "points": dig_pts,
                "label": dig_label,
            },
            "cheshta_bala": {
                "points": cheshta_pts,
                "label": cheshta_label,
            },
            "modifiers": {
                "points": modifier_pts + lk_modifier,
                "is_combust": is_combust,
                "is_paap_kartari": is_paap_kartari,
                "is_shubh_kartari": is_shubh_kartari,
                "is_neechabhanga": is_neechabhanga,
            },
            "badges": all_badges,
        }

    return results


def evaluate_karya_siddhi_yogas(
    chart: dict[str, Any],
    balabal_results: dict[str, Any],
    planet_analysis: dict[str, Any],
) -> dict[str, Any]:
    """
    Evaluate Karya Siddhi Yoga & Panchadha Sambandh for 8 Major Life Goals.
    Calculates Rashi Parivartan, Yuti, Paraspar Drishti, Ek-Tarfa Drishti, Kendra-Trikona,
    along with Blockers and Dasha/Transit Activation Triggers.
    """
    asc_sign = chart.get("ascendant_sign", 1)
    houses_map = chart.get("houses", {})
    longitudes = chart.get("sidereal_longitudes", {})

    # Helper: House Lord lookup (1-indexed house)
    def house_lord(h: int) -> str:
        s = (asc_sign - 1 + h - 1) % 12 + 1
        return SIGN_LORDS[s - 1]

    lagnesh = house_lord(1)
    bhagyesh = house_lord(9)
    labhesh = house_lord(11)

    yogas_report: dict[str, Any] = {}

    for goal_key, domain in KARYA_SIDDHI_DOMAINS.items():
        t_bhava = domain["target_bhava"]
        s_bhava = domain["secondary_bhava"]
        bhavesh = house_lord(t_bhava)
        sec_bhavesh = house_lord(s_bhava)
        karakas = domain["karakas"]
        primary_karaka = karakas[0]

        bhavesh_house = houses_map.get(bhavesh, 1)
        lagnesh_house = houses_map.get(lagnesh, 1)
        bhagyesh_house = houses_map.get(bhagyesh, 1)
        labhesh_house = houses_map.get(labhesh, 1)
        karaka_house = houses_map.get(primary_karaka, 1)

        bhavesh_sign = int(longitudes.get(bhavesh, 0.0) // 30.0) + 1
        lagnesh_sign = int(longitudes.get(lagnesh, 0.0) // 30.0) + 1
        labhesh_sign = int(longitudes.get(labhesh, 0.0) // 30.0) + 1

        bhavesh_score = balabal_results.get(bhavesh, {}).get("composite_score", 50.0)
        lagnesh_score = balabal_results.get(lagnesh, {}).get("composite_score", 50.0)
        karaka_score = balabal_results.get(primary_karaka, {}).get("composite_score", 50.0)

        yoga_pts = 35.0  # Base optimism score
        formed_yogas = []
        blockers = []

        # 1. Rashi Parivartan Yoga (Mutual Sign Exchange, +30 pts)
        # Bhavesh in Lagnesh/Labhesh sign and vice versa
        if bhavesh != lagnesh:
            bhavesh_rules_lagnesh_sign = SIGN_LORDS[lagnesh_sign - 1] == bhavesh
            lagnesh_rules_bhavesh_sign = SIGN_LORDS[bhavesh_sign - 1] == lagnesh
            if bhavesh_rules_lagnesh_sign and lagnesh_rules_bhavesh_sign:
                yoga_pts += 30.0
                formed_yogas.append({
                    "name_hi": "महाभाग्य राशि परिवर्तन योग (Mutual Sign Exchange)",
                    "points": 30,
                    "description": f"कार्येश {PLANET_NAMES_HI[bhavesh]} और लग्नेश {PLANET_NAMES_HI[lagnesh]} एक-दूसरे की राशि में बैठकर अत्यंत शुभ परिवर्तन योग बना रहे हैं।"
                })

        # 2. Yuti Yoga (Conjunction in same house, +22 pts)
        if bhavesh_house == lagnesh_house and bhavesh != lagnesh:
            yoga_pts += 22.0
            formed_yogas.append({
                "name_hi": "लग्नेश-भावेश युति योग (Lagna-House Lord Conjunction)",
                "points": 22,
                "description": f"कार्येश {PLANET_NAMES_HI[bhavesh]} और लग्नेश {PLANET_NAMES_HI[lagnesh]} भाव {bhavesh_house} में एक साथ बैठकर कार्यसिद्धि को तीव्र कर रहे हैं।"
            })
        elif bhavesh_house == labhesh_house and bhavesh != labhesh:
            yoga_pts += 20.0
            formed_yogas.append({
                "name_hi": "भावेश-लाभेश युति योग (Success & Gain Conjunction)",
                "points": 20,
                "description": f"कार्येश {PLANET_NAMES_HI[bhavesh]} और लाभेश {PLANET_NAMES_HI[labhesh]} का भाव {bhavesh_house} में युति संबंध लाभ सुनिश्चित करता है।"
            })
        elif bhavesh_house == karaka_house and bhavesh != primary_karaka:
            yoga_pts += 18.0
            formed_yogas.append({
                "name_hi": "भावेश-कारक युति योग (Lord & Significator Conjunction)",
                "points": 18,
                "description": f"कार्येश {PLANET_NAMES_HI[bhavesh]} और नैसर्गिक कारक {PLANET_NAMES_HI[primary_karaka]} का सह-निवास कार्य को सिद्धि देता है।"
            })

        # Target houses aspected by Bhavesh, Lagnesh, and Karaka
        bhavesh_targets = get_graha_drishti_target_houses(bhavesh, bhavesh_house)
        lagnesh_targets = get_graha_drishti_target_houses(lagnesh, lagnesh_house)
        karaka_targets = get_graha_drishti_target_houses(primary_karaka, karaka_house)

        # 3. Paraspar Drishti Yoga (Mutual Graha Drishti, +22 pts)
        if lagnesh_house in bhavesh_targets and bhavesh_house in lagnesh_targets and bhavesh != lagnesh:
            yoga_pts += 22.0
            formed_yogas.append({
                "name_hi": "परस्पर दृष्टि राजयोग (Mutual Graha Drishti)",
                "points": 22,
                "description": f"कार्येश {PLANET_NAMES_HI[bhavesh]} और लग्नेश {PLANET_NAMES_HI[lagnesh]} परस्पर विशेष दृष्टि संबंध बनाकर कार्यसिद्धि को तीव्र कर रहे हैं।"
            })
        elif karaka_house in bhavesh_targets and bhavesh_house in karaka_targets and bhavesh != primary_karaka:
            yoga_pts += 20.0
            formed_yogas.append({
                "name_hi": "भावेश-कारक परस्पर दृष्टि योग (Lord & Karaka Mutual Aspect)",
                "points": 20,
                "description": f"कार्येश {PLANET_NAMES_HI[bhavesh]} और नैसर्गिक कारक {PLANET_NAMES_HI[primary_karaka]} का परस्पर दृष्टि संबंध कार्य को सिद्धि देता है।"
            })

        # 4. Kendra-Trikona Rajayoga (Placement in 1, 4, 7, 10 or 5, 9 with Balabal >= 50, +18 pts)
        if bhavesh_house in [1, 4, 7, 10, 5, 9] and bhavesh_score >= 50.0:
            yoga_pts += 18.0
            formed_yogas.append({
                "name_hi": "केंद्र-त्रिकोण राजयोग स्थिति (Kendra-Trikona Placement)",
                "points": 18,
                "description": f"कार्येश {PLANET_NAMES_HI[bhavesh]} भाव {bhavesh_house} (शुभ केंद्र/त्रिकोण) में सुदृढ़ बलाबल ({bhavesh_score}%) के साथ विराजमान है।"
            })

        # 5. Bhavesh Aspecting Own Target Bhava (+18 pts)
        if t_bhava in bhavesh_targets and bhavesh_house != t_bhava:
            yoga_pts += 18.0
            formed_yogas.append({
                "name_hi": "भावेश स्व-दृष्टि योग (Lord Aspecting Own Bhava)",
                "points": 18,
                "description": f"कार्येश {PLANET_NAMES_HI[bhavesh]} भाव {bhavesh_house} से अपने ही लक्षित भाव {t_bhava} पर दृष्टि डालकर कार्यसिद्धि का मार्ग प्रशस्त कर रहा है।"
            })

        # 6. Ek-Tarfa Drishti from Lagnesh or Karaka (+15 pts)
        if t_bhava in lagnesh_targets and lagnesh_house != t_bhava and lagnesh != bhavesh:
            yoga_pts += 15.0
            formed_yogas.append({
                "name_hi": "लग्नेश दृष्टि योग (Lagna Lord Aspecting Target)",
                "points": 15,
                "description": f"लग्नेश {PLANET_NAMES_HI[lagnesh]} भाव {lagnesh_house} से लक्षित भाव {t_bhava} पर दृष्टि डालकर व्यक्तिगत संबल प्रदान कर रहा है।"
            })
        elif t_bhava in karaka_targets and karaka_house != t_bhava and primary_karaka != bhavesh:
            yoga_pts += 14.0
            formed_yogas.append({
                "name_hi": "कारक दृष्टि योग (Karaka Aspecting Target)",
                "points": 14,
                "description": f"नैसर्गिक कारक {PLANET_NAMES_HI[primary_karaka]} भाव {karaka_house} से लक्षित भाव {t_bhava} पर दृष्टि डालकर अनुकूलता दे रहा है।"
            })

        # 7. Benefic Jupiter / Venus Aspect on Target Bhava or Bhavesh (+16 / +12 pts)
        jup_house = houses_map.get("Jupiter", 1)
        jup_targets = get_graha_drishti_target_houses("Jupiter", jup_house)
        if (t_bhava in jup_targets or bhavesh_house in jup_targets) and bhavesh != "Jupiter":
            yoga_pts += 16.0
            formed_yogas.append({
                "name_hi": "देवगुरु अमृत दृष्टि योग (Jupiter's Benign Aspect)",
                "points": 16,
                "description": f"देवगुरु बृहस्पति भाव {jup_house} से लक्षित भाव {t_bhava} अथवा भावेश पर अमृतमयी 5वीं/7वीं/9वीं दृष्टि डालकर समस्त विघ्नों का शमन कर रहे हैं।"
            })
        ven_house = houses_map.get("Venus", 1)
        ven_targets = get_graha_drishti_target_houses("Venus", ven_house)
        if (t_bhava in ven_targets or bhavesh_house in ven_targets) and bhavesh != "Venus" and primary_karaka != "Venus":
            yoga_pts += 12.0
            formed_yogas.append({
                "name_hi": "शुक्र शुभ दृष्टि योग (Venus Benefic Aspect)",
                "points": 12,
                "description": f"शुभ ग्रह शुक्र भाव {ven_house} से 7वीं दृष्टि से लक्षित भाव अथवा भावेश को संबल प्रदान कर रहे हैं।"
            })

        # Check Blockers (रुकावट व दोष)
        # A. Trik Bhava placement (6, 8, 12)
        if bhavesh_house in [6, 8, 12]:
            yoga_pts -= 20.0
            blockers.append(f"कार्येश {PLANET_NAMES_HI[bhavesh]} त्रिक भाव (भाव {bhavesh_house}) में स्थित होने से आरंभिक विलंब व संघर्ष देता है।")

        # B. Combustion (अस्त)
        if balabal_results.get(bhavesh, {}).get("modifiers", {}).get("is_combust"):
            yoga_pts -= 15.0
            blockers.append(f"कार्येश {PLANET_NAMES_HI[bhavesh]} सूर्य के निकट होने से अस्त है; उपाय द्वारा इसे तेज प्रदान करना आवश्यक है।")

        # C. Debilitation without Neechabhanga
        sthan_info = balabal_results.get(bhavesh, {}).get("sthan_bala", {})
        if sthan_info.get("key") == "NEECH":
            yoga_pts -= 18.0
            blockers.append(f"कार्येश {PLANET_NAMES_HI[bhavesh]} नीच राशि में निर्बल है; कार्य में बाधा व ऊर्जा क्षय का संकेत है।")

        # D. Malefic Graha Drishti on Target Bhava or Bhavesh
        for malefic in ["Saturn", "Mars", "Rahu", "Ketu"]:
            if malefic == bhavesh or malefic == primary_karaka:
                continue
            m_house = houses_map.get(malefic, 1)
            m_targets = get_graha_drishti_target_houses(malefic, m_house)
            if t_bhava in m_targets or bhavesh_house in m_targets:
                pts_ded = 10.0 if malefic in ["Saturn", "Rahu"] else 8.0
                yoga_pts -= pts_ded
                blockers.append(
                    f"{PLANET_NAMES_HI[malefic]} भाव {m_house} से अपनी विशेष दृष्टि द्वारा लक्षित भाव {t_bhava} अथवा भावेश को पीड़ित कर रहा है (-{int(pts_ded)} अंक)।"
                )

        # E. Lal Kitab Soya Hua / Manda
        bhavesh_lk = planet_analysis.get(bhavesh, {})
        if bhavesh_lk.get("is_sleeping"):
            yoga_pts -= 12.0
            blockers.append(f"लाल किताब अनुसार {PLANET_NAMES_HI[bhavesh]} सोया हुआ है; संबंधित वस्तु स्थापित कर जगाना आवश्यक है।")
        if bhavesh_lk.get("status") == "MANDA":
            yoga_pts -= 10.0
            blockers.append(f"लाल किताब अनुसार {PLANET_NAMES_HI[bhavesh]} का फल मंदा है; पारंपरिक परहेज़ अनिवार्य है।")

        final_yoga_score = round(max(10.0, min(98.0, yoga_pts)), 1)

        # Verdict
        if final_yoga_score >= 75.0:
            verdict_hi = "पूर्ण कार्यसिद्धि योग (Full Success Yoga)"
            verdict_en = "Promised & Strong Success"
            verdict_class = "success-full"
        elif final_yoga_score >= 50.0:
            verdict_hi = "प्रयास व उपाय से सिद्धि (Success with Effort)"
            verdict_en = "Moderate Success with Effort"
            verdict_class = "success-moderate"
        else:
            verdict_hi = "बाधा व विलंब योग (Challenging / Delay)"
            verdict_en = "Challenging / Needs Remedies"
            verdict_class = "success-challenging"

        # Activation Trigger
        activation_hi = (
            f"{PLANET_NAMES_HI[bhavesh]} अथवा {PLANET_NAMES_HI[primary_karaka]} की दशा-अंतर्दशा "
            f"एवं गुरु के भाव {t_bhava} अथवा भाव {bhavesh_house} पर शुभ गोचर के समय यह योग पूर्ण फलित होगा।"
        )

        yogas_report[goal_key] = {
            "goal_key": goal_key,
            "title_hi": domain["title_hi"],
            "title_en": domain["title_en"],
            "target_bhava": t_bhava,
            "bhavesh": bhavesh,
            "bhavesh_hi": PLANET_NAMES_HI[bhavesh],
            "bhavesh_house": bhavesh_house,
            "bhavesh_score": bhavesh_score,
            "primary_karaka": primary_karaka,
            "primary_karaka_hi": PLANET_NAMES_HI[primary_karaka],
            "yoga_score": final_yoga_score,
            "verdict_hi": verdict_hi,
            "verdict_en": verdict_en,
            "verdict_class": verdict_class,
            "formed_yogas": formed_yogas,
            "blockers": blockers,
            "activation_trigger": activation_hi,
            "targeted_remedy": {
                "upay_hi": domain["default_upay"],
                "parhez_hi": domain["parhez"],
            },
        }

    return yogas_report


def build_balabal_and_yoga_report(
    chart: dict[str, Any],
    planet_analysis: dict[str, Any],
) -> dict[str, Any]:
    """
    Build master report containing:
    1. 9-Planet Composite Balabal Breakdown
    2. Karya Siddhi Yogas & Panchadha Sambandh for 8 Life Domains
    """
    balabal = calculate_composite_balabal(chart, planet_analysis)
    yogas = evaluate_karya_siddhi_yogas(chart, balabal, planet_analysis)

    # Average strength summary
    avg_score = round(sum(p["composite_score"] for p in balabal.values()) / 9.0, 1)

    strongest_planet = max(balabal.values(), key=lambda x: x["composite_score"])
    weakest_planet = min(balabal.values(), key=lambda x: x["composite_score"])

    return {
        "balabal": balabal,
        "karya_siddhi_yogas": yogas,
        "summary": {
            "average_balabal": avg_score,
            "strongest_planet": strongest_planet["planet"],
            "strongest_planet_hi": strongest_planet["planet_hi"],
            "strongest_score": strongest_planet["composite_score"],
            "weakest_planet": weakest_planet["planet"],
            "weakest_planet_hi": weakest_planet["planet_hi"],
            "weakest_score": weakest_planet["composite_score"],
        },
    }
