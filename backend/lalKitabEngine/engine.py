import json
from itertools import combinations
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from balabal_yoga_engine import (
    GRAHA_DRISHTI_OFFSETS,
    get_graha_drishti_target_houses,
    calculate_graha_drishti_details,
    _vedic_graha_aspects_and_clashes,
)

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

PAKKA_GHAR = {
    "Sun": 1,
    "Moon": 4,
    "Mars": 3,
    "Mercury": 1,
    "Jupiter": 2,
    "Venus": 7,
    "Saturn": 8,
    "Rahu": 12,
    "Ketu": 6,
}

UCHCH_GHAR = {
    "Sun": 1,
    "Moon": 2,
    "Mars": 10,
    "Mercury": 6,
    "Jupiter": 4,
    "Venus": 12,
    "Saturn": 7,
    "Rahu": 3,
    "Ketu": 9,
}

NEECH_GHAR = {
    planet: ((house + 5) % 12) + 1
    for planet, house in UCHCH_GHAR.items()
}

KAAL_PURUSH_HOUSES = {
    1: {"sign": "Aries", "lord": "Mars"},
    2: {"sign": "Taurus", "lord": "Venus"},
    3: {"sign": "Gemini", "lord": "Mercury"},
    4: {"sign": "Cancer", "lord": "Moon"},
    5: {"sign": "Leo", "lord": "Sun"},
    6: {"sign": "Virgo", "lord": "Mercury"},
    7: {"sign": "Libra", "lord": "Venus"},
    8: {"sign": "Scorpio", "lord": "Mars"},
    9: {"sign": "Sagittarius", "lord": "Jupiter"},
    10: {"sign": "Capricorn", "lord": "Saturn"},
    11: {"sign": "Aquarius", "lord": "Saturn"},
    12: {"sign": "Pisces", "lord": "Jupiter"},
}

HOUSE_LORDS = {
    house: details["lord"]
    for house, details in KAAL_PURUSH_HOUSES.items()
}

CHAKKAR_BLOCKS = (
    (1, 6, "Saturn"),
    (7, 12, "Rahu"),
    (13, 15, "Ketu"),
    (16, 21, "Jupiter"),
    (22, 23, "Sun"),
    (24, 24, "Moon"),
    (25, 27, "Venus"),
    (28, 33, "Mars"),
    (34, 35, "Mercury"),
)

HOUSE_ASPECTS = {
    1: (7,),
    2: (6,),
    3: (9, 11),
    4: (10,),
    5: (9, 11),
    6: (12,),
    7: (1,),
    8: (2,),
    9: (3, 5),
    10: (4,),
    11: (3, 5),
    12: (6, 8),
}

FRIENDS = {
    "Sun": {"Moon", "Mars", "Jupiter"},
    "Moon": {"Sun", "Mercury"},
    "Mars": {"Sun", "Moon", "Jupiter"},
    "Mercury": {"Sun", "Venus"},
    "Jupiter": {"Sun", "Moon", "Mars"},
    "Venus": {"Mercury", "Saturn"},
    "Saturn": {"Mercury", "Venus"},
}

ENEMIES = {
    "Sun": {"Venus", "Saturn"},
    "Moon": set(),
    "Mars": {"Mercury"},
    "Mercury": {"Moon"},
    "Jupiter": {"Mercury", "Venus"},
    "Venus": {"Sun", "Moon"},
    "Saturn": {"Sun", "Moon", "Mars"},
}

LAL_KITAB_ASPECT_FRIENDS = {
    "Sun": {"Moon", "Mars", "Jupiter"},
    "Moon": {"Sun", "Mercury"},
    "Mars": {"Sun", "Moon", "Jupiter"},
    "Mercury": {"Sun", "Venus", "Rahu"},
    "Jupiter": {"Sun", "Moon", "Mars"},
    "Venus": {"Mercury", "Saturn", "Ketu"},
    "Saturn": {"Mercury", "Venus", "Rahu"},
    "Rahu": {"Mercury", "Venus", "Saturn"},
    "Ketu": {"Venus", "Saturn"},
}

LAL_KITAB_ASPECT_ENEMIES = {
    "Sun": {"Venus", "Saturn", "Rahu", "Ketu"},
    "Moon": {"Rahu", "Ketu"},
    "Mars": {"Mercury", "Ketu", "Rahu"},
    "Mercury": {"Moon"},
    "Jupiter": {"Mercury", "Venus", "Rahu"},
    "Venus": {"Sun", "Moon", "Rahu"},
    "Saturn": {"Sun", "Moon", "Mars"},
    "Rahu": {"Sun", "Moon", "Mars"},
    "Ketu": {"Moon", "Mars", "Sun"},
}


def _planet_afflicts_house(
    positions: dict[str, dict[str, Any]],
    planet: str,
    house: int,
) -> bool:
    planet_house = positions[planet]["house"]
    return (
        planet_house == house
        or frozenset((planet_house, house)) in _OPPOSITE_HOUSE_PAIRS
        or house in HOUSE_ASPECTS[planet_house]
    )


RIN_RULES = {
    "Pitru Rin": {
        "condition": "Sun, Venus, or Rahu is in house 1, 4, 5, or 9 and Saturn or Ketu conjoins, aspects, or opposes that placement.",
        "family_remedy": "Choose one consistent act of service or charity in the family's name and keep a respectful record of the commitment.",
        "evaluate": lambda p: (
            any(
                p[planet]["house"] in {1, 4, 5, 9}
                and any(_planet_afflicts_house(p, afflictor, p[planet]["house"]) for afflictor in ("Saturn", "Ketu"))
                for planet in ("Sun", "Venus", "Rahu")
            )
            or (
                p["Sun"]["house"] in {1, 4, 5, 9}
                and any(
                    _planet_afflicts_house(p, afflictor, p["Sun"]["house"]) or p[afflictor]["house"] in {5, 9}
                    for afflictor in ("Saturn", "Ketu")
                )
            )
        ),
    },
    "Matru Rin": {
        "condition": "Moon is in house 4 while Saturn, Rahu, or Ketu conjoins, aspects, or opposes Moon or afflicts house 4.",
        "family_remedy": "Support a caregiver or family member through a practical, agreed act of care; keep boundaries and consent central.",
        "evaluate": lambda p: p["Moon"]["house"] == 4 and any(
            _planet_afflicts_house(p, planet, 4) or p[planet]["house"] in {4, 8, 10}
            for planet in ("Saturn", "Rahu", "Ketu")
        ),
    },
    "Stri Rin": {
        "condition": "Venus or Mercury is in house 2, 6, 7, 8, or 9 and Rahu, Ketu, Sun, or Moon conjoins, aspects, or opposes that placement.",
        "family_remedy": "Practice fairness and mutual respect in relationships; support a women-led community organization if freely chosen.",
        "evaluate": lambda p: any(
            p[benefic]["house"] in {2, 6, 7, 8, 9}
            and (
                any(_planet_afflicts_house(p, afflictor, p[benefic]["house"]) for afflictor in ("Rahu", "Ketu", "Sun", "Moon"))
                or p[benefic]["house"] in {6, 8}
            )
            for benefic in ("Venus", "Mercury")
        ),
    },
    "Bhratri Rin": {
        "condition": "Mars or the 3rd-house themes are afflicted by Mercury or Ketu, especially through houses 1, 3, or 8.",
        "family_remedy": "Resolve sibling or peer disputes through calm, direct communication; offer practical help only when it is welcome.",
        "evaluate": lambda p: any(
            _planet_afflicts_house(p, afflictor, p["Mars"]["house"])
            for afflictor in ("Mercury", "Ketu")
        ) or any(
            _planet_afflicts_house(p, afflictor, 3)
            for afflictor in ("Mercury", "Ketu")
        ) or p["Mars"]["house"] in {1, 3, 8},
    },
    "Kanya Rin": {
        "condition": "Mercury or Venus is in house 6 or 8 and shares that house with Saturn, Rahu, or Ketu.",
        "family_remedy": "Support education or skills development through a reputable, consent-based community program; avoid making promises on another person's behalf.",
        "evaluate": lambda p: any(
            p[benefic]["house"] in {6, 8}
            and any(
                p[afflictor]["house"] == p[benefic]["house"] or _planet_afflicts_house(p, afflictor, p[benefic]["house"])
                for afflictor in ("Saturn", "Rahu", "Ketu")
            )
            for benefic in ("Mercury", "Venus")
        ),
    },
    "Agyat Rin": {
        "condition": "Ketu is in house 8 or 12, or both Rahu and Saturn occupy houses 8 or 12.",
        "family_remedy": "Choose a modest, non-harmful act of service without expecting a return; do not make health, legal, or financial decisions based on this indicator.",
        "evaluate": lambda p: p["Ketu"]["house"] in {8, 12} or (
            p["Rahu"]["house"] in {8, 12} and p["Saturn"]["house"] in {8, 12}
        ),
    },
}

RIN_RULESET_VERSION = "common-house-combination-v1.3"
RIN_RULESET_NOTICE = (
    "Rin indicators use the Common Lal Kitab House-Combination Profile v1.3. "
    "The matched planet-house conditions are shown with each result. Editions and "
    "practitioners differ; these are reflective indicators, not a universal diagnosis."
)
INTERACTION_RULESET_NOTICE = {
    "en": (
        "Full house aspects follow this app's versioned Lal Kitab profile. "
        "The 50% and 25% support weights are explicit interpretive conventions, "
        "not a claim that all editions use identical percentages."
    ),
    "hi": (
        "पूर्ण भाव-दृष्टि इस ऐप की संस्करणित लाल किताब नियम-प्रोफ़ाइल पर आधारित है। "
        "50% और 25% सहयोग के मान स्पष्ट व्याख्यात्मक परंपराएं हैं; सभी संस्करणों में "
        "एक जैसे प्रतिशत होने का दावा नहीं है।"
    ),
}
RIN_LOCALIZED = {
    "Pitru Rin": {
        "name": "पितृ ऋण",
        "symptoms": "परिवार की जिम्मेदारियों, मार्गदर्शन या पिता-पक्ष से जुड़े अधूरे दायित्वों पर ध्यान देने का संकेत।",
        "remedy": "परिवार की सहमति से सेवा या दान का एक छोटा, नियमित कार्य चुनें और बिना दोषारोपण के उसे निभाएँ।",
    },
    "Matru Rin": {
        "name": "मातृ ऋण",
        "symptoms": "देखभाल, घरेलू संतुलन या भावनात्मक सहयोग से जुड़े पारिवारिक दायित्वों की समीक्षा का संकेत।",
        "remedy": "किसी देखभालकर्ता की सहमति और सीमाओं का सम्मान करते हुए व्यावहारिक सहयोग दें।",
    },
    "Stri Rin": {
        "name": "स्त्री ऋण",
        "symptoms": "संबंधों में निष्पक्षता, सम्मान और साझा जिम्मेदारी को मजबूत करने का संकेत।",
        "remedy": "संबंधों में सम्मानजनक व्यवहार रखें; स्वेच्छा से किसी विश्वसनीय महिला-नेतृत्व वाले सामुदायिक कार्य में सहयोग दें।",
    },
    "Bhratri Rin": {
        "name": "भ्रातृ ऋण",
        "symptoms": "भाई-बहन या सहकर्मियों के साथ संवाद और साझा जिम्मेदारियों को सुधारने का संकेत।",
        "remedy": "विवाद को शांत संवाद से सुलझाएँ और केवल स्वागतयोग्य व्यावहारिक मदद दें।",
    },
    "Kanya Rin": {
        "name": "कन्या ऋण",
        "symptoms": "शिक्षा, कौशल और युवा सदस्यों की स्वायत्तता का सम्मान करने पर ध्यान देने का संकेत।",
        "remedy": "विश्वसनीय सामुदायिक कार्यक्रम में शिक्षा या कौशल-विकास हेतु स्वेच्छा से सहयोग दें।",
    },
    "Agyat Rin": {
        "name": "अज्ञात ऋण",
        "symptoms": "अधूरे दायित्वों और बिना अपेक्षा की गई सेवा पर विचार करने का संकेत; इसे निश्चित कारण न मानें।",
        "remedy": "बिना प्रतिफल की अपेक्षा एक सुरक्षित, छोटा सेवा-कार्य चुनें; स्वास्थ्य, कानूनी या वित्तीय निर्णय इससे न लें।",
    },
}
RIN_TRIGGER_HOUSES = {
    "Pitru Rin": {5, 9, 12},
    "Matru Rin": {4, 8},
    "Stri Rin": {6, 8, 12},
    "Bhratri Rin": {3, 6, 8},
    "Kanya Rin": {6, 8},
    "Agyat Rin": {8, 12},
}
RIN_PLANETS = {
    "Pitru Rin": {"Sun", "Jupiter", "Saturn", "Rahu", "Ketu"},
    "Matru Rin": {"Moon", "Saturn", "Rahu", "Ketu"},
    "Stri Rin": {"Venus", "Saturn", "Rahu", "Ketu"},
    "Bhratri Rin": {"Mars", "Saturn", "Ketu"},
    "Kanya Rin": {"Mercury", "Venus", "Saturn", "Rahu", "Ketu"},
    "Agyat Rin": {"Rahu", "Saturn", "Ketu"},
}

_RULE_PATH = Path(__file__).resolve().parents[1] / "lal_kitab_rules.json"


def _sanitize_rule_strings(value: Any) -> Any:
    """Clean known encoding apostrophe artifacts across rule text entries."""
    if isinstance(value, str):
        return value.replace("person?s", "person's")
    if isinstance(value, list):
        return [_sanitize_rule_strings(item) for item in value]
    if isinstance(value, dict):
        return {k: _sanitize_rule_strings(v) for k, v in value.items()}
    return value


def _load_rules() -> dict[str, Any]:
    with _RULE_PATH.open(encoding="utf-8") as rule_file:
        database = _sanitize_rule_strings(json.load(rule_file))
    rules = database.get("planet_house_rules")
    if not isinstance(rules, dict):
        raise ValueError(f"Rule database has no planet_house_rules object: {_RULE_PATH}")

    expected_planets = set(PLANETS)
    if set(rules) != expected_planets:
        raise ValueError("Rule database must contain exactly the nine classical planets.")
    rin_rules = database.get("karmic_rin_rules")
    expected_rins = {"pitru", "matru", "stri", "bhratri", "kanya", "agyat"}
    if not isinstance(rin_rules, list) or {item.get("id") for item in rin_rules} != expected_rins:
        raise ValueError("Rule database must contain all six structured karmic Rin rules.")
    for rin in rin_rules:
        if not {"en", "hi"}.issubset(rin.get("trigger_condition", {})) or not {"en", "hi"}.issubset(rin.get("fal_and_symptoms", {})):
            raise ValueError(f"Incomplete bilingual Rin rule: {rin.get('id')}.")
        remedies = rin.get("three_easy_remedies")
        if not isinstance(remedies, list) or len(remedies) != 3 or any(
            not {"en", "hi"}.issubset(remedy.get("upay", {}))
            or not {"en", "hi"}.issubset(remedy.get("parhez", {}))
            for remedy in remedies
        ):
            raise ValueError(f"Every Rin rule must provide three bilingual Upay/Parhez pairs: {rin.get('id')}.")
    for planet in PLANETS:
        houses = rules[planet]
        if set(houses) != {str(house) for house in range(1, 13)}:
            raise ValueError(f"Rule database must contain houses 1-12 for {planet}.")
        for house, entry in houses.items():
            if not isinstance(entry.get("life_predictions"), dict) or set(
                entry["life_predictions"]
            ) != {"career_business", "wealth_property", "health", "family_marriage"}:
                raise ValueError(f"Incomplete predictions for {planet} in house {house}.")
            if set(entry.get("remedies", {})) != {"SHUBH", "MANDA", "SLEEPING"}:
                raise ValueError(f"Incomplete state remedies for {planet} in house {house}.")
            if not all(
                isinstance(text, str) and text.strip()
                for text in entry["life_predictions"].values()
            ):
                raise ValueError(f"Empty prediction for {planet} in house {house}.")
            for state, remedy in entry["remedies"].items():
                required = {
                    "type",
                    "action",
                    "friendly_planet",
                    "execution",
                    "environmental_safety",
                }
                if not required.issubset(remedy) or any(
                    not isinstance(remedy[key], str) or not remedy[key].strip()
                    for key in required
                ):
                    raise ValueError(
                        f"Incomplete {state} remedy for {planet} in house {house}."
                    )
            if not entry.get("parhez"):
                raise ValueError(f"Missing Parhez for {planet} in house {house}.")
            localized = entry.get("localized")
            if not isinstance(localized, dict) or set(localized) != {"en", "hi"}:
                raise ValueError(f"Missing English/Hindi rule text for {planet} in house {house}.")
            for language in ("en", "hi"):
                localized_entry = localized[language]
                if not localized_entry.get("kya_kahta_hai"):
                    raise ValueError(f"Missing core meaning for {planet} in house {house}.")
                if set(localized_entry.get("kya_hoga", {})) != {
                    "career_business", "wealth_property", "health", "family_marriage"
                }:
                    raise ValueError(f"Incomplete localized life outcomes for {planet} in house {house}.")
                if set(localized_entry.get("remedies", {})) != {"SHUBH", "MANDA", "SLEEPING"}:
                    raise ValueError(f"Incomplete localized remedies for {planet} in house {house}.")
    return database


RULE_DATABASE = _load_rules()
REMEDY_GUIDELINES = RULE_DATABASE["remedy_guidelines"]

PLANETARY_MATURITY_AGES = {
    "Jupiter": 16,
    "Sun": 22,
    "Moon": 24,
    "Venus": 25,
    "Mars": 28,
    "Mercury": 32,
    "Saturn": 36,
    "Rahu": 42,
    "Ketu": 48,
}


def build_planetary_period_report(
    natal_analysis: dict[str, dict[str, Any]],
    annual_analysis: dict[str, dict[str, Any]],
    running_age: int,
    active_lords: tuple[str, ...],
) -> dict[str, Any]:
    """Synthesize Dasha-lord readings from the loaded Lal Kitab house rules."""
    planet_profiles: dict[str, dict[str, Any]] = {}
    for planet in PLANETS:
        planet_profiles[planet] = {}
        for chart_name, analysis in (
            ("janam", natal_analysis),
            ("varshphal", annual_analysis),
        ):
            item = analysis[planet]
            entry = RULE_DATABASE["planet_house_rules"][planet][str(item["house"])]
            state_key = "SHUBH" if item["status"] == "DHARMI" else item["status"]
            remedy_key = "SLEEPING" if state_key == "SLEEPING" else state_key
            remedy = entry["remedies"][remedy_key]
            planet_profiles[planet][chart_name] = {
                "status": item["status"],
                "house": item["house"],
                "pakka_ghar": item["pakka_ghar"],
                "life_predictions": entry["life_predictions"],
                "localized": entry["localized"],
                "conditional_triggers": item["conditional_triggers"],
                "upay": {
                    "type": remedy["type"],
                    "action": remedy["action"],
                    "execution": remedy["execution"],
                    "environmental_safety": remedy["environmental_safety"],
                },
                "parhez": entry["parhez"],
            }

    maturity = [
        {
            "planet": planet,
            "age": age,
            "status": "MATURED" if running_age >= age else "UPCOMING",
            "years_until": max(0, age - running_age),
            "interpretation": (
                "Traditional maturity may bring more conscious expression of this planet's themes; "
                "it does not remove affliction or guarantee a yoga or result."
                if running_age >= age
                else "This is a traditional maturity milestone, not a prediction; choices and circumstances remain important."
            ),
        }
        for planet, age in sorted(
            PLANETARY_MATURITY_AGES.items(), key=lambda item: item[1]
        )
    ]
    return {
        "running_age": running_age,
        "milestones": maturity,
        "planet_profiles": planet_profiles,
        "active_lords": list(active_lords),
        "ruleset_version": RIN_RULESET_VERSION,
        "remedy_duration_days": 43,
        "remedy_guidelines": REMEDY_GUIDELINES,
        "interpretation_notice": RULE_DATABASE["interpretation_notice"],
    }


def build_transit_lal_kitab_overlay(
    transits: dict[str, dict[str, Any]],
    natal_positions: dict[str, dict[str, Any]],
    natal_analysis: dict[str, dict[str, Any]],
    varshphal_positions: dict[str, dict[str, Any]],
    varshphal_analysis: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Apply this app's explicit house/status profile to live transit placements."""
    planet_transits: list[dict[str, Any]] = []
    transit_remedies: list[dict[str, Any]] = []
    sensitive_planets = {"Sun", "Moon", "Venus", "Jupiter"}
    activating_planets = {"Jupiter", "Sun", "Mars"}

    for planet in PLANETS:
        transit = transits[planet]
        janam_house = transit["janam_house"]
        varshphal_house = transit["varshphal_house"]
        same_varshphal_house = varshphal_positions[planet]["house"] == varshphal_house
        natal_overlaps = sorted(
            natal_planet
            for natal_planet in PLANETS
            if natal_positions[natal_planet]["house"] == janam_house
        )
        double_triggers = []
        if same_varshphal_house:
            double_triggers.append({
                "type": "VARSHAPHAL_HOUSE_REPEAT",
                "house": varshphal_house,
                "description": "Transit occupies the same house as this planet's active Varshphal placement.",
            })
        for natal_planet in natal_overlaps:
            double_triggers.append({
                "type": "NATAL_HOUSE_OVERLAP",
                "natal_planet": natal_planet,
                "house": janam_house,
                "description": f"Transit occupies the natal house containing {natal_planet}.",
            })

        takkar_targets = sorted(
            natal_planet
            for natal_planet in natal_overlaps
            if natal_planet in sensitive_planets
            and (
                natal_planet in ENEMIES.get(planet, set())
                or planet in ENEMIES.get(natal_planet, set())
            )
        )
        jagana_targets = []
        if planet in activating_planets:
            activated_houses = set(HOUSE_ASPECTS[janam_house]) | {janam_house}
            jagana_targets = sorted(
                natal_planet
                for natal_planet in PLANETS
                if natal_analysis[natal_planet]["status"] == "SLEEPING"
                and natal_positions[natal_planet]["house"] in activated_houses
            )

        natal_status = natal_analysis[planet]["status"]
        entry = RULE_DATABASE["planet_house_rules"][planet][str(janam_house)]
        state_key = "SHUBH" if natal_status == "DHARMI" else natal_status
        remedy_key = "SLEEPING" if state_key == "SLEEPING" else state_key
        remedy = entry["remedies"][remedy_key]
        triggers = []
        if double_triggers:
            triggers.append("DOUBLE_TRIGGER")
        if takkar_targets:
            triggers.append("TAKKAR")
        if jagana_targets:
            triggers.append("JAGANA")

        item = {
            **transit,
            "double_trigger": bool(double_triggers),
            "double_trigger_details": double_triggers,
            "takkar_targets": takkar_targets,
            "jagana_targets": jagana_targets,
            "lal_kitab_impact": {
                "janam_status": natal_status,
                "janam_house": janam_house,
                "varshphal_house": varshphal_house,
                "varshphal_status": varshphal_analysis[planet]["status"],
                "triggers": triggers,
                "ruleset_version": RIN_RULESET_VERSION,
            },
            "localized": {
                language: {
                    "upay": entry["localized"][language]["remedies"][remedy_key],
                    "parhez": entry["localized"][language]["parhez"],
                }
                for language in ("en", "hi")
            },
        }
        planet_transits.append(item)
        if triggers:
            transit_remedies.append({
                "transiting_planet": planet,
                "house": janam_house,
                "trigger_types": triggers,
                "upay": {
                    "type": remedy["type"],
                    "action": remedy["action"],
                    "execution": remedy["execution"],
                    "environmental_safety": remedy["environmental_safety"],
                },
                "parhez": entry["parhez"],
                "localized": {
                    language: item["localized"][language]
                    for language in ("en", "hi")
                },
                "ruleset_version": RIN_RULESET_VERSION,
                "duration_days": 43,
                "optional": True,
            })
    transit_remedies.sort(
        key=lambda item: (
            0 if "TAKKAR" in item["trigger_types"] else 1,
            PLANETS.index(item["transiting_planet"]),
        )
    )
    return {
        "planet_transits": planet_transits,
        "transit_remedies": transit_remedies,
        "ruleset_version": RIN_RULESET_VERSION,
    }


def _validate_positions(positions: dict[str, dict[str, Any]]) -> None:
    missing = set(PLANETS) - set(positions)
    if missing:
        raise ValueError(f"Missing classical planetary positions: {', '.join(sorted(missing))}")
    for planet in PLANETS:
        house = positions[planet].get("house")
        if not isinstance(house, int) or not 1 <= house <= 12:
            raise ValueError(f"{planet} must have an integer house from 1 to 12.")


def _aspects(positions: dict[str, dict[str, Any]]) -> dict[str, dict[str, list[str]]]:
    result: dict[str, dict[str, list[str]]] = {}
    for planet in PLANETS:
        house = positions[planet]["house"]
        targets = HOUSE_ASPECTS[house]
        result[planet] = {
            "houses": list(targets),
            "planets": sorted(
                other
                for other in PLANETS
                if other != planet and positions[other]["house"] in targets
            ),
        }
    return result


def _dharmi_reason(planet: str, house: int, co_tenants: list[str]) -> str | None:
    if planet in {"Rahu", "Ketu"} and (house == 4 or "Moon" in co_tenants):
        return "Rahu or Ketu is in house 4 or conjoined with Moon."
    if planet == "Saturn" and (house == 11 or "Jupiter" in co_tenants):
        return "Saturn is in house 11 or conjoined with Jupiter."
    return None


def _adharmi_reason(planet: str, house: int, co_tenants: list[str]) -> str | None:
    if planet in {"Rahu", "Ketu", "Saturn"} and house == 9:
        return f"{planet} is placed in house 9."
    if planet == "Jupiter" and any(
        tenant in {"Rahu", "Ketu", "Saturn"} for tenant in co_tenants
    ):
        return "Jupiter is conjoined with Rahu, Ketu, or Saturn."
    if planet in {"Rahu", "Ketu", "Saturn"} and "Jupiter" in co_tenants:
        return f"{planet} is conjoined with Jupiter."
    return None


def _analyze_planets(
    positions: dict[str, dict[str, Any]],
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, list[str]]]]:
    aspects = _aspects(positions)
    occupied: dict[int, list[str]] = {house: [] for house in range(1, 13)}
    for planet in PLANETS:
        occupied[positions[planet]["house"]].append(planet)

    analysis: dict[str, dict[str, Any]] = {}
    for planet in PLANETS:
        house = positions[planet]["house"]
        co_tenants = sorted(name for name in occupied[house] if name != planet)
        house_lord = HOUSE_LORDS[house]
        friends = sorted(name for name in co_tenants if name in FRIENDS.get(planet, set()))
        enemies = sorted(name for name in co_tenants if name in ENEMIES.get(planet, set()))
        owns_house = house_lord == planet
        if owns_house:
            lord_relation = "own"
        elif house_lord in FRIENDS.get(planet, set()):
            lord_relation = "friend"
        elif house_lord in ENEMIES.get(planet, set()):
            lord_relation = "enemy"
        else:
            lord_relation = "neutral"

        adjacent_houses = {(house - 2) % 12 + 1, house % 12 + 1}
        adjacent_empty = all(not occupied[neighbor] for neighbor in adjacent_houses)
        isolated_by_aspects = (
            not aspects[planet]["planets"]
            and not any(
                planet in aspects[other]["planets"]
                for other in PLANETS
                if other != planet
            )
        )
        sleeping = (
            house != PAKKA_GHAR[planet]
            and isolated_by_aspects
            and adjacent_empty
        )
        dharmi_reason = _dharmi_reason(planet, house, co_tenants)
        adharmi_reason = _adharmi_reason(planet, house, co_tenants)
        blind_neighbors = sorted(
            other
            for other in PLANETS
            if other != planet
            and other in ENEMIES.get(planet, set())
            and (
                positions[other]["house"] == house
                or frozenset((house, positions[other]["house"])) in _OPPOSITE_HOUSE_PAIRS
                or positions[other]["house"] in HOUSE_ASPECTS[house]
            )
        )
        bali = house == UCHCH_GHAR[planet]
        pakka_ghar = house == PAKKA_GHAR[planet]
        if dharmi_reason:
            status = "DHARMI"
        elif sleeping:
            status = "SLEEPING"
        elif house == NEECH_GHAR[planet] or enemies or lord_relation == "enemy":
            status = "MANDA"
        else:
            status = "SHUBH"

        analysis[planet] = {
            "house": house,
            "pakka_ghar": PAKKA_GHAR[planet],
            "is_pakka_ghar": pakka_ghar,
            "uchch_ghar": UCHCH_GHAR[planet],
            "neech_ghar": NEECH_GHAR[planet],
            "is_bali": bali,
            "is_andha": bool(blind_neighbors),
            "andha_planets": blind_neighbors,
            "house_lord": house_lord,
            "kaal_purush_sign": KAAL_PURUSH_HOUSES[house]["sign"],
            "house_lord_relation": lord_relation,
            "owns_house": owns_house,
            "co_tenants": co_tenants,
            "friendly_conjunctions": friends,
            "enemy_conjunctions": enemies,
            "aspects": aspects[planet],
            "is_sleeping": sleeping,
            "sleeping_aspect_isolated": isolated_by_aspects,
            "sleeping_adjacent_houses_empty": adjacent_empty,
            "sleeping_awakening_trigger": {
                **SLEEPING_AWAKENING_TRIGGERS[planet],
                "should_apply": sleeping,
            },
            "is_dharmi": bool(dharmi_reason),
            "is_manda": status == "MANDA",
            "dharmi_override": bool(dharmi_reason),
            "dharmi_reason": dharmi_reason,
            "adharmi_override": bool(adharmi_reason),
            "adharmi_reason": adharmi_reason,
            "status": status,
            "localized_badges": [
                {
                    "code": code,
                    "en": labels[0],
                    "hi": labels[1],
                }
                for code, enabled, labels in (
                    ("PAKKA_GHAR", pakka_ghar, ("Pakka Ghar", "पक्का घर")),
                    ("BALI", bali, ("Bali", "बली")),
                    ("ANDHA_GRAH", bool(blind_neighbors), ("Andha Grah", "अंधा ग्रह")),
                    ("SLEEPING", sleeping, ("Sleeping", "सोया हुआ")),
                    ("DHARMI", bool(dharmi_reason), ("Dharmi", "धर्मी")),
                    ("MANDA", status == "MANDA", ("Manda", "मन्द")),
                )
                if enabled
            ],
        }
        analysis[planet]["conditional_triggers"] = _localized_condition_evidence(
            planet,
            analysis[planet],
        )
        analysis[planet]["graha_drishti"] = calculate_graha_drishti_details(planet, house)
        analysis[planet]["lal_kitab_bhav_drishti"] = {
            "target_houses": list(aspects[planet]["houses"]),
            "summary_hi": f"भाव {house} → भाव {', '.join(map(str, aspects[planet]['houses']))}",
            "summary_en": f"House {house} → House {', '.join(map(str, aspects[planet]['houses']))}",
        }
    return analysis, aspects


SPECIFIC_ASPECT_IMPACTS = {
    frozenset(("Sun", "Saturn")): {
        "en": "Sun-Saturn aspect: Conflict between authority and duty, strain with father or superiors, and career hurdles.",
        "hi": "सूर्य और शनि का दृष्टि-संबंध (सीधी टक्कर): पिता-पुत्र में वैचारिक मतभेद, उच्च अधिकारियों से तनाव, और कार्य में अकारण रुकावट का संकेत।",
    },
    frozenset(("Sun", "Venus")): {
        "en": "Sun-Venus aspect: Friction in relationships, spouse health sensitivity, and vanity vs ego conflicts.",
        "hi": "सूर्य और शुक्र का दृष्टि-संबंध (शत्रु दृष्टि): वैवाहिक जीवन में अहम् का टकराव, जीवनसाथी के स्वास्थ्य में संवेदनशीलता और सुख-साधनों पर तनाव।",
    },
    frozenset(("Sun", "Rahu")): {
        "en": "Sun-Rahu aspect (Grahan clash): Status vulnerability, government or regulatory friction, and deceptive influences.",
        "hi": "सूर्य और राहु का दृष्टि-संबंध (ग्रहण टक्कर): मान-सम्मान में उतार-चढ़ाव, सरकारी व कानूनी कार्यों में उलझन, और गुप्त शत्रुओं से भ्रम।",
    },
    frozenset(("Sun", "Ketu")): {
        "en": "Sun-Ketu aspect: Spiritual detachment, progeny concerns, and spinal or joint stiffness.",
        "hi": "सूर्य और केतु का दृष्टि-संबंध: आत्मिक वैराग्य, संतान पक्ष से गहरी चिंता, और शरीर में हड्डियों या जोड़ों में कमजोरी का संकेत।",
    },
    frozenset(("Sun", "Mars")): {
        "en": "Sun-Mars aspect: Dynamic courage, executive authority, and swift administrative execution.",
        "hi": "सूर्य और मंगल का दृष्टि-संबंध (अत्यंत शुभ मित्र दृष्टि): अद्भुत साहस, पराक्रम, प्रशासनिक प्रभाव और विरोधियों पर विजय की प्राप्ति।",
    },
    frozenset(("Sun", "Mercury")): {
        "en": "Sun-Mercury aspect (Budhaditya synergy): Sharp intellect, business growth, and authoritative standing.",
        "hi": "सूर्य और बुध का दृष्टि-संबंध (बुधादित्य प्रभाव): तेज बुद्धि, व्यापारिक चातुर्य, और समाज व कार्यक्षेत्र में मान-सम्मान की प्राप्ति।",
    },
    frozenset(("Sun", "Jupiter")): {
        "en": "Sun-Jupiter aspect: Spiritual vitality, leadership respect, and administrative favor.",
        "hi": "सूर्य और गुरु का दृष्टि-संबंध (शुभ मित्र दृष्टि): आत्मबल, नेतृत्व क्षमता, सरकारी कार्यों में सहयोग और ज्ञान में निरंतर वृद्धि।",
    },
    frozenset(("Sun", "Moon")): {
        "en": "Sun-Moon aspect (Royal harmony): Mental confidence, parental support, and executive balance.",
        "hi": "सूर्य और चंद्र का दृष्टि-संबंध (राजसी दृष्टि): मानसिक दृढ़ता, माता-पिता का पूर्ण सहयोग और जीवन में आत्मविश्वास की वृद्धि।",
    },
    frozenset(("Moon", "Mars")): {
        "en": "Moon-Mars aspect (Chandra-Mangal momentum): Financial enterprise, courage, and bold progress.",
        "hi": "चंद्र और मंगल का दृष्टि-संबंध (महालक्ष्मी प्रभाव): धन लाभ, साहसिक कार्यों में सफलता और व्यापार में तेजी का संकेत।",
    },
    frozenset(("Moon", "Mercury")): {
        "en": "Moon-Mercury aspect: Sensitive intellect, vacillating thoughts, and emotional communication.",
        "hi": "चंद्र और बुध का दृष्टि-संबंध (अति-भावुक दृष्टि): चंचल मनोभाव, जल्दबाजी में निर्णय बदलने की प्रवृत्ति, और भावुकता में नुकसान का भय।",
    },
    frozenset(("Moon", "Jupiter")): {
        "en": "Moon-Jupiter aspect (Gajakesari effect): Emotional peace, wise counsel, and family harmony.",
        "hi": "चंद्र और गुरु का दृष्टि-संबंध (गजकेसरी प्रभाव): मानसिक शांति, उच्च विवेक, विद्या-ज्ञान में सफलता और पारिवारिक सुख।",
    },
    frozenset(("Moon", "Venus")): {
        "en": "Moon-Venus aspect: Artistic inclination, delicate charm, and domestic luxury.",
        "hi": "चंद्र और शुक्र का दृष्टि-संबंध: कलात्मक सुरुचि, सौम्य व्यवहार, सुख-सुविधाओं का विस्तार और माता-पत्नी में समन्वय।",
    },
    frozenset(("Moon", "Saturn")): {
        "en": "Moon-Saturn aspect (Visha Yoga effect): Mental anxiety, delays, melancholy, and isolation.",
        "hi": "चंद्र और शनि का दृष्टि-संबंध (विष योग प्रभाव): मानसिक अशांति, अनावश्यक चिंता, कार्यों में अनावश्यक विलंब और अकेलापन।",
    },
    frozenset(("Moon", "Rahu")): {
        "en": "Moon-Rahu aspect (Grahan effect): Emotional vulnerability, anxiety, and sleep issues.",
        "hi": "चंद्र और राहु का दृष्टि-संबंध (ग्रहण प्रभाव): मन में घबराहट, अत्यधिक चिंता, और भावनात्मक उतार-चढ़ाव का संकेत।",
    },
    frozenset(("Moon", "Ketu")): {
        "en": "Moon-Ketu aspect: Mental restlessness, unfounded anxiety, and maternal health worries.",
        "hi": "चंद्र और केतु का दृष्टि-संबंध: मानसिक अशांति, अकारण चिंता व वहम, और माता के स्वास्थ्य पर कष्ट का संकेत।",
    },
    frozenset(("Mars", "Mercury")): {
        "en": "Mars-Mercury aspect: Sharp words, impulsive communication, and peer disputes.",
        "hi": "मंगल और बुध का दृष्टि-संबंध: वाणी में कड़वाहट या जल्दबाजी, गलत समझौते, और भाई-बहनों से अनबन का संकेत।",
    },
    frozenset(("Mars", "Jupiter")): {
        "en": "Mars-Jupiter aspect (Guru-Mangal synergy): Righteous valor, protective strength, and unshakeable confidence.",
        "hi": "मंगल और गुरु का दृष्टि-संबंध (गुरु-मंगल योग): धर्म और न्याय के लिए पराक्रम, उच्च मार्गदर्शन और समाज में प्रतिष्ठा।",
    },
    frozenset(("Mars", "Venus")): {
        "en": "Mars-Venus aspect: Intense passions, emotional volatility, and relationship impulses.",
        "hi": "मंगल और शुक्र का दृष्टि-संबंध: तीव्र आकर्षण, प्रेम संबंधों में उतावलापन, और दांपत्य जीवन में संयम की आवश्यकता।",
    },
    frozenset(("Mars", "Saturn")): {
        "en": "Mars-Saturn aspect (Fire-Iron clash): Aggression, accident vulnerability, and workplace friction.",
        "hi": "मंगल और शनि का दृष्टि-संबंध (अग्नि-लोहा टक्कर): अत्यधिक क्रोध, जल्दबाजी में चोट-चपेट का भय, और कार्य में कड़ा संघर्ष।",
    },
    frozenset(("Mars", "Rahu")): {
        "en": "Mars-Rahu aspect (Angarak clash): Volatile temperament, sudden conflicts, and impulsiveness.",
        "hi": "मंगल और राहु का दृष्टि-संबंध (अंगारक टक्कर): अचानक विवाद, रक्त-विकार, क्रोध पर नियंत्रण की कमी और जोखिम भरे कार्यों में हानि।",
    },
    frozenset(("Mars", "Ketu")): {
        "en": "Mars-Ketu aspect: Tactical grit, surgical focus, but accidental rashness.",
        "hi": "मंगल और केतु का दृष्टि-संबंध: गुप्त पराक्रम, शल्य चिकित्सा (सर्जरी) का योग, और जल्दबाजी में चोट से बचाव की आवश्यकता।",
    },
    frozenset(("Mercury", "Jupiter")): {
        "en": "Mercury-Jupiter aspect: Erudite intellect, commercial wisdom, and excellent counsel.",
        "hi": "बुध और गुरु का दृष्टि-संबंध: कुशाग्र बुद्धि, वाणिज्यिक दक्षता, उत्तम सलाहकार क्षमता और ज्ञान का सटीक उपयोग।",
    },
    frozenset(("Mercury", "Venus")): {
        "en": "Mercury-Venus aspect: Charm, persuasive speech, and commercial creativity.",
        "hi": "बुध और शुक्र का दृष्टि-संबंध: आकर्षक व्यक्तित्व, वाक्पटुता, व्यापारिक लाभ और कला-संगीत में रुचि।",
    },
    frozenset(("Mercury", "Saturn")): {
        "en": "Mercury-Saturn aspect: Pragmatic calculation, technical craftsmanship, and cautious diplomacy.",
        "hi": "बुध और शनि का दृष्टि-संबंध: तकनीकी चातुर्य, गहरी गणना, सतर्क कूटनीति, लेकिन नसों व त्वचा में संवेदनशीलता।",
    },
    frozenset(("Mercury", "Rahu")): {
        "en": "Mercury-Rahu aspect: Cunning intellect, speculative risks, and digital or contract deceptions.",
        "hi": "बुध और राहु का दृष्टि-संबंध: चतुर बुद्धि, सट्टेबाजी व ऑनलाइन प्रलोभन से नुकसान, और बातचीत में गलतफहमी का जोखिम।",
    },
    frozenset(("Mercury", "Ketu")): {
        "en": "Mercury-Ketu aspect: Esoteric thinking, ear/throat sensitivity, and speech reticence.",
        "hi": "बुध और केतु का दृष्टि-संबंध: गूढ़ विद्याओं में रुचि, बोलने में संकोच या हकलाहट, और कान-गले के विकारों से सतर्कता।",
    },
    frozenset(("Jupiter", "Venus")): {
        "en": "Jupiter-Venus aspect: Dual-wisdom friction, reconciling material luxuries with ethical principles.",
        "hi": "गुरु और शुक्र का दृष्टि-संबंध (दो गुरुओं की दृष्टि): विद्या और भौतिक विलासिता में सामंजस्य की चुनौती, वैवाहिक जीवन में आदर्शवाद।",
    },
    frozenset(("Jupiter", "Saturn")): {
        "en": "Jupiter-Saturn aspect (Dharma-Karma balance): Steady wisdom, disciplined execution, and long-term dignity.",
        "hi": "गुरु और शनि का दृष्टि-संबंध (धर्म-कर्म संतुलन): स्थिर प्रगति, दूरदर्शी सोच, न्यायप्रियता और दीर्घकालिक मान-सम्मान।",
    },
    frozenset(("Jupiter", "Rahu")): {
        "en": "Jupiter-Rahu aspect (Chandal effect): Misguidance, confusion in major decisions, and misplaced trust.",
        "hi": "गुरु और राहु का दृष्टि-संबंध (चांडाल प्रभाव): निर्णय लेने में भ्रम, गलत सलाह से नुकसान, और विद्या व धर्म में भटकाव का संकेत।",
    },
    frozenset(("Jupiter", "Ketu")): {
        "en": "Jupiter-Ketu aspect: High intuition, spiritual depth, pilgrimages, and philosophical enlightenment.",
        "hi": "गुरु और केतु का दृष्टि-संबंध (परम आध्यात्मिक दृष्टि): उच्च अंतर्ज्ञान, तीर्थ यात्रा, सत्संग और जीवन में गहन वैराग्य व मुक्ति का भाव।",
    },
    frozenset(("Venus", "Saturn")): {
        "en": "Venus-Saturn aspect: Seasoned romance, craft mastery, but delays or restrictions in matrimonial ease.",
        "hi": "शुक्र और शनि का दृष्टि-संबंध: कला-शिल्प में निपुणता, प्रेम में परिपक्वता, परंतु विवाह व भौतिक सुखों में विलंब व अनुशासन।",
    },
    frozenset(("Venus", "Rahu")): {
        "en": "Venus-Rahu aspect: Relationship confusion, extravagance, and superficial temptations.",
        "hi": "शुक्र और राहु का दृष्टि-संबंध: दांपत्य जीवन में गलतफहमियां, अत्यधिक विलासिता में व्यर्थ धन-व्यय, और भटकाव का संकेत।",
    },
    frozenset(("Venus", "Ketu")): {
        "en": "Venus-Ketu aspect: Intuitive depth, creative dedication, and domestic stability.",
        "hi": "शुक्र और केतु का दृष्टि-संबंध: अंतर्ज्ञान, कलात्मक व आध्यात्मिक संतुलन, और दांपत्य सुख का संकेत।",
    },
    frozenset(("Saturn", "Rahu")): {
        "en": "Saturn-Rahu aspect (Shrapit / hidden hurdles): Complex obstacles, mysterious setbacks, and legal scrutiny.",
        "hi": "शनि और राहु का दृष्टि-संबंध (श्रापित / षड्यंत्र दृष्टि): अप्रत्याशित बाधाएं, कानूनी उलझन, और अज्ञात भय से सतर्क रहने की आवश्यकता।",
    },
    frozenset(("Saturn", "Ketu")): {
        "en": "Saturn-Ketu aspect: Austerity, bone/joint care, solitude, and radical career pivots.",
        "hi": "शनि और केतु का दृष्टि-संबंध: एकांतप्रियता, रीढ़ व जोड़ों में कष्ट, वैराग्य, और आजीविका में अचानक बड़े बदलाव का योग।",
    },
    frozenset(("Rahu", "Ketu")): {
        "en": "Rahu-Ketu axis: Karmic realignment, fateful turning points, and inner spiritual awakening.",
        "hi": "राहु और केतु का दृष्टि-संबंध (अक्षीय दृष्टि): जीवन में अप्रत्याशित मोड़, पिछले कर्मों का प्रतिफल, और अंततः आध्यात्मिक जागृति।",
    },
}


def _aspects_and_clashes(
    positions: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    interactions = []
    for source in PLANETS:
        source_house = positions[source]["house"]
        for target in PLANETS:
            if target == source:
                continue
            target_house = positions[target]["house"]
            strength = _ASPECT_SUPPORT_STRENGTH[source_house].get(target_house)
            if strength is None:
                if source_house != target_house:
                    continue
                strength = 50
            clash = (
                target in ENEMIES.get(source, set())
                and (
                    source_house == target_house
                    or frozenset((source_house, target_house)) in _OPPOSITE_HOUSE_PAIRS
                    or strength == 100
                )
            )
            interaction_type = (
                "CLASH" if clash
                else "ASPECT" if strength == 100
                else "BUNIYAD" if strength == 25
                else "SUPPORT"
            )
            source_area = HOUSE_LIFE_AREAS[source_house]
            target_area = HOUSE_LIFE_AREAS[target_house]
            if clash or interaction_type == "CLASH" or target in LAL_KITAB_ASPECT_ENEMIES.get(source, set()) or source in LAL_KITAB_ASPECT_ENEMIES.get(target, set()):
                drishti_quality = "BAD"
            elif target in LAL_KITAB_ASPECT_FRIENDS.get(source, set()) or source in LAL_KITAB_ASPECT_FRIENDS.get(target, set()):
                drishti_quality = "GOOD"
            else:
                drishti_quality = "MEDIUM"
            pair_key = frozenset((source, target))
            if pair_key in SPECIFIC_ASPECT_IMPACTS:
                impact_en = SPECIFIC_ASPECT_IMPACTS[pair_key]["en"]
                impact_hi = SPECIFIC_ASPECT_IMPACTS[pair_key]["hi"]
            elif drishti_quality == "BAD":
                impact_en = f"{source} casts an afflicted aspect on {target}: Stress between {source_area[0].lower()} and {target_area[0].lower()}; practice caution."
                impact_hi = f"{PLANET_HI[source]} ({source}) की {PLANET_HI[target]} ({target}) पर अशुभ दृष्टि / टक्कर: {source_area[1]} और {target_area[1]} में तनाव व रुकावट का संकेत। धैर्य रखें।"
            elif drishti_quality == "GOOD":
                impact_en = f"{source} casts a benefic friendly aspect on {target}: Favorable synergy connecting {source_area[0].lower()} with {target_area[0].lower()}."
                impact_hi = f"{PLANET_HI[source]} ({source}) की {PLANET_HI[target]} ({target}) पर शुभ मित्र दृष्टि: {source_area[1]} से {target_area[1]} में सकारात्मक ऊर्जा व सहयोग की प्राप्ति।"
            else:
                impact_en = f"{source} casts a moderate aspect on {target}: Balanced connection between {source_area[0].lower()} and {target_area[0].lower()}."
                impact_hi = f"{PLANET_HI[source]} ({source}) की {PLANET_HI[target]} ({target}) पर सामान्य दृष्टि: {source_area[1]} और {target_area[1]} में संतुलन बनाए रखें।"

            interactions.append({
                "source_planet": source,
                "source_house": source_house,
                "target_planet": target,
                "target_house": target_house,
                "interaction_type": interaction_type,
                "drishti_category": "LAL_KITAB",
                "strength_percent": strength,
                "drishti_quality": drishti_quality,
                "localized": {
                    "type": {
                        "en": {"ASPECT": "Aspect", "CLASH": "Direct clash", "SUPPORT": "Support", "BUNIYAD": "Buniyad support"}[interaction_type],
                        "hi": {"ASPECT": "दृष्टि", "CLASH": "टक्कर", "SUPPORT": "सहयोग", "BUNIYAD": "बुनियाद सहयोग"}[interaction_type],
                    },
                    "quality": {
                        "en": {"GOOD": "Good / Benefic Aspect", "MEDIUM": "Medium / Support Aspect", "BAD": "Bad / Inimical Aspect & Clash"}[drishti_quality],
                        "hi": {"GOOD": "शुभ / मित्र दृष्टि (Good Aspect)", "MEDIUM": "मध्यम / सामान्य दृष्टि (Medium Aspect)", "BAD": "अशुभ / टक्कर दृष्टि (Bad Aspect)"}[drishti_quality],
                    },
                    "impact": {
                        "en": impact_en,
                        "hi": impact_hi,
                    },
                },
            })
    return interactions


def _conjunctions_and_clashes(
    positions: dict[str, dict[str, Any]],
) -> tuple[dict[str, list[str]], list[dict[str, Any]]]:
    house_occupants = {
        house: sorted(
            planet for planet in PLANETS if positions[planet]["house"] == house
        )
        for house in range(1, 13)
    }
    results = []
    for house, occupants in house_occupants.items():
        if len(occupants) < 2:
            continue
        pair_details = []
        clashes = []
        for first, second in combinations(occupants, 2):
            pair = frozenset((first, second))
            if second in ENEMIES.get(first, set()) or first in ENEMIES.get(second, set()):
                relation = "ENEMY"
                clashes.append(pair)
            elif second in FRIENDS.get(first, set()) and first in FRIENDS.get(second, set()):
                relation = "FRIEND"
            else:
                relation = "NEUTRAL"
            configured = CONJUNCTION_RULES.get(pair)
            if configured:
                kind, impact_en, impact_hi, upay_en, upay_hi, parhez_en, parhez_hi = configured
                classification = kind
            else:
                classification = "CLASH" if relation == "ENEMY" else "BENEFIC"
                impact_en = (
                    f"Combination of {first} and {second} in house {house}: keep balanced habits and clear communication."
                )
                impact_hi = (
                    f"भाव {house} में {PLANET_HI[first]} ({first}) और {PLANET_HI[second]} ({second}) की युति: दोनों ग्रहों के प्रभाव को संतुलित रखें और स्पष्ट संवाद अपनाएँ।"
                )
                upay_en = f"For 43 days, practice patience and balanced habits relating to {first} and {second}."
                upay_hi = f"43 दिन तक {PLANET_HI[first]} और {PLANET_HI[second]} से जुड़े गुणों—धैर्य और संतुलन—का अभ्यास करें।"
                parhez_en = "Avoid blame, coercion, or impulsive decisions based only on astrology."
                parhez_hi = "दोषारोपण, दबाव या केवल ज्योतिष के आधार पर निर्णय न लें।"
            pair_details.append({
                "planets": [first, second],
                "relationship": relation,
                "classification": classification,
                "localized": {
                    "relationship": {
                        "en": relation.title(),
                        "hi": {"FRIEND": "मित्र (Friend)", "ENEMY": "शत्रु (Enemy)", "NEUTRAL": "तटस्थ (Neutral)"}[relation],
                    },
                    "classification": {
                        "en": "Benefic partnership" if classification in {"BENEFIC", "PARTNERSHIP"} else "Clash / afflicted conjunction",
                        "hi": "साझेदारी / शुभ युति (Benefic Partnership)" if classification in {"BENEFIC", "PARTNERSHIP"} else "टक्कर / दोष युति (Clash / Afflicted Conjunction)",
                    },
                    "impact": {"en": impact_en, "hi": impact_hi},
                    "upay": {"en": upay_en, "hi": upay_hi},
                    "parhez": {"en": parhez_en, "hi": parhez_hi},
                },
            })
        has_configured_clash = any(
            item["classification"] == "CLASH" for item in pair_details
        )
        group_class = "CLASH" if clashes or has_configured_clash else "BENEFIC"
        results.append({
            "house": house,
            "planets": occupants,
            "classification": group_class,
            "localized_classification": {
                "en": "Clash / afflicted conjunction" if group_class == "CLASH" else "Benefic partnership",
                "hi": "टक्कर / दोष युति (Clash / Afflicted Conjunction)" if group_class == "CLASH" else "साझेदारी / शुभ युति (Benefic Partnership)",
            },
            "pairs": pair_details,
        })
    return house_occupants, results


def _localized_condition_evidence(
    planet: str,
    item: dict[str, Any],
) -> list[dict[str, str]]:
    evidence: list[dict[str, str]] = []
    house = item["house"]
    p_name = PLANET_HI.get(planet, planet)
    if item["status"] == "DHARMI":
        cause = item["dharmi_reason"] or f"Lal Kitab Dharmi protection rule applies to {planet}."
        cause_hi = {
            "Rahu": "लाल किताब धर्मी नियम: राहु चतुर्थ भाव में अथवा चंद्र के प्रभाव में होने से पूर्ण धर्मी व संकटमोचक बन जाता है।",
            "Ketu": "लाल किताब धर्मी नियम: केतु चतुर्थ भाव में अथवा गुरु के शुभ प्रभाव में होने से धर्मी होकर जातक का रक्षक बनता है।",
            "Saturn": "लाल किताब धर्मी नियम: शनि एकादश भाव (गुरु के घर) में अथवा गुरु की शुभ दृष्टि से धर्मी होकर संकट में ईश्वरीय रक्षा कवच बनता है।",
            "Jupiter": "लाल किताब धर्मी नियम: गुरु के सात्विक प्रभाव व शुभ युति से कुंडली में धर्मी रक्षा कवच का निर्माण हुआ है।",
        }.get(planet, "लाल किताब का विशेष धर्मी नियम लागू है; यह ग्रह संकट के समय ईश्वरीय रक्षा कवच बनता है।")
        evidence.append({"code": "DHARMI_OVERRIDE", "en": cause, "hi": cause_hi})
    if item["is_sleeping"]:
        evidence.append({
            "code": "SOYA_HUA",
            "en": f"House {house} is outside {planet}'s Pakka Ghar ({item['pakka_ghar']}) and dormant without an activating aspect.",
            "hi": f"लाल किताब अनुसार {house}वां भाव {p_name} के पक्के घर (भाव {item['pakka_ghar']}) से भिन्न है और कोई सक्रिय दृष्टि न मिलने से यह ग्रह सोया हुआ (Dormant) है।",
        })
    if house == item["neech_ghar"]:
        evidence.append({
            "code": "NEECH_GHAR",
            "en": f"House {house} is the classical Neech Ghar for {planet} in Lal Kitab.",
            "hi": f"लाल किताब के शास्त्रीय नियमों अनुसार {house}वां भाव {p_name} का नीच घर (मंदा प्रभाव) माना गया है।",
        })
    if item["enemy_conjunctions"]:
        names_en = ", ".join(item["enemy_conjunctions"])
        names_hi = ", ".join(PLANET_HI.get(name, name) for name in item["enemy_conjunctions"])
        evidence.append({
            "code": "ENEMY_CONJUNCTION",
            "en": f"{planet} is conjunct enemy planet(s) {names_en} in house {house}.",
            "hi": f"{house}वें भाव में {p_name} की शत्रु ग्रह {names_hi} के साथ युति होने से लाल किताब अनुसार फल मंदा हो रहा है।",
        })
    if item["house_lord_relation"] == "enemy":
        evidence.append({
            "code": "ENEMY_HOUSE_LORD",
            "en": f"The lord of house {house} is a natural enemy of {planet} in Lal Kitab.",
            "hi": f"{house}वें भाव का स्वामी {p_name} का स्वाभाविक शत्रु है, जिससे ग्रह के प्रभाव में शास्त्रीय प्रतिकूलता उत्पन्न हो रही है।",
        })
    if house == item["pakka_ghar"]:
        evidence.append({
            "code": "PAKKA_GHAR",
            "en": f"{planet} occupies its own Pakka Ghar (house {house}) with full natural authority.",
            "hi": f"{p_name} अपने स्वयं के पक्के घर (भाव {house}) में पूर्ण शास्त्रीय अधिकार के साथ विराजमान है।",
        })
    aspect_planets = item["aspects"]["planets"]
    if aspect_planets:
        names_en = ", ".join(aspect_planets)
        names_hi = ", ".join(PLANET_HI.get(name, name) for name in aspect_planets)
        evidence.append({
            "code": "DRISHTI",
            "en": f"Lal Kitab records an aspect connection from {names_en} towards {planet}.",
            "hi": f"लाल किताब दृष्टि चक्र अनुसार {names_hi} के साथ सीधा दृष्टि-संबंध स्थापित है।",
        })
    if not evidence:
        evidence.append({
            "code": "NO_ADVERSE_RULE",
            "en": "Planet operates naturally according to its house dignity and classical Lal Kitab placement rules.",
            "hi": "ग्रह बिना किसी विपरीत दोष के अपने भाव व पक्के घर के स्वाभाविक नियमों से पूर्णतया सक्रिय व शुभ फलदायी है।",
        })
    return evidence


PLANET_HI = {
    "Sun": "सूर्य", "Moon": "चंद्र", "Mars": "मंगल", "Mercury": "बुध",
    "Jupiter": "गुरु", "Venus": "शुक्र", "Saturn": "शनि",
    "Rahu": "राहु", "Ketu": "केतु",
}
PLANET_GLYPH = {
    "Sun": "Su", "Moon": "Mo", "Mars": "Ma", "Mercury": "Me", "Jupiter": "Ju",
    "Venus": "Ve", "Saturn": "Sa", "Rahu": "Ra", "Ketu": "Ke",
}
SLEEPING_AWAKENING_TRIGGERS = {
    "Sun": {
        "en": "Serve and respect father, offer water to the rising sun from a copper pot at dawn, and keep the eastern side of home well-lit.",
        "hi": "पिता की सेवा, सुबह उगते सूर्य को तांबे के लोटे से जल (अर्घ्य), और घर की पूर्व दिशा को रोशन रखना।",
    },
    "Moon": {
        "en": "Seek mother's blessings and care, drink water/milk from a silver glass, or keep silver/rice safely received from mother.",
        "hi": "माता का आशीर्वाद व सेवा, चांदी के गिलास में पानी/दूध पीना, या माता से चांदी/चावल लेकर रखना।",
    },
    "Mars": {
        "en": "Support younger brothers and maintain sweet relations, or feed sweet tandoori breads to dogs.",
        "hi": "छोटे भाई की सहायता व संबंध मधुर रखना, या तंदूर की मीठी रोटियां कुत्तों को खिलाना।",
    },
    "Mercury": {
        "en": "Honor and gift sisters, paternal aunts, or young girls, and use whole green gram or alum remedies.",
        "hi": "बहन, बुआ या छोटी कन्याओं का सम्मान व उपहार देना, और हरी मूंग/फिटकरी का उपाय।",
    },
    "Jupiter": {
        "en": "Respect grandfather, teachers, or elders, apply saffron/turmeric tilak on forehead, and care for a peepal tree.",
        "hi": "दादा, गुरु या बुजुर्गों का सम्मान, माथे पर केसर/हल्दी का तिलक, और पीपल की सेवा।",
    },
    "Venus": {
        "en": "Honor spouse (wife) with respect and gifts, wear neat and clean clothes, and care for cows or offer curd-camphor.",
        "hi": "जीवनसाथी (पत्नी) का सम्मान व उपहार, साफ-सुथरे वस्त्र, और गौ-सेवा / दही-कपूर का उपाय।",
    },
    "Saturn": {
        "en": "Assist paternal uncles, elders, or hardworking laborers, and light a mustard oil lamp or donate shadow-oil.",
        "hi": "चाचा, बुजुर्गों या मेहनतकश मजदूरों की मदद, और सरसों के तेल का दीपक / छाया दान।",
    },
    "Rahu": {
        "en": "Keep good relations with in-laws, live peacefully in a joint family, and keep a solid silver ball with you.",
        "hi": "ससुराल पक्ष से अच्छे संबंध, संयुक्त परिवार में रहना, और चांदी की ठोस गोली पास रखना।",
    },
    "Ketu": {
        "en": "Show love and gifts to children or nephews/nieces, and feed bread to black-and-white (spotted) dogs.",
        "hi": "संतान या भांजे-भतीजे को प्रेम/उपहार, और काले-सफेद कुत्ते को रोटी खिलाना।",
    },
}

CONJUNCTION_RULES = {
    frozenset(("Sun", "Saturn")): (
        "CLASH",
        "Father-son friction & career hurdles: Avoid ego clashes and clarify shared obligations calmly.",
        "पिता-पुत्र वैमनस्य और कार्य बाधा: अहंकार व मतभेद टालें और जिम्मेदारियों का स्पष्ट, शांत बँटवारा करें।",
        "For 43 days, respect your father, offer water to Sun in a copper vessel, or float a copper coin in running water.",
        "43 दिन तक पिता का सम्मान करें, सुबह तांबे के लोटे से सूर्य को जल दें या बहते पानी में तांबे का सिक्का प्रवाहित करें।",
        "Avoid anger, harsh speech, and dominating decisions.",
        "क्रोध, कटु वाणी और अधिकार के अनावश्यक प्रदर्शन से बचें।",
    ),
    frozenset(("Jupiter", "Rahu")): (
        "CLASH",
        "Chandal Yoga / confusion & misjudgment: Verify facts before major decisions.",
        "गुरु-चांडाल योग (Chandal Yoga): भ्रम व गलत निर्णय की आशंका; बिना तथ्य जाँचे कोई बड़ा कदम न उठाएँ।",
        "For 43 days, apply a saffron or turmeric mark (tilak) on forehead and seek elders' blessings.",
        "43 दिन तक माथे पर केसर या हल्दी का तिलक लगाएं और गुरुजनों व बुजुर्गों का आशीर्वाद लें।",
        "Avoid superstition, unverified speculation, and risky shortcuts.",
        "अंधविश्वास, बिना सोचे-समझे सट्टेबाजी या जोखिमपूर्ण शॉर्टकट से बचें।",
    ),
    frozenset(("Moon", "Ketu")): (
        "CLASH",
        "Mental restlessness & maternal worry: Guard against negative overthinking and health neglect.",
        "मानसिक बेचैनी, भ्रम व माता के स्वास्थ्य पर असर: नकारात्मक विचारों व वहम से बचें।",
        "For 43 days, seek mother's blessings, keep a square silver piece, and feed sweet bread to dogs.",
        "43 दिन तक माता का आशीर्वाद लें, चांदी का चौकोर टुकड़ा अपने पास रखें, और कुत्ते को मीठी रोटी खिलाएं।",
        "Avoid isolation, chronic worry, and ignoring medical advice.",
        "एकांतवास, अत्यधिक चिंता और चिकित्सकीय सलाह को नजरअंदाज करने से बचें।",
    ),
    frozenset(("Sun", "Mercury")): (
        "BENEFIC",
        "Budhaditya Yoga / intellect & communication: Professional authority and intellectual eloquence.",
        "बुधादित्य योग (Budhaditya Yoga): बुद्धि व वाणी का प्रभाव, बौद्धिक कार्यों व व्यापार में मान-सम्मान की प्राप्ति।",
        "For 43 days, offer water to rising Sun, speak cordially, and seek young girls' blessings.",
        "43 दिन तक प्रातः सूर्य को अर्घ्य दें, मीठी वाणी बोलें और छोटी कन्याओं का आशीर्वाद लें।",
        "Strictly avoid falsehood, pride, and sharp or deceptive speech.",
        "झूठ, अहंकार और वाणी के कटु उपयोग से सख्त परहेज करें।",
    ),
    frozenset(("Mars", "Mercury")): (
        "CLASH",
        "Sharp speech & impulsive decisions: Hasty words or agreements may strain sibling or business ties.",
        "तीव्र वाणी, जल्दबाज़ी व भाई-व्यापार प्रभाव: जल्दबाजी में गलत बातचीत या व्यापारिक निर्णय नुकसान दे सकते हैं।",
        "For 43 days, pause before reacting, offer whole green gram to birds, or feed sweet tandoori bread.",
        "43 दिन तक बोलने से पहले सोचें, पक्षियों को साबुत हरी मूंग डालें या तंदूर की मीठी रोटियां दान करें।",
        "Avoid angry messaging, confrontations, and signing agreements in haste.",
        "गुस्से में संदेश भेजने, विवाद करने और जल्दबाजी में समझौते करने से बचें।",
    ),
    frozenset(("Venus", "Rahu")): (
        "CLASH",
        "Excess indulgence & relationship strain: Guard against lavish vanity and relationship friction.",
        "काम-वासना व आकर्षण में अति, वैवाहिक मतभेद और धन का अनावश्यक व्यय का संकेत।",
        "For 43 days, donate curd or camphor, care for cows, and give thoughtful gifts to your spouse.",
        "43 दिन तक दही या कपूर का दान करें, गौ-सेवा करें और जीवनसाथी को सम्मान व उपहार दें।",
        "Avoid vanity spending, illicit infatuations, and secretive financial moves.",
        "दिखावे के खर्च, अनैतिक आकर्षण और गोपनीयता से दूर रहें।",
    ),
    frozenset(("Saturn", "Rahu")): (
        "CLASH",
        "Shapit Yoga / sudden hurdles & struggle: Career delays and sudden obstacles require patience.",
        "शापित योग (Shapit Yoga): आकस्मिक रुकावटें, मानसिक भय और करियर में भारी संघर्ष का संकेत।",
        "For 43 days, offer coconut/almonds at a temple, float raw coal in water, and feed laborers.",
        "43 दिन तक भैरव मंदिर में नारियल/बादाम चढ़ाएं, बहते जल में कच्चा कोयला बहाएं, और मजदूरों को भोजन दें।",
        "Strictly avoid shortcuts, intoxicants, gambling, and dubious schemes.",
        "शॉर्टकट, नशा, जुआ और गैर-कानूनी प्रलोभनों से सख्त दूर रहें।",
    ),
    frozenset(("Mars", "Saturn")): (
        "CLASH",
        "Fire & iron clash / accident risk & friction: Intense workplace friction and vulnerability to rush.",
        "आग और बारूद का योग / दुर्घटना का भय, रक्त विकार और कार्य में अत्यधिक संघर्ष का संकेत।",
        "For 43 days, feed sweet tandoor breads to dogs or safely bury honey in an earthen pot in an isolated spot.",
        "43 दिन तक तंदूर की मीठी रोटियां कुत्तों को खिलाएं या मिट्टी के बर्तन में शहद भरकर वीराने में दबाएं।",
        "Avoid rash driving, reckless handling of machinery or fire, and aggressive brawls.",
        "अत्यधिक जल्दबाजी, तेज ड्राइविंग, हथियार/मशीनरी की लापरवाही और झगड़ों से बचें।",
    ),
    frozenset(("Moon", "Rahu")): (
        "CLASH",
        "Grahan Yoga / emotional distress & fears: Anxiety, emotional vulnerability, and maternal concerns.",
        "ग्रहण योग (Grahan Yoga): मानसिक तनाव, अत्यधिक चिंता, भय और माता के स्वास्थ्य पर कष्ट का संकेत।",
        "For 43 days, keep a solid silver ball with you, or float whole dry coconut or coriander in flowing water.",
        "43 दिन तक चांदी की ठोस गोली अपने पास रखें, या बहते पानी में नारियल अथवा सूखा धनिया बहाएं।",
        "Avoid drinking milk late at night and avoid harboring baseless suspicions.",
        "रात को दूध पीने से बचें और मन में अकारण वहम या शंका न पालें।",
    ),
    frozenset(("Jupiter", "Saturn")): (
        "BENEFIC",
        "Dharma-Karma Yoga / steady wisdom & discipline: Blend of wisdom and discipline supporting long-term dignity.",
        "धर्म-कर्म योग / ब्रह्मा योग (Dharma-Karma Yoga): ज्ञान व अनुशासन का मेल, दीर्घकालिक सम्मान व सफलता।",
        "For 43 days, respect elders and mentors, and care for a sacred peepal tree.",
        "43 दिन तक बुजुर्गों व गुरुजनों का सम्मान करें और पीपल के वृक्ष की सेवा करें।",
        "Avoid neglecting responsibilities and avoid undue severity toward subordinates.",
        "अपने कर्तव्यों की उपेक्षा और अधीनस्थों के प्रति कठोरता से बचें।",
    ),
    frozenset(("Moon", "Mars")): (
        "BENEFIC",
        "Chandra-Mangal Yoga / enterprise & wealth: Dynamic momentum, enterprise courage, and financial gains.",
        "चंद्र-मंगल महालक्ष्मी योग (Chandra-Mangal Yoga): धन, साहस और व्यापारिक कार्यों में तीव्र गति।",
        "For 43 days, take mother's blessings and share sweet rice or halwa with the needy.",
        "43 दिन तक माता का आशीर्वाद लें और मीठे चावल या हलवा जरूरतमंदों में बांटें।",
        "Avoid angry outbursts and reckless financial gambles.",
        "क्रोध में कठोर वचन और जल्दबाजी में धन के निवेश से बचें।",
    ),
}

HOUSE_LIFE_AREAS = {
    1: ("Identity, vitality, and initiative", "स्वभाव, ऊर्जा और पहल"),
    2: ("Savings, speech, and family resources", "बचत, वाणी और पारिवारिक संसाधन"),
    3: ("Skills, communication, and siblings", "कौशल, संवाद और भाई-बहन"),
    4: ("Home, comfort, and inner stability", "घर, सुख और आंतरिक स्थिरता"),
    5: ("Learning, creativity, and children", "शिक्षा, सृजन और संतान"),
    6: ("Service, routines, and obligations", "सेवा, दिनचर्या और दायित्व"),
    7: ("Partnerships and agreements", "साझेदारी और समझौते"),
    8: ("Shared resources and change", "साझा संसाधन और परिवर्तन"),
    9: ("Learning, beliefs, and guidance", "शिक्षा, मान्यता और मार्गदर्शन"),
    10: ("Work, responsibility, and public role", "काम, जिम्मेदारी और सामाजिक भूमिका"),
    11: ("Networks, gains, and long-term aims", "संपर्क, लाभ और दीर्घकालीन लक्ष्य"),
    12: ("Rest, expenses, and closure", "विश्राम, खर्च और समापन"),
}
MUNTHA_DIRECTIVES = {
    1: ("Take initiative while keeping goals realistic.", "नई पहल करें और लक्ष्य व्यावहारिक रखें।"),
    2: ("Review family finances and speak carefully.", "पारिवारिक धन की समीक्षा करें और सोच-समझकर बोलें।"),
    3: ("Build skills through steady communication and practice.", "नियमित संवाद और अभ्यास से कौशल बढ़ाएँ।"),
    4: ("Prioritize home stability, rest, and practical care.", "घर की स्थिरता, विश्राम और व्यावहारिक देखभाल को प्राथमिकता दें।"),
    5: ("Support learning and creativity with patience.", "धैर्य से शिक्षा और सृजन को सहयोग दें।"),
    6: ("Use routines to manage obligations; seek help when needed.", "दायित्वों के लिए दिनचर्या अपनाएँ और आवश्यकता पर सहायता लें।"),
    7: ("Review agreements and partnership expectations clearly.", "समझौतों और साझेदारी की अपेक्षाएँ स्पष्ट रखें।"),
    8: ("Use extra care with shared resources and major changes.", "साझा संसाधनों और बड़े बदलावों में अतिरिक्त सावधानी रखें।"),
    9: ("Learn from trusted mentors and verify advice.", "विश्वसनीय मार्गदर्शकों से सीखें और सलाह की जाँच करें।"),
    10: ("Focus on accountable work and sustainable responsibility.", "जिम्मेदार काम और टिकाऊ दायित्व पर ध्यान दें।"),
    11: ("Strengthen reliable networks and long-term plans.", "विश्वसनीय संपर्क और दीर्घकालीन योजनाएँ मजबूत करें।"),
    12: ("Protect rest and budget; complete open tasks gradually.", "विश्राम और बजट की रक्षा करें; अधूरे काम धीरे-धीरे पूरे करें।"),
}
MUNTHA_FAL_AND_UPAY = {
    1: {
        "fal": {
            "en": "Muntha in House 1 brings vitality, career initiative, and personal recognition.",
            "hi": "भाव 1 में मुंथा (Muntha): आत्मबल, नए कार्यों की शुरुआत, नेतृत्व क्षमता और मान-सम्मान में वृद्धि।",
        },
        "upay": {
            "en": "For 43 days, offer water to rising Sun from a copper vessel at dawn and seek elders' blessings.",
            "hi": "43 दिन तक प्रातः उगते सूर्य को तांबे के लोटे से जल (अर्घ्य) दें और पिता/बुजुर्गों का आशीर्वाद लें।",
        },
        "parhez": {
            "en": "Avoid arrogance, hasty ego-driven decisions, and unnecessary arguments.",
            "hi": "अहंकार, जल्दबाजी और व्यर्थ के वाद-विवाद से बचें।",
        },
    },
    2: {
        "fal": {
            "en": "Muntha in House 2 supports wealth accumulation, family bonding, and persuasive speech.",
            "hi": "भाव 2 में मुंथा (Muntha): धन लाभ, संचित पूंजी में वृद्धि, पारिवारिक सहयोग और मधुर वाणी का प्रभाव।",
        },
        "upay": {
            "en": "For 43 days, keep a clean silver coin safely at home and offer yellow gram to a sacred shrine.",
            "hi": "43 दिन तक चांदी का चौकोर टुकड़ा अपने पास रखें और मंदिर में चने की दाल अर्पित करें।",
        },
        "parhez": {
            "en": "Avoid harsh speech, unverified loans, and extravagant expenses.",
            "hi": "कटु वचन, बिना सोचे-समझे कर्ज देने और फिजूलखर्ची से बचें।",
        },
    },
    3: {
        "fal": {
            "en": "Muntha in House 3 enhances courage, sibling camaraderie, productive short travels, and skill masteries.",
            "hi": "भाव 3 में मुंथा (Muntha): पराक्रम में वृद्धि, भाई-बहनों का सहयोग, यात्राओं में लाभ और नए कौशल का विकास।",
        },
        "upay": {
            "en": "For 43 days, offer whole green gram to birds and maintain harmonious communication with peers.",
            "hi": "43 दिन तक पक्षियों को साबुत हरी मूंग डालें और भाई-बहनों से मधुर संबंध रखें।",
        },
        "parhez": {
            "en": "Avoid impulsive contracts, sibling disputes, and unverified promises.",
            "hi": "जल्दबाजी में समझौते करने और भाई-बहनों से विवाद करने से बचें।",
        },
    },
    4: {
        "fal": {
            "en": "Muntha in House 4 fosters domestic happiness, property gains, maternal harmony, and inner peace.",
            "hi": "भाव 4 में मुंथा (Muntha): गृह सुख, भूमि व वाहन से लाभ, माता का स्नेह व आशीर्वाद और मानसिक शांति।",
        },
        "upay": {
            "en": "For 43 days, touch mother's feet daily for blessings and drink water/milk from a clean silver tumbler.",
            "hi": "43 दिन तक माता के चरण स्पर्श कर आशीर्वाद लें और चांदी के बर्तन में दूध या पानी पिएं।",
        },
        "parhez": {
            "en": "Avoid disrespect to mother, late-night milk intake, and domestic friction.",
            "hi": "माता का अनादर करने और देर रात दूध पीने से बचें।",
        },
    },
    5: {
        "fal": {
            "en": "Muntha in House 5 stimulates intellectual sharp focus, creative accomplishments, and joyful news from children.",
            "hi": "भाव 5 में मुंथा (Muntha): ज्ञान व बुद्धि का विस्तार, संतान सुख, रचनात्मक कार्यों में सफलता और शुभ समाचार।",
        },
        "upay": {
            "en": "For 43 days, apply a saffron or turmeric tilak on the forehead and respect mentors.",
            "hi": "43 दिन तक माथे पर केसर या हल्दी का तिलक लगाएं और गुरुजनों का आदर करें।",
        },
        "parhez": {
            "en": "Avoid gambling, speculative betting, and neglecting studies or children.",
            "hi": "सट्टेबाजी, जुआ और अध्ययन या संतान की उपेक्षा से दूर रहें।",
        },
    },
    6: {
        "fal": {
            "en": "Muntha in House 6 warns of workplace friction, health dips, and enemy pressures; calls for disciplined routine.",
            "hi": "भाव 6 में मुंथा (Muntha): स्वास्थ्य में उतार-चढ़ाव, गुप्त विरोधियों से सतर्कता और कार्यक्षेत्र में कड़ा परिश्रम।",
        },
        "upay": {
            "en": "For 43 days, feed sweet bread to dogs and donate whole green gram or gifts to young girls.",
            "hi": "43 दिन तक कुत्तों को मीठी रोटी खिलाएं और छोटी कन्याओं को उपहार दें।",
        },
        "parhez": {
            "en": "Avoid taking uncalculated debt, legal confrontations, and irregular dietary habits.",
            "hi": "अनावश्यक कर्ज लेने, कानूनी विवादों में उलझने और अनियमित दिनचर्या से बचें।",
        },
    },
    7: {
        "fal": {
            "en": "Muntha in House 7 counsels tact in business partnerships, contracts, and marital understanding.",
            "hi": "भाव 7 में मुंथा (Muntha): साझेदारी में सावधानी, व्यापारिक समझौतों में सतर्कता और जीवनसाथी के साथ सामंजस्य की आवश्यकता।",
        },
        "upay": {
            "en": "For 43 days, care for cows (Gau-seva) and gift curd, camphor, or clothing to your spouse.",
            "hi": "43 दिन तक गौ-सेवा करें और जीवनसाथी को उपहार देकर संबंध मधुर रखें।",
        },
        "parhez": {
            "en": "Avoid secret business deals, mistrust in partnerships, and domestic neglect.",
            "hi": "गोपनीय सौदों, साझेदारों में अविश्वास और वैवाहिक उपेक्षा से बचें।",
        },
    },
    8: {
        "fal": {
            "en": "Muntha in House 8 signals sudden obstacles, fatigue, unexpected changes, and testing periods.",
            "hi": "भाव 8 में मुंथा (Muntha): कार्यों में अप्रत्याशित बाधाएं, मानसिक तनाव, स्वास्थ्य की चिंता और रुकावटों का संकेत।",
        },
        "upay": {
            "en": "For 43 days, float 8 dry almonds or coconuts in running water and donate mustard oil (Chhaya Daan).",
            "hi": "43 दिन तक बहते जल में 8 बादाम या सूखा नारियल प्रवाहित करें और छाया दान करें।",
        },
        "parhez": {
            "en": "Avoid high-risk investments, reckless driving, and unverified medical remedies.",
            "hi": "जोखिमपूर्ण निवेश, तेज ड्राइविंग और बिना डॉक्टरी सलाह दवा लेने से बचें।",
        },
    },
    9: {
        "fal": {
            "en": "Muntha in House 9 awakens fortune support, spiritual inclination, elder guidance, and auspicious progress.",
            "hi": "भाव 9 में मुंथा (Muntha): भाग्योदय, धार्मिक कार्यों में रुचि, बुजुर्गों का आशीर्वाद और दूरगामी सफलता।",
        },
        "upay": {
            "en": "For 43 days, water a sacred peepal tree and offer yellow flowers or chickpeas at a temple.",
            "hi": "43 दिन तक पीपल के वृक्ष में जल अर्पित करें और धर्मस्थान में चने की दाल दान करें।",
        },
        "parhez": {
            "en": "Avoid atheistic cynicism, disrespect to elders/teachers, and dishonesty.",
            "hi": "गुरुजनों व धर्म का उपहास करने और अनैतिक आचरण से सख्त बचें।",
        },
    },
    10: {
        "fal": {
            "en": "Muntha in House 10 unlocks career advancements, authoritative respect, business growth, and social status.",
            "hi": "भाव 10 में मुंथा (Muntha): कार्यक्षेत्र में पदोन्नति, व्यापार विस्तार, उच्च अधिकारियों से सहयोग और सामाजिक प्रतिष्ठा।",
        },
        "upay": {
            "en": "For 43 days, donate copper coins, feed daily laborers, and maintain disciplined work ethics.",
            "hi": "43 दिन तक बहते पानी में तांबे का सिक्का प्रवाहित करें और मेहनतकश मजदूरों को भोजन कराएं।",
        },
        "parhez": {
            "en": "Avoid abuse of power, workplace politics, and arrogance with colleagues.",
            "hi": "सत्ता का दुरुपयोग, कार्यस्थल की राजनीति और साथियों से अहंकारपूर्ण व्यवहार न करें।",
        },
    },
    11: {
        "fal": {
            "en": "Muntha in House 11 accelerates financial gains, realization of ambitions, supportive networks, and multiple income streams.",
            "hi": "भाव 11 में मुंथा (Muntha): आय के नए साधन, मनोकामनाओं की पूर्ति, मित्रों व संपर्कों से लाभ और आर्थिक समृद्धि।",
        },
        "upay": {
            "en": "For 43 days, apply a turmeric mark on forehead and offer prayers at a Bhairav/Hanuman temple.",
            "hi": "43 दिन तक माथे पर हल्दी का तिलक लगाएं और शनिवार को भैरव या हनुमान जी के दर्शन करें।",
        },
        "parhez": {
            "en": "Avoid deceit in friendships, unearned gains, and greed.",
            "hi": "मित्रों से विश्वासघात, अनुचित लाभ और अत्यधिक लालच से दूर रहें।",
        },
    },
    12: {
        "fal": {
            "en": "Muntha in House 12 flags heavy expenditures, sleep disruptions, hospital or travel costs, and calls for prudent budgeting.",
            "hi": "भाव 12 में मुंथा (Muntha): अत्यधिक व्यय, अनिद्रा, कानूनी या अदालती कार्यों में सावधानी और व्यर्थ की भागदौड़।",
        },
        "upay": {
            "en": "For 43 days, tie fennel seeds and raw sugar in a red cloth kept in bedroom, and donate blankets to the needy.",
            "hi": "43 दिन तक लाल कपड़े में सौंफ और खांड बांधकर सिरहाने रखें और जरूरतमंदों को कंबल दान करें।",
        },
        "parhez": {
            "en": "Avoid late-night addictions, unbudgeted luxury expenditures, and unnecessary court matters.",
            "hi": "नशे, देर रात तक जागने और बिना बजट के अनावश्यक खर्चों से सख्त परहेज करें।",
        },
    },
}
_OPPOSITE_HOUSE_PAIRS = {frozenset(pair) for pair in (
    (1, 7), (4, 10), (3, 9), (5, 11), (2, 6), (8, 12),
)}
_ASPECT_SUPPORT_STRENGTH = {
    1: {7: 100, 4: 50, 10: 25},
    2: {6: 100, 8: 50, 12: 25},
    3: {9: 100, 11: 100, 5: 50, 7: 25},
    4: {10: 100, 2: 50, 8: 25},
    5: {9: 100, 11: 100, 1: 50, 7: 25},
    6: {12: 100, 2: 100, 8: 50, 10: 25},
    7: {1: 100, 5: 50, 11: 25},
    8: {2: 100, 4: 50, 10: 25},
    9: {3: 100, 5: 100, 1: 50, 7: 25},
    10: {4: 100, 2: 50, 8: 25},
    11: {3: 100, 5: 100, 1: 50, 7: 25},
    12: {6: 100, 2: 50, 8: 25},
}

def _make_varshphal(
    positions: dict[str, dict[str, Any]],
    birth_date: date,
    current_date: date,
    running_age_override: int | None = None,
    birth_lagna_sign: int | None = None,
) -> dict[str, Any]:
    if birth_date > current_date:
        raise ValueError("Birth date must not be later than the current date.")
    birthday_reached = (current_date.month, current_date.day) >= (
        birth_date.month,
        birth_date.day,
    )
    running_age = current_date.year - birth_date.year + int(birthday_reached)
    if running_age_override is not None:
        if not 1 <= running_age_override <= 120:
            raise ValueError("Selected Varshphal age must be between 1 and 120.")
        running_age = running_age_override
    house_shift = (running_age - 1) % 12
    rotation_matrix = [
        {
            "cycle_year": cycle_year,
            "house_shift": cycle_year - 1,
            "natal_to_varshphal": {
                str(natal_house): ((natal_house - 1 + cycle_year - 1) % 12) + 1
                for natal_house in range(1, 13)
            },
        }
        for cycle_year in range(1, 13)
    ]
    shifted = {
        planet: {
            **position,
            "house": ((position["house"] - 1 + house_shift) % 12) + 1,
            "janam_house": position["house"],
        }
        for planet, position in positions.items()
    }
    effective_lagna = birth_lagna_sign if birth_lagna_sign is not None else 1
    if not 1 <= effective_lagna <= 12:
        raise ValueError("Birth Lagna sign must be from 1 to 12.")
    muntha_sign = ((effective_lagna - 1) + (running_age - 1)) % 12 + 1
    muntha_house = house_shift + 1
    muntha_lord = KAAL_PURUSH_HOUSES[muntha_sign]["lord"]
    favorable_houses = {1, 2, 3, 4, 5, 9, 10, 11}
    muntha_state = _analyze_planets(shifted)[0][muntha_lord]["status"]
    quarters = []
    for quarter in range(4):
        quarter_houses = [
            ((house_shift + quarter * 3 + step) % 12) + 1
            for step in (1, 2, 3)
        ]
        quarters.append({
            "quarter": quarter + 1,
            "months": [quarter * 3 + 1, quarter * 3 + 3],
            "houses": quarter_houses,
            "life_areas": [
                {"en": HOUSE_LIFE_AREAS[house][0], "hi": HOUSE_LIFE_AREAS[house][1]}
                for house in quarter_houses
            ],
        })
    house_fal_upay = MUNTHA_FAL_AND_UPAY[muntha_house]
    muntha = {
        "sign_number": muntha_sign,
        "sign": KAAL_PURUSH_HOUSES[muntha_sign]["sign"],
        "rashi": KAAL_PURUSH_HOUSES[muntha_sign]["sign"],
        "house": muntha_house,
        "house_classification": "FAVORABLE" if muntha_house in favorable_houses else "CHALLENGING",
        "favorable": muntha_house in favorable_houses,
        "lord": muntha_lord,
        "lord_status": muntha_state,
        "fal": house_fal_upay["fal"],
        "directive": {
            "en": f"{house_fal_upay['fal']['en']} Directive: {MUNTHA_DIRECTIVES[muntha_house][0]}",
            "hi": f"{house_fal_upay['fal']['hi']} वार्षिक निर्देश: {MUNTHA_DIRECTIVES[muntha_house][1]}",
        },
        "remedy": house_fal_upay["upay"],
        "upay": house_fal_upay["upay"],
        "parhez": house_fal_upay["parhez"],
        "quarterly_house_activation": quarters,
    }
    return {
        "running_age": running_age,
        "cycle_year": ((running_age - 1) % 12) + 1,
        "house_shift": house_shift,
        "rotation": {
            "method": "Each completed year advances every natal house by one; the 12-year cycle repeats.",
            "shifted_house": "((janam_house - 1 + house_shift) mod 12) + 1",
            "matrix": rotation_matrix,
            "active_matrix_row": rotation_matrix[((running_age - 1) % 12)],
        },
        "muntha": muntha,
        "planetary_positions": shifted,
    }


_WEEKDAY_LORDS = ("Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Sun")
_NEXT_WEEKDAY_LORD = {
    lord: _WEEKDAY_LORDS[(index + 1) % 7]
    for index, lord in enumerate(_WEEKDAY_LORDS)
}


def _year_rulership(
    birth_date: date,
    running_age: int,
    birth_sun_longitude: float | None,
    birth_datetime_utc: datetime | None,
    janam_analysis: dict[str, dict[str, Any]],
    varshphal_analysis: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    return_year = birth_date.year + running_age - 1
    try:
        anniversary = birth_date.replace(year=return_year)
    except ValueError:
        anniversary = date(return_year, 2, 28)
    return_instant: datetime
    method = "Varshphal birthday weekday"
    if birth_sun_longitude is not None:
        try:
            from pure_ephemeris import julian_day, planetary_longitudes

            base = birth_datetime_utc
            if base is None or base.tzinfo is None or base.utcoffset() is None:
                base = datetime.combine(anniversary, datetime.min.time(), timezone.utc) + timedelta(hours=12)
            else:
                try:
                    base = base.replace(year=return_year)
                except ValueError:
                    base = base.replace(year=return_year, day=28)
            base = base.astimezone(timezone.utc)
            base_jd = julian_day(base)

            def solar_delta(jd: float) -> float:
                sidereal_sun = planetary_longitudes(jd)[1]["Sun"]
                return (sidereal_sun - birth_sun_longitude + 180.0) % 360.0 - 180.0

            previous_jd = base_jd - 5
            previous_delta = solar_delta(previous_jd)
            bracket = None
            for step in range(1, 41):
                current_jd = base_jd - 5 + step * 0.25
                current_delta = solar_delta(current_jd)
                if previous_delta <= 0 <= current_delta or current_delta <= 0 <= previous_delta:
                    bracket = (previous_jd, current_jd)
                    break
                previous_jd, previous_delta = current_jd, current_delta
            if bracket:
                low, high = bracket
                low_delta = solar_delta(low)
                for _ in range(40):
                    middle = (low + high) / 2
                    middle_delta = solar_delta(middle)
                    if (low_delta <= 0 <= middle_delta) or (middle_delta <= 0 <= low_delta):
                        high = middle
                    else:
                        low, low_delta = middle, middle_delta
                return_instant = base + timedelta(days=((low + high) / 2) - base_jd)
                method = "Pure-Python sidereal solar-longitude return"
            else:
                return_instant = datetime.combine(anniversary, datetime.min.time(), timezone.utc) + timedelta(hours=12)
        except (ImportError, ValueError, OverflowError):
            return_instant = datetime.combine(anniversary, datetime.min.time(), timezone.utc) + timedelta(hours=12)
    else:
        return_instant = datetime.combine(anniversary, datetime.min.time(), timezone.utc) + timedelta(hours=12)

    king = _WEEKDAY_LORDS[return_instant.weekday()]
    minister = _NEXT_WEEKDAY_LORD[king]
    status_hi = {"SHUBH": "शुभ (Favorable)", "MANDA": "मंदा (Afflicted)", "DHARMI": "धर्मी (Protected)", "SLEEPING": "सोया हुआ (Dormant)"}
    k_jan_hi = status_hi.get(janam_analysis[king]["status"], janam_analysis[king]["status"])
    k_var_hi = status_hi.get(varshphal_analysis[king]["status"], varshphal_analysis[king]["status"])
    m_jan_hi = status_hi.get(janam_analysis[minister]["status"], janam_analysis[minister]["status"])
    m_var_hi = status_hi.get(varshphal_analysis[minister]["status"], varshphal_analysis[minister]["status"])

    return {
        "return_datetime_utc": return_instant.isoformat(),
        "return_date": return_instant.date().isoformat(),
        "king": king,
        "minister": minister,
        "king_janam_status": janam_analysis[king]["status"],
        "king_varshphal_status": varshphal_analysis[king]["status"],
        "minister_janam_status": janam_analysis[minister]["status"],
        "minister_varshphal_status": varshphal_analysis[minister]["status"],
        "method": method,
        "method_notice": {
            "en": "The King is the weekday lord at the calculated sidereal solar return. The Minister is the next weekday lord in the app's documented annual sequence; Varshphal authorities may use different Panchadhikari rules.",
            "hi": "राजा गणना किए गए निरयन सौर-वापसी दिन का वार-स्वामी है। मंत्री इस ऐप के घोषित वार-क्रम में अगला वार-स्वामी है; वर्षफल की परंपराओं में पंचाधिकारी नियम अलग हो सकते हैं।",
        },
        "localized_guidance": {
            "en": {
                "king": f"King of the Year ({king}) steers executive authority, public standing, and career direction during this running year (Janam: {janam_analysis[king]['status']}, Varshphal: {varshphal_analysis[king]['status']}).",
                "minister": f"Minister of the Year ({minister}) manages daily finances, resource allocation, and practical work execution throughout the running year (Janam: {janam_analysis[minister]['status']}, Varshphal: {varshphal_analysis[minister]['status']}).",
            },
            "hi": {
                "king": f"वर्ष का राजा {PLANET_HI[king]} ({king}) इस वर्ष आपके करियर, सत्ता-अधिकार, सामाजिक प्रतिष्ठा और आजीविका के प्रमुख निर्णयों का संचालन करेगा (जन्म स्थिति: {k_jan_hi}, वर्षफल स्थिति: {k_var_hi})।",
                "minister": f"वर्ष का मंत्री {PLANET_HI[minister]} ({minister}) पूरे वर्ष वित्तीय बजट, दैनिक कार्यप्रणाली, धन-संपत्ति और व्यावहारिक संसाधनों के प्रबंधन को दिशा देगा (जन्म स्थिति: {m_jan_hi}, वर्षफल स्थिति: {m_var_hi})।",
            },
        },
    }


def _varshphal_impact(
    natal_positions: dict[str, dict[str, Any]],
    annual_positions: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    return [
        {
            "planet": planet,
            "janam_house": natal_positions[planet]["house"],
            "varshphal_house": annual_positions[planet]["house"],
            "localized_effect": {
                "en": f"Natal {planet} in house {natal_positions[planet]['house']} ({HOUSE_LIFE_AREAS[natal_positions[planet]['house']][0].lower()}) moves to annual house {annual_positions[planet]['house']} ({HOUSE_LIFE_AREAS[annual_positions[planet]['house']][0].lower()}), actively channeling energy into this annual sphere.",
                "hi": f"जन्म कुंडली में {PLANET_HI[planet]} ({planet}) भाव {natal_positions[planet]['house']} ({HOUSE_LIFE_AREAS[natal_positions[planet]['house']][1]}) में था, जो इस वर्ष भाव {annual_positions[planet]['house']} ({HOUSE_LIFE_AREAS[annual_positions[planet]['house']][1]}) में भ्रमण कर रहा है। यह वर्षफल में {HOUSE_LIFE_AREAS[annual_positions[planet]['house']][1]} को सीधा प्रभावित करेगा।",
            },
            "effect": {
                "en": f"Natal {planet} in house {natal_positions[planet]['house']} ({HOUSE_LIFE_AREAS[natal_positions[planet]['house']][0].lower()}) moves to annual house {annual_positions[planet]['house']} ({HOUSE_LIFE_AREAS[annual_positions[planet]['house']][0].lower()}), actively channeling energy into this annual sphere.",
                "hi": f"जन्म कुंडली में {PLANET_HI[planet]} ({planet}) भाव {natal_positions[planet]['house']} ({HOUSE_LIFE_AREAS[natal_positions[planet]['house']][1]}) में था, जो इस वर्ष भाव {annual_positions[planet]['house']} ({HOUSE_LIFE_AREAS[annual_positions[planet]['house']][1]}) में भ्रमण कर रहा है। यह वर्षफल में {HOUSE_LIFE_AREAS[annual_positions[planet]['house']][1]} को सीधा प्रभावित करेगा।",
            },
        }
        for planet in PLANETS
    ]


def _make_chakkar_info(
    running_age: int,
    janam_analysis: dict[str, dict[str, Any]],
    varshphal_analysis: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    cycle_number = (running_age - 1) // 35 + 1
    cycle_year = ((running_age - 1) % 35) + 1
    block_start, block_end, ruling_planet = next(
        block for block in CHAKKAR_BLOCKS if block[0] <= cycle_year <= block[1]
    )
    return {
        "cycle_number": cycle_number,
        "cycle_year": cycle_year,
        "ruling_planet": ruling_planet,
        "block_start_year": block_start,
        "block_end_year": block_end,
        "years_remaining_in_block": block_end - cycle_year,
        "chart_status": {
            "janam": {
                "status": janam_analysis[ruling_planet]["status"],
                "house": janam_analysis[ruling_planet]["house"],
            },
            "varshphal": {
                "status": varshphal_analysis[ruling_planet]["status"],
                "house": varshphal_analysis[ruling_planet]["house"],
            },
        },
    }


def _make_rins(positions: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    detected = []
    rules_by_id = {
        item["id"]: item for item in RULE_DATABASE["karmic_rin_rules"]
    }
    name_to_id = {
        "Pitru Rin": "pitru", "Matru Rin": "matru", "Stri Rin": "stri",
        "Bhratri Rin": "bhratri", "Kanya Rin": "kanya", "Agyat Rin": "agyat",
    }
    for name, rule in RIN_RULES.items():
        if not rule["evaluate"](positions):
            continue
        matching_positions: list[str] = []
        if name == "Pitru Rin":
            for planet in ("Sun", "Venus", "Rahu"):
                house = positions[planet]["house"]
                if house in {1, 4, 5, 9}:
                    matching_positions.append(f"{planet} in house {house}")
                    if positions["Jupiter"]["house"] == house and f"Jupiter in house {house}" not in matching_positions:
                        matching_positions.append(f"Jupiter in house {house}")
                    for afflictor in ("Saturn", "Ketu"):
                        if _planet_afflicts_house(positions, afflictor, house) or positions[afflictor]["house"] in {5, 9}:
                            entry = f"{afflictor} in house {positions[afflictor]['house']}"
                            if entry not in matching_positions:
                                matching_positions.append(entry)
        elif name == "Matru Rin":
            matching_positions.append("Moon in house 4")
            for planet in ("Saturn", "Rahu", "Ketu"):
                if _planet_afflicts_house(positions, planet, 4) or positions[planet]["house"] in {4, 8, 10}:
                    entry = f"{planet} in house {positions[planet]['house']}"
                    if entry not in matching_positions:
                        matching_positions.append(entry)
        elif name == "Stri Rin":
            for benefic in ("Venus", "Mercury"):
                house = positions[benefic]["house"]
                if house in {2, 6, 7, 8, 9}:
                    matching_positions.append(f"{benefic} in house {house}")
                    for afflictor in ("Rahu", "Ketu", "Sun", "Moon"):
                        if _planet_afflicts_house(positions, afflictor, house) or positions[afflictor]["house"] == house:
                            entry = f"{afflictor} in house {positions[afflictor]['house']}"
                            if entry not in matching_positions:
                                matching_positions.append(entry)
        elif name == "Bhratri Rin":
            matching_positions.append(f"Mars in house {positions['Mars']['house']}")
            for house in {positions["Mars"]["house"], 3}:
                for planet in ("Mercury", "Ketu"):
                    if _planet_afflicts_house(positions, planet, house) or positions[planet]["house"] == house:
                        entry = f"{planet} in house {positions[planet]['house']}"
                        if entry not in matching_positions:
                            matching_positions.append(entry)
        elif name == "Kanya Rin":
            for benefic in ("Mercury", "Venus"):
                if positions[benefic]["house"] in {6, 8}:
                    matching_positions.append(f"{benefic} in house {positions[benefic]['house']}")
                    for afflictor in ("Saturn", "Rahu", "Ketu"):
                        if positions[afflictor]["house"] == positions[benefic]["house"] or _planet_afflicts_house(positions, afflictor, positions[benefic]["house"]):
                            entry = f"{afflictor} in house {positions[afflictor]['house']}"
                            if entry not in matching_positions:
                                matching_positions.append(entry)
        elif name == "Agyat Rin":
            if positions["Ketu"]["house"] in {8, 12}:
                matching_positions.append(f"Ketu in house {positions['Ketu']['house']}")
            if positions["Rahu"]["house"] in {8, 12} and positions["Saturn"]["house"] in {8, 12}:
                matching_positions.append(f"Rahu in house {positions['Rahu']['house']}")
                matching_positions.append(f"Saturn in house {positions['Saturn']['house']}")
        rule_data = rules_by_id[name_to_id[name]]
        activation_age_text = (
            "Matched house-rotation ages are provided with this result; Vimshottari periods require the separate Dasha timeline."
        )
        activation_age_hi = (
            "इस परिणाम के साथ मेल खाते भाव-चक्र की आयु दी गई है; विंशोत्तरी काल के लिए अलग दशा-सारणी देखें।"
        )
        detected.append({
            "name": name,
            "localized_name": rule_data["name"],
            "cause": rule["condition"],
            "matched_positions": matching_positions,
            "family_remedy": rule["family_remedy"],
            "trigger_condition": rule_data["trigger_condition"],
            "fal_and_symptoms": rule_data["fal_and_symptoms"],
            "activation_window": {
                "en": activation_age_text,
                "hi": activation_age_hi,
                "varshphal_years": [],
                "dasha_periods": [],
            },
            "three_easy_remedies": rule_data["three_easy_remedies"],
            "localized": {
                "symptoms": {
                    "en": rule_data["fal_and_symptoms"]["en"],
                    "hi": rule_data["fal_and_symptoms"]["hi"],
                },
                "family_remedy": {
                    "en": rule["family_remedy"],
                    "hi": RIN_LOCALIZED[name]["remedy"],
                },
                "activation": {
                    "en": activation_age_text,
                    "hi": activation_age_hi,
                },
            },
            "ruleset_notice": RIN_RULESET_NOTICE,
        })
    return detected


def _house_cusps(
    positions: dict[str, dict[str, Any]],
    cusp_longitudes: list[float] | None,
) -> list[dict[str, Any]]:
    if cusp_longitudes is not None:
        if len(cusp_longitudes) != 12:
            raise ValueError("Exactly 12 natal house cusp longitudes are required.")
        return [
            {"house": house, "longitude": float(cusp_longitudes[house - 1])}
            for house in range(1, 13)
        ]

    cusps: dict[int, Any] = {}
    for position in positions.values():
        house = position["house"]
        cusp = position.get("house_cusp_longitude")
        if cusp is not None:
            cusps[house] = cusp
    return [
        {"house": house, "longitude": cusps.get(house)}
        for house in range(1, 13)
    ]


def build_lal_kitab_report(
    positions: dict[str, dict[str, Any]],
    *,
    birth_date: date,
    current_date: date | None = None,
    varshphal_age: int | None = None,
    house_cusps: list[float] | None = None,
    ascendant: float | None = None,
    midheaven: float | None = None,
    birth_datetime_utc: datetime | None = None,
) -> dict[str, Any]:
    """Build interpretive Lal Kitab-style output on existing house assignments."""
    _validate_positions(positions)
    current_date = current_date or date.today()
    natal_positions = {
        planet: {
            "house": positions[planet]["house"],
            "longitude": positions[planet].get("longitude"),
        }
        for planet in PLANETS
    }
    natal_cusps = _house_cusps(positions, house_cusps)
    natal_analysis, _ = _analyze_planets(natal_positions)
    aspects_and_clashes = _aspects_and_clashes(natal_positions)
    vedic_aspects_and_clashes = _vedic_graha_aspects_and_clashes(natal_positions)
    combined_aspects = aspects_and_clashes + vedic_aspects_and_clashes
    birth_lagna_sign = (
        (int(float(ascendant) // 30) % 12) + 1
        if ascendant is not None
        else None
    )
    varshphal = _make_varshphal(
        natal_positions,
        birth_date,
        current_date,
        running_age_override=varshphal_age,
        birth_lagna_sign=birth_lagna_sign,
    )
    annual_analysis, _ = _analyze_planets(varshphal["planetary_positions"])
    natal_house_occupants, natal_conjunctions = _conjunctions_and_clashes(natal_positions)
    annual_house_occupants, annual_conjunctions = _conjunctions_and_clashes(varshphal["planetary_positions"])
    varshphal["year_rulership"] = _year_rulership(
        birth_date,
        varshphal["running_age"],
        natal_positions["Sun"].get("longitude"),
        birth_datetime_utc,
        natal_analysis,
        annual_analysis,
    )
    varshphal["planetary_annual_impact"] = _varshphal_impact(
        natal_positions, varshphal["planetary_positions"]
    )
    varshphal["varshphal_over_janam_impact"] = varshphal["planetary_annual_impact"]

    varshphal["planet_analysis"] = annual_analysis
    varshphal["aspects_and_clashes"] = _aspects_and_clashes(varshphal["planetary_positions"])
    varshphal["vedic_aspects_and_clashes"] = _vedic_graha_aspects_and_clashes(varshphal["planetary_positions"])
    varshphal["combined_aspects"] = varshphal["aspects_and_clashes"] + varshphal["vedic_aspects_and_clashes"]
    varshphal["house_occupants"] = annual_house_occupants
    varshphal["conjunctions_and_clashes"] = annual_conjunctions
    varshphal["interaction_ruleset_notice"] = INTERACTION_RULESET_NOTICE
    varshphal["house_map"] = KAAL_PURUSH_HOUSES
    varshphal["chart_kind"] = "varshphal"
    chakkar_info = _make_chakkar_info(
        varshphal["running_age"],
        natal_analysis,
        annual_analysis,
    )

    dharmi_planets = [
        planet
        for planet, details in natal_analysis.items()
        if details["dharmi_override"]
    ]
    adharmi_planets = [
        planet
        for planet, details in natal_analysis.items()
        if details["adharmi_override"]
    ]
    karmic_rins = _make_rins(natal_positions)
    for rin in karmic_rins:
        rin["active_varshphal_years"] = []
        for offset in range(12):
            age = varshphal["running_age"] + offset
            if age > 120:
                break
            shift = (age - 1) % 12
            active_planets = [
                planet
                for planet in PLANETS
                if planet in RIN_PLANETS[rin["name"]]
                and ((natal_positions[planet]["house"] - 1 + shift) % 12 + 1)
                in RIN_TRIGGER_HOUSES[rin["name"]]
            ]
            if active_planets:
                rin["active_varshphal_years"].append({
                    "age": age,
                    "year": current_date.year + offset,
                    "cycle_year": shift + 1,
                    "house_shift": shift,
                    "planets": active_planets,
                })
        rin["activation_window"]["varshphal_years"] = rin["active_varshphal_years"]
        rin["activation_window"]["hi"] = (
            "सक्रिय आयु/वर्ष: "
            + ("; ".join(
                f"आयु {item['age']} ({item['year']})"
                for item in rin["active_varshphal_years"]
            ) or "कोई संबंधित भाव-चक्र आयु नहीं मिली।")
            + "। विंशोत्तरी काल के लिए अलग दशा-सारणी देखें।"
        )
    kendras_occupied = sorted({
        details["house"]
        for details in natal_positions.values()
        if details["house"] in {1, 4, 7, 10}
    })
    house_ten_occupants = [
        planet for planet in PLANETS if natal_positions[planet]["house"] == 10
    ]
    blind_house_ten_pairs = [
        [source, target]
        for index, source in enumerate(house_ten_occupants)
        for target in house_ten_occupants[index + 1:]
        if target in ENEMIES.get(source, set())
        and source in ENEMIES.get(target, set())
    ]
    special_tev = {
        "andhi_teva": {
            "detected": not kendras_occupied or bool(blind_house_ten_pairs),
            "cause": (
                "Mutually enemy planets occupy house 10."
                if blind_house_ten_pairs
                else "No classical planet occupies any angular house: 1, 4, 7, or 10."
            ),
            "localized_cause": {
                "en": (
                    "Mutually enemy planets occupy house 10."
                    if blind_house_ten_pairs
                    else "No classical planet occupies any angular house: 1, 4, 7, or 10."
                ),
                "hi": (
                    "परस्पर शत्रु ग्रह दशम भाव में स्थित हैं।"
                    if blind_house_ten_pairs
                    else "केंद्र भाव 1, 4, 7 या 10 में कोई पारंपरिक ग्रह स्थित नहीं है।"
                ),
            },
            "blind_house_ten_pairs": blind_house_ten_pairs,
            "planets": sorted({planet for pair in blind_house_ten_pairs for planet in pair}),
            "occupied_angular_houses": kendras_occupied,
            "family_remedy": "Use a shared, practical family goal with agreed roles; revisit progress together without assigning blame.",
        },
        "dharmi_teva": {
            "detected": bool(dharmi_planets),
            "cause": "Rahu/Ketu in house 4 or conjoined with Moon, or Saturn in house 11 or conjoined with Jupiter.",
            "planets": dharmi_planets,
            "family_remedy": "Choose one shared act of service and keep it voluntary, modest, and safe for everyone involved.",
        },
        "adharmi_teva": {
            "detected": bool(adharmi_planets),
            "cause": "Saturn, Rahu, or Ketu is in house 9, or Jupiter is conjoined with one of those planets.",
            "planets": adharmi_planets,
            "family_remedy": "Review shared responsibilities honestly and choose a proportionate, non-harmful corrective action without blame.",
        },
    }

    predictions: list[dict[str, Any]] = []
    remedies: list[dict[str, Any]] = []
    for chart_name, analysis in (
        ("janam", natal_analysis),
        ("varshphal", annual_analysis),
    ):
        for planet in PLANETS:
            item = analysis[planet]
            entry = RULE_DATABASE["planet_house_rules"][planet][str(item["house"])]
            predictions.append({
                "chart": chart_name,
                "planet": planet,
                "house": item["house"],
                "status": item["status"],
                "categories": entry["life_predictions"],
                "localized": entry["localized"],
                "conditional_triggers": item["conditional_triggers"],
            })
            state_key = item["status"]
            if state_key == "DHARMI":
                state_key = "SHUBH"
            remedy = entry["remedies"][state_key]
            remedies.append({
                "chart": chart_name,
                "planet": planet,
                "house": item["house"],
                "status": item["status"],
                "priority": {"MANDA": 1, "SLEEPING": 2, "SHUBH": 3}.get(state_key, 3),
                "upay": remedy,
                "parhez": entry["parhez"],
                "localized": {
                    language: {
                        "type": entry["localized"][language]["remedies"][state_key]["type"],
                        "upay": entry["localized"][language]["remedies"][state_key],
                        "parhez": entry["localized"][language]["parhez"],
                    }
                    for language in ("en", "hi")
                },
            })

    remedies.sort(key=lambda item: (item["priority"], item["chart"] != "janam", PLANETS.index(item["planet"])))
    varshphal["prioritized_remedies"] = remedies
    muntha = varshphal.get("muntha")
    if muntha and muntha["lord_status"] in {"MANDA", "SLEEPING"}:
        lord_remedy = next(
            item for item in remedies
            if item["chart"] == "varshphal" and item["planet"] == muntha["lord"]
        )
        muntha["remedy"] = {
            language: lord_remedy["localized"][language]["upay"]["action"]
            for language in ("en", "hi")
        }
        muntha["parhez"] = {
            language: lord_remedy["localized"][language]["parhez"]
            for language in ("en", "hi")
        }
    return {
        "janam_kundali": {
            "chart_kind": "janam",
            "planetary_positions": natal_positions,
            "house_cusps": natal_cusps,
            "planet_analysis": natal_analysis,
            "aspects_and_clashes": aspects_and_clashes,
            "vedic_aspects_and_clashes": vedic_aspects_and_clashes,
            "combined_aspects": combined_aspects,
            "house_occupants": natal_house_occupants,
            "conjunctions_and_clashes": natal_conjunctions,
            "interaction_ruleset_notice": INTERACTION_RULESET_NOTICE,
            "house_map": KAAL_PURUSH_HOUSES,
            "prioritized_remedies": remedies,
            "ascendant": ascendant,
            "midheaven": midheaven,
        },
        "varshphal_kundali": varshphal,
        "chakkar_info": chakkar_info,
        "planet_analysis": natal_analysis,
        "aspects_and_clashes": aspects_and_clashes,
        "vedic_aspects_and_clashes": vedic_aspects_and_clashes,
        "combined_aspects": combined_aspects,
        "house_occupants": natal_house_occupants,
        "conjunctions_and_clashes": natal_conjunctions,
        "interaction_ruleset_notice": INTERACTION_RULESET_NOTICE,
        "karmic_rins": karmic_rins,
        "special_tev": special_tev,
        "life_predictions": predictions,
        "prioritized_remedies": remedies,
        "kaal_purush_house_map": KAAL_PURUSH_HOUSES,
        "remedy_guidelines": REMEDY_GUIDELINES,
        "interpretation_notice": RULE_DATABASE["interpretation_notice"],
        "rin_ruleset_notice": RIN_RULESET_NOTICE,
        "rin_ruleset_version": RIN_RULESET_VERSION,
    }
