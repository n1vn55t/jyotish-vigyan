"""Transparent, non-deterministic event reflection from the app's chart profile."""

from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from typing import Any

from lalKitabEngine.engine import (
    ENEMIES,
    HOUSE_LORDS,
    PAKKA_GHAR,
    build_lal_kitab_report,
)
from pure_ephemeris import julian_day, planetary_longitudes
from dasha_engine import (
    DASHA_YEAR_DAYS,
    MAHADASHA_YEARS,
    NAKSHATRA_LORDS,
    build_cycle_lifecycle,
)

_STATUS_SCORE = {"SHUBH": 74, "DHARMI": 86, "SLEEPING": 35, "MANDA": 22}
_GOALS = {
    "job_career": {
        "houses": (6, 10),
        "planets": ("Sun", "Saturn"),
        "trigger_houses": (10, 6),
        "trigger_planets": ("Sun", "Saturn"),
        "rins": ("Pitru Rin", "Bhratri Rin"),
        "en": ("Job, career change, and promotion", "Review service, applications, or promotion plans against qualifications, finances, and actual opportunities."),
        "hi": ("नौकरी, बदलाव और पदोन्नति", "सेवा, आवेदन या पदोन्नति की योजना को योग्यता, बजट और वास्तविक अवसरों के साथ परखें।"),
    },
    "business_startup": {
        "houses": (7, 10, 11),
        "planets": ("Mercury", "Rahu", "Jupiter"),
        "trigger_houses": (7, 10, 11),
        "trigger_planets": ("Mercury", "Rahu", "Jupiter"),
        "rins": ("Stri Rin", "Kanya Rin"),
        "en": ("Business launch and partnership", "Review a business or partnership plan against contracts, cash flow, skills, and independent legal/financial advice."),
        "hi": ("नया व्यापार और साझेदारी", "व्यापार या साझेदारी की योजना को अनुबंध, नकदी-प्रवाह, कौशल और स्वतंत्र कानूनी/वित्तीय सलाह के साथ परखें।"),
    },
    "child_birth": {
        "houses": (5,),
        "planets": ("Jupiter", "Moon", "Venus"),
        "trigger_houses": (5,),
        "trigger_planets": ("Jupiter", "Ketu", "Sun"),
        "rins": ("Pitru Rin", "Agyat Rin"),
        "en": ("Children and family planning", "This symbolic reading cannot determine fertility, pregnancy, or childbirth. For family-planning questions, consult a qualified clinician."),
        "hi": ("संतान और परिवार-योजना", "यह प्रतीकात्मक विश्लेषण प्रजनन-क्षमता, गर्भावस्था या संतान-जन्म का निर्धारण नहीं कर सकता। परिवार-योजना के लिए योग्य चिकित्सक से सलाह लें।"),
    },
    "health_recovery": {
        "houses": (6, 8, 12),
        "planets": ("Sun", "Moon", "Mars", "Saturn"),
        "trigger_houses": (1, 6),
        "trigger_planets": ("Sun", "Moon", "Jupiter", "Mars"),
        "rins": ("Agyat Rin", "Matru Rin"),
        "en": ("Health and recovery", "Astrology cannot diagnose illness or predict recovery. Follow qualified medical advice and use this chart only as a non-medical reflection."),
        "hi": ("स्वास्थ्य और स्वास्थ्य-लाभ", "ज्योतिष रोग का निदान या स्वास्थ्य-लाभ की भविष्यवाणी नहीं कर सकता। योग्य चिकित्सक की सलाह मानें; इस कुंडली को केवल गैर-चिकित्सीय चिंतन समझें।"),
    },
    "wealth_debt": {
        "houses": (2, 6, 11, 8),
        "planets": ("Jupiter", "Venus", "Mercury", "Saturn"),
        "trigger_houses": (2, 8, 11),
        "trigger_planets": ("Jupiter", "Mercury", "Moon"),
        "rins": ("Agyat Rin", "Pitru Rin"),
        "en": ("Money, savings, and debt", "Use a written budget and independent financial advice; this symbolic profile is not a forecast of returns, debt relief, or access to funds."),
        "hi": ("धन, बचत और ऋण", "लिखित बजट और स्वतंत्र वित्तीय सलाह का उपयोग करें; यह प्रतीकात्मक विश्लेषण लाभ, कर्ज-मुक्ति या धन मिलने की भविष्यवाणी नहीं है।"),
    },
    "vehicle": {
        "key": "vehicle",
        "houses": (4,),
        "planets": ("Venus", "Mars", "Saturn"),
        "trigger_houses": (4,),
        "trigger_planets": ("Venus", "Mars", "Rahu"),
        "rins": ("Matru Rin", "Agyat Rin"),
        "en": ("Vehicle decision", "Compare total cost, insurance, safety, and transport needs before buying or renting; the chart cannot establish affordability or safety."),
        "hi": ("वाहन का निर्णय", "खरीद या किराये से पहले कुल खर्च, बीमा, सुरक्षा और आवागमन की जरूरत देखें; कुंडली वहनीयता या सुरक्षा तय नहीं करती।"),
    },
    "house_property": {
        "special_rules": ("Makaan Kundali",),
        "houses": (4,),
        "planets": ("Saturn", "Mars", "Ketu", "Moon"),
        "trigger_houses": (4,),
        "trigger_planets": ("Mars", "Saturn", "Ketu", "Jupiter"),
        "rins": ("Matru Rin", "Bhratri Rin", "Agyat Rin"),
        "en": ("Home and property", "Use title checks, inspection, permits, and independent legal/financial advice. This profile cannot determine whether construction or purchase will complete."),
        "hi": ("घर और संपत्ति", "स्वामित्व-जांच, निरीक्षण, अनुमति और स्वतंत्र कानूनी/वित्तीय सलाह लें। यह विश्लेषण निर्माण या खरीद पूरा होने का समय तय नहीं कर सकता।"),
    },
    "marriage": {
        "houses": (7, 2),
        "planets": ("Venus", "Jupiter", "Moon"),
        "trigger_houses": (7,),
        "trigger_planets": ("Venus", "Jupiter", "Moon"),
        "rins": ("Stri Rin", "Kanya Rin"),
        "en": ("Marriage and relationships", "Use mutual consent, communication, and shared priorities; a chart cannot determine whether or when a relationship will settle."),
        "hi": ("विवाह और संबंध", "आपसी सहमति, संवाद और साझा प्राथमिकताओं को आधार बनाएं; कुंडली संबंध के तय होने का समय या परिणाम निर्धारित नहीं कर सकती।"),
    },
}
_EXTENDED_GOALS = {
    "education": {
        "houses": (4, 9, 11),
        "planets": ("Mercury", "Jupiter"),
        "trigger_houses": (4, 9),
        "trigger_planets": ("Mercury", "Jupiter", "Moon"),
        "rins": ("Pitru Rin", "Agyat Rin"),
        "en": ("Education and academic exams", "Combine steady study planning with real preparation; symbolic indicators reflect focus and learning environments."),
        "hi": ("उच्च शिक्षा और परीक्षा", "नियमित अध्ययन योजना और वास्तविक तैयारी को आधार बनाएं; प्रतीकात्मक संकेत एकाग्रता और सीखने के वातावरण को दर्शाते हैं।"),
    },
    "foreign_travel": {
        "houses": (3, 9, 12),
        "planets": ("Rahu", "Moon", "Jupiter"),
        "trigger_houses": (9, 12),
        "trigger_planets": ("Rahu", "Moon", "Jupiter"),
        "rins": ("Agyat Rin", "Pitru Rin"),
        "en": ("Foreign travel and relocation", "Verify passports, visas, budgets, and travel plans independently; symbolic chart factors cannot replace official clearance."),
        "hi": ("विदेश यात्रा और प्रवास", "पासपोर्ट, वीज़ा, बजट और यात्रा योजना की स्वतंत्र जांच करें; कुंडली के संकेत आधिकारिक अनुमति का विकल्प नहीं हैं।"),
    },
}
_PLANET_HI = {
    "Sun": "सूर्य", "Moon": "चंद्र", "Mars": "मंगल", "Mercury": "बुध",
    "Jupiter": "गुरु", "Venus": "शुक्र", "Saturn": "शनि",
    "Rahu": "राहु", "Ketu": "केतु",
}
_STATE_HI = {"SHUBH": "शुभ", "DHARMI": "धर्मी", "SLEEPING": "सोया हुआ", "MANDA": "मंद"}
_STATE_EN = {"SHUBH": "Shubh", "DHARMI": "Dharmi", "SLEEPING": "Soya Hua", "MANDA": "Manda"}
_NAKSHATRA_LORDS = (
    "Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury",
)
_REMEDIES = {
    "Venus": {
        "en": "For 43 days, keep a small square piece of silver in a clean place at home, or voluntarily offer white sweets or curd through a place of worship that accepts food donations.",
        "hi": "43 दिनों तक घर के स्वच्छ स्थान पर चांदी का छोटा चौकोर टुकड़ा रखें, या किसी ऐसे धार्मिक स्थल पर स्वेच्छा से सफेद मिठाई अथवा दही दें जो खाद्य दान स्वीकार करता हो।",
    },
    "Mars": {
        "en": "For 43 days, offer a modest donation of red lentils through a community kitchen, or support an animal shelter with food approved for its animals.",
        "hi": "43 दिनों तक सामुदायिक रसोई में अपनी सामर्थ्य के अनुसार मसूर दाल दें, या पशु-आश्रय को उसके पशुओं के लिए स्वीकृत आहार उपलब्ध कराने में सहयोग करें।",
    },
    "Jupiter": {
        "en": "For 43 days, apply a small turmeric or saffron tilak if suitable for your skin, and make a modest voluntary donation of chickpeas or turmeric through a place of worship.",
        "hi": "43 दिनों तक त्वचा के अनुकूल हो तो हल्दी या केसर का छोटा तिलक लगाएं, और किसी धार्मिक स्थल के माध्यम से अपनी सामर्थ्य के अनुसार चना दाल या हल्दी का स्वैच्छिक दान करें।",
    },
    "Sun": {
        "en": "For 43 days, offer a modest voluntary donation of wheat or copper utensils to a reputable community kitchen or charity.",
        "hi": "43 दिनों तक किसी विश्वसनीय सामुदायिक रसोई या संस्था को अपनी सामर्थ्य के अनुसार गेहूं अथवा तांबे के बर्तनों का स्वैच्छिक दान करें।",
    },
    "Moon": {
        "en": "For 43 days, make a modest voluntary donation of rice or milk through a reputable community kitchen; keep all food donations hygienic and accepted.",
        "hi": "43 दिनों तक किसी विश्वसनीय सामुदायिक रसोई के माध्यम से अपनी सामर्थ्य के अनुसार चावल या दूध का स्वैच्छिक दान करें; खाद्य दान स्वच्छ और स्वीकार्य रखें।",
    },
    "Saturn": {
        "en": "For 43 days, make a modest voluntary donation of black sesame or a warm blanket through a reputable shelter or charity.",
        "hi": "43 दिनों तक किसी विश्वसनीय आश्रय-गृह या संस्था के माध्यम से अपनी सामर्थ्य के अनुसार काले तिल अथवा गर्म कंबल का स्वैच्छिक दान करें।",
    },
    "Mercury": {
        "en": "For 43 days, make a modest voluntary donation of green gram or school supplies through a reputable community organization.",
        "hi": "43 दिनों तक किसी विश्वसनीय सामुदायिक संस्था के माध्यम से अपनी सामर्थ्य के अनुसार मूंग दाल अथवा शैक्षिक सामग्री का स्वैच्छिक दान करें।",
    },
    "Rahu": {
        "en": "For 43 days, offer a modest voluntary donation of dark-blue cloth or mustard oil through a reputable charity that accepts it.",
        "hi": "43 दिनों तक किसी ऐसी विश्वसनीय संस्था को अपनी सामर्थ्य के अनुसार गहरे नीले कपड़े अथवा सरसों के तेल का स्वैच्छिक दान करें जो इसे स्वीकार करती हो।",
    },
    "Ketu": {
        "en": "For 43 days, support a reputable animal shelter with food approved for its animals, or donate a modest amount of a suitable blanket.",
        "hi": "43 दिनों तक किसी विश्वसनीय पशु-आश्रय को उसके पशुओं के लिए स्वीकृत आहार दें, या अपनी सामर्थ्य के अनुसार उपयोगी कंबल का दान करें।",
    },
}
_PLANET_PARHEZ = {
    "Venus": {
        "en": "Avoid keeping broken electronics, torn footwear, or unclean household goods in living areas; avoid disrespect in close relationships.",
        "hi": "रहने की जगह में टूटे इलेक्ट्रॉनिक सामान, फटे जूते-चप्पल या गंदी घरेलू वस्तुएं न रखें; निकट संबंधों में अपमानजनक व्यवहार से बचें।",
    },
    "Mars": {
        "en": "Avoid avoidable quarrels with siblings and impulsive construction or purchases before safety, budget, and permissions are checked.",
        "hi": "भाई-बहनों से अनावश्यक विवाद और सुरक्षा, बजट तथा अनुमति जांचे बिना जल्दबाजी में निर्माण या खरीद से बचें।",
    },
    "Jupiter": {
        "en": "Avoid false promises and keeping religious idols in a bedroom; do not make a major commitment without checking its terms.",
        "hi": "झूठे वादे न करें और शयनकक्ष में पूजा की मूर्तियां न रखें; शर्तें जांचे बिना बड़ा वचन न दें।",
    },
    "Saturn": {
        "en": "Avoid neglecting agreed duties, unsafe shortcuts, and starting work without checking responsibilities and permissions.",
        "hi": "तय जिम्मेदारियों की उपेक्षा, असुरक्षित शॉर्टकट और जिम्मेदारियां तथा अनुमति जांचे बिना काम शुरू करने से बचें।",
    },
    "Sun": {
        "en": "Avoid insulting elders or misusing authority; keep official and financial records accurate.",
        "hi": "बुजुर्गों का अपमान और अधिकार का दुरुपयोग न करें; आधिकारिक तथा आर्थिक अभिलेख सही रखें।",
    },
    "Moon": {
        "en": "Avoid neglecting family responsibilities and making decisions while upset; keep the home clean and orderly.",
        "hi": "पारिवारिक जिम्मेदारियों की उपेक्षा और व्याकुलता में निर्णय लेने से बचें; घर को स्वच्छ और व्यवस्थित रखें।",
    },
    "Mercury": {
        "en": "Avoid misleading statements, unsigned agreements, and careless handling of documents or accounts.",
        "hi": "भ्रामक बातें, बिना हस्ताक्षर के समझौते और दस्तावेजों अथवा हिसाब-किताब में लापरवाही से बचें।",
    },
    "Rahu": {
        "en": "Avoid secrecy in shared decisions, unsafe shortcuts, and accepting unclear obligations.",
        "hi": "साझा निर्णयों में गोपनीयता, असुरक्षित शॉर्टकट और अस्पष्ट जिम्मेदारियां स्वीकार करने से बचें।",
    },
    "Ketu": {
        "en": "Avoid neglecting maintenance, abandoning agreed duties, and making abrupt decisions without checking consequences.",
        "hi": "देखभाल की उपेक्षा, तय जिम्मेदारियां छोड़ने और परिणाम जांचे बिना अचानक निर्णय लेने से बचें।",
    },
}


def _score_goal(
    goal: dict[str, Any],
    positions: dict[str, dict[str, Any]],
    analysis: dict[str, dict[str, Any]],
) -> tuple[int, list[dict[str, Any]]]:
    weighted_scores: list[tuple[float, float]] = []
    evidence = []
    houses = goal["trigger_houses"]
    house_lords = tuple(dict.fromkeys(HOUSE_LORDS[house] for house in houses))
    relevant_planets = tuple(dict.fromkeys((*goal["trigger_planets"], *house_lords)))

    for house in houses:
        occupants = [planet for planet in positions if positions[planet]["house"] == house]
        if occupants:
            for planet in occupants:
                status = analysis[planet]["status"]
                weighted_scores.append((_STATUS_SCORE[status], 1.6))
                evidence.append({
                    "planet": planet, "house": house, "status": status, "factor": "target_house_occupant",
                })
        else:
            weighted_scores.append((42, 0.8))

    for planet in house_lords:
        item = analysis[planet]
        weighted_scores.append((_STATUS_SCORE[item["status"]], 1.35))
        evidence.append({
            "planet": planet, "house": positions[planet]["house"],
            "status": item["status"], "factor": "fixed_house_lord",
        })

    for planet in goal["trigger_planets"]:
        item = analysis[planet]
        at_pakka_ghar = positions[planet]["house"] == PAKKA_GHAR[planet]
        score = _STATUS_SCORE[item["status"]] + (11 if at_pakka_ghar else 0)
        weighted_scores.append((score, 1.25))
        evidence.append({
            "planet": planet, "house": positions[planet]["house"],
            "status": item["status"], "factor": "natural_karaka_pakka_ghar" if at_pakka_ghar else "natural_karaka",
        })

    annual_analysis = goal.get("annual_analysis", {})
    annual_positions = goal.get("annual_positions", {})
    for planet in relevant_planets:
        if planet not in annual_analysis:
            continue
        annual_status = annual_analysis[planet]["status"]
        annual_house = annual_positions[planet]["house"]
        activated = annual_house in houses
        weighted_scores.append((_STATUS_SCORE[annual_status] + (9 if activated else 0), 0.8))
        evidence.append({
            "planet": planet, "house": annual_house, "status": annual_status,
            "factor": "varshphal_event_house" if activated else "varshphal_significator",
        })

    total_weight = sum(weight for _, weight in weighted_scores)
    score = sum(value * weight for value, weight in weighted_scores) / total_weight
    applicable_rins = goal.get("rins", [])
    for rin in applicable_rins:
        score -= 5
        evidence.append({
            "planet": "Ketu", "house": 8, "status": "MANDA", "factor": f"rin:{rin}",
        })
    if "Makaan Kundali" in goal.get("special_rules", ()):
        saturn_house = positions["Saturn"]["house"]
        if saturn_house in {1, 4, 8, 11}:
            score -= 11
            evidence.append({
                "planet": "Saturn", "house": saturn_house,
                "status": analysis["Saturn"]["status"], "factor": "makaan_saturn_obstruction",
            })
        for planet in ("Mars", "Ketu"):
            if analysis[planet]["status"] in {"MANDA", "SLEEPING"}:
                score -= 7
                evidence.append({
                    "planet": planet, "house": positions[planet]["house"],
                    "status": analysis[planet]["status"], "factor": "makaan_affliction",
                })
    if "vehicle" == goal.get("key"):
        venus = analysis["Venus"]
        if positions["Venus"]["house"] == 4 and venus["status"] in {"MANDA", "SLEEPING"}:
            score -= 9
            evidence.append({
                "planet": "Venus", "house": 4, "status": venus["status"],
                "factor": "fourth_house_venus_affliction",
            })
    return max(15, min(95, round(score))), evidence


def _transit_support(
    instant: datetime,
    ascendant_sign: int,
    target_houses: tuple[int, ...],
) -> list[dict[str, str]]:
    _, sidereal = planetary_longitudes(julian_day(instant))
    support: list[dict[str, str]] = []
    for planet, aspects in (
        ("Jupiter", (0, 4, 6, 8)),
        ("Saturn", (0, 2, 6, 9)),
        ("Mars", (0, 3, 6, 7)),
    ):
        transit_house = (int(sidereal[planet] // 30) - ascendant_sign) % 12 + 1
        touched = sorted({
            ((transit_house - 1 + aspect) % 12) + 1
            for aspect in aspects
        } & set(target_houses))
        if touched:
            support.append({
                "en": f"{planet} transit symbolically contacts house(s) {', '.join(map(str, touched))}.",
                "hi": f"{_PLANET_HI.get(planet, planet)} का गोचर प्रतीकात्मक रूप से {', '.join(map(str, touched))}वें भाव को छूता है।",
            })
    return support


@lru_cache(maxsize=4000)
def _transit_risk_factors(
    transit_day: date,
    ascendant_sign: int,
    natal_houses: tuple[tuple[str, int], ...],
) -> tuple[tuple[str, int, str], ...]:
    instant = datetime.combine(transit_day, datetime.min.time(), timezone.utc) + timedelta(hours=12)
    _, longitudes = planetary_longitudes(julian_day(instant))
    transit_houses = {
        planet: (int(longitude // 30.0) - ascendant_sign) % 12 + 1
        for planet, longitude in longitudes.items()
    }
    results = []
    for planet in ("Saturn", "Mars", "Rahu", "Ketu"):
        house = transit_houses[planet]
        if house in {6, 8, 12}:
            results.append((planet, house, "DUSTHANA_TRANSIT"))
        for natal_planet, natal_house in natal_houses:
            if (
                natal_house == house
                and natal_planet in {"Sun", "Moon", "Venus", "Jupiter"}
                and (
                    natal_planet in ENEMIES.get(planet, set())
                    or planet in ENEMIES.get(natal_planet, set())
                )
            ):
                results.append((planet, house, "TAKKAR"))
    return tuple(dict.fromkeys(results))


def _anniversary(year: int, birth_date: date) -> date:
    return date(year, birth_date.month, min(birth_date.day, monthrange(year, birth_date.month)[1]))


def _annual_intervals(
    report: dict[str, Any],
    target: date,
    horizon: datetime,
) -> list[dict[str, Any]]:
    birth_date = date.fromisoformat(report["birth_details"]["date"])
    natal_positions = report["janam_kundali"]["planetary_positions"]
    intervals: list[dict[str, Any]] = []
    start = datetime.combine(target, datetime.min.time(), timezone.utc)
    while start < horizon:
        local_date = start.date()
        birthday_reached = (local_date.month, local_date.day) >= (
            birth_date.month,
            birth_date.day,
        )
        age = local_date.year - birth_date.year + int(birthday_reached)
        anniversary_this_year = _anniversary(local_date.year, birth_date)
        birthday_year = local_date.year if local_date < anniversary_this_year else local_date.year + 1
        next_birthday = _anniversary(birthday_year, birth_date)
        end = min(datetime.combine(next_birthday, datetime.min.time(), timezone.utc), horizon)
        annual = build_lal_kitab_report(
            natal_positions,
            birth_date=birth_date,
            current_date=local_date,
        )
        intervals.append({
            "start": start,
            "end": end,
            "age": age,
            "positions": annual["varshphal_kundali"]["planetary_positions"],
            "analysis": annual["varshphal_kundali"]["planet_analysis"],
        })
        start = end
    return intervals


def _pratyantardasha_segments(antar: dict[str, Any]) -> list[dict[str, Any]]:
    lord = antar["lord"]
    first_index = NAKSHATRA_LORDS.index(lord)
    parent_start = datetime.fromisoformat(
        antar["unclipped_start_datetime"].replace("Z", "+00:00")
    )
    parent_years = float(antar["duration_years"])
    result = []
    elapsed_years = 0.0
    for offset in range(len(NAKSHATRA_LORDS)):
        child_lord = NAKSHATRA_LORDS[(first_index + offset) % len(NAKSHATRA_LORDS)]
        child_years = parent_years * MAHADASHA_YEARS[child_lord] / 120.0
        child_start = parent_start + timedelta(days=elapsed_years * DASHA_YEAR_DAYS)
        child_end = child_start + timedelta(days=child_years * DASHA_YEAR_DAYS)
        result.append({"lord": child_lord, "start": child_start, "end": child_end})
        elapsed_years += child_years
    return result


def _sukshma_segments(praty: dict[str, Any]) -> list[dict[str, Any]]:
    lord = praty["lord"]
    first_index = NAKSHATRA_LORDS.index(lord)
    parent_years = (praty["end"] - praty["start"]).total_seconds() / (
        DASHA_YEAR_DAYS * 86400.0
    )
    periods = []
    elapsed_years = 0.0
    for offset in range(len(NAKSHATRA_LORDS)):
        sukshma_lord = NAKSHATRA_LORDS[(first_index + offset) % len(NAKSHATRA_LORDS)]
        duration_years = parent_years * MAHADASHA_YEARS[sukshma_lord] / 120.0
        start = praty["start"] + timedelta(days=elapsed_years * DASHA_YEAR_DAYS)
        end = start + timedelta(days=duration_years * DASHA_YEAR_DAYS)
        periods.append({"lord": sukshma_lord, "start": start, "end": end})
        elapsed_years += duration_years
    return periods


def _peak_transit_window(
    start: datetime,
    end: datetime,
    sukshma_lord: str,
    outer_start: datetime,
    outer_end: datetime,
) -> tuple[datetime, datetime, datetime] | None:
    cursor = start.replace(hour=12, minute=0, second=0, microsecond=0)
    if cursor < start:
        cursor += timedelta(days=1)
    matched = None
    while cursor < end:
        if sukshma_lord in _transit_nakshatra_lords(cursor.date()):
            matched = cursor
            break
        cursor += timedelta(days=1)
    if matched is None:
        return None
    peak_start = max(outer_start, matched - timedelta(days=2))
    peak_end = min(outer_end, matched + timedelta(days=3))
    if (peak_end - peak_start).days < 3:
        peak_start = max(outer_start, peak_end - timedelta(days=3))
        peak_end = min(outer_end, peak_start + timedelta(days=7))
    return peak_start, peak_end, matched


@lru_cache(maxsize=4000)
def _transit_nakshatra_lords(transit_day: date) -> frozenset[str]:
    instant = datetime.combine(transit_day, datetime.min.time(), timezone.utc) + timedelta(hours=12)
    _, longitudes = planetary_longitudes(julian_day(instant))
    return frozenset(
        _NAKSHATRA_LORDS[
            int(longitudes[planet] // (360.0 / 27.0)) % len(_NAKSHATRA_LORDS)
        ]
        for planet in ("Moon", "Sun", "Jupiter")
    )


def _event_window_reason(
    goal: dict[str, Any],
    maha_lord: str,
    antar_lord: str,
    praty_lord: str,
    annual_planets: list[tuple[str, int]],
    transit_notes: list[dict[str, str]],
) -> dict[str, str]:
    house_lords = tuple(dict.fromkeys(HOUSE_LORDS[house] for house in goal["trigger_houses"]))
    trigger_planets = set(goal["trigger_planets"]) | set(house_lords)
    dasha_lords = [maha_lord, antar_lord, praty_lord]
    triggered_lords = list(dict.fromkeys(lord for lord in dasha_lords if lord in trigger_planets))
    en_reasons = []
    hi_reasons = []
    if triggered_lords:
        names_en = ", ".join(triggered_lords)
        names_hi = ", ".join(_PLANET_HI[planet] for planet in triggered_lords)
        en_reasons.append(f"{names_en} directly rules a {goal['en'][0].lower()} significator in this Dasha sequence.")
        hi_reasons.append(f"{names_hi} की दशा-श्रृंखला इस विषय के कारक ग्रह या भाव-स्वामी को सीधे सक्रिय करती है।")
    if annual_planets:
        names_en = ", ".join(f"{planet} in house {house}" for planet, house in annual_planets)
        names_hi = ", ".join(
            f"{_PLANET_HI[planet]} {house}वें भाव में"
            for planet, house in annual_planets
        )
        en_reasons.append(f"The age-based Varshphal rotation places event significator(s) {names_en}.")
        hi_reasons.append(f"आयु-आधारित वर्षफल परिवर्तन में विषय के कारक {names_hi} में आए हैं।")
    if transit_notes:
        en_reasons.extend(note["en"] for note in transit_notes)
        hi_reasons.extend(note["hi"] for note in transit_notes)
    if not en_reasons:
        en_reasons.append("This interval meets the selected event's Dasha or Varshphal activation rules.")
        hi_reasons.append("यह अवधि चुने हुए विषय के दशा या वर्षफल सक्रियता-नियमों से मेल खाती है।")
    return {"en": " ".join(en_reasons), "hi": " ".join(hi_reasons)}


def _event_remedy(
    goal: dict[str, Any],
    natal_positions: dict[str, dict[str, Any]],
    natal_analysis: dict[str, dict[str, Any]],
    annual_positions: dict[str, dict[str, Any]],
    annual_analysis: dict[str, dict[str, Any]],
    first_window: dict[str, Any] | None,
) -> dict[str, Any]:
    house_lords = tuple(dict.fromkeys(HOUSE_LORDS[house] for house in goal["trigger_houses"]))
    candidates = tuple(dict.fromkeys((*goal["trigger_planets"], *house_lords)))
    state_rank = {"MANDA": 0, "SLEEPING": 1, "SHUBH": 2, "DHARMI": 3}

    def candidate_rank(planet: str) -> tuple[int, int, int]:
        natal_state = natal_analysis[planet]["status"]
        annual_state = annual_analysis[planet]["status"]
        worst_state = min((natal_state, annual_state), key=lambda state: state_rank[state])
        target_house = int(natal_positions[planet]["house"] in goal["trigger_houses"])
        if first_window and planet in {
            first_window["mahadasha_lord"],
            first_window["antardasha_lord"],
            first_window["pratyantardasha_lord"],
        }:
            is_period_lord = 0
        else:
            is_period_lord = 1
        return state_rank[worst_state], -target_house, is_period_lord

    planet = min(candidates, key=candidate_rank)
    natal_state = natal_analysis[planet]["status"]
    annual_state = annual_analysis[planet]["status"]
    status = min((natal_state, annual_state), key=lambda state: state_rank[state])
    house = int(natal_positions[planet]["house"])
    if goal.get("key") == "vehicle" and natal_positions["Venus"]["house"] == 4:
        if natal_analysis["Venus"]["status"] in {"SLEEPING", "MANDA"}:
            planet, house, status = "Venus", 4, natal_analysis["Venus"]["status"]
    reason = {
        "en": f"{planet} is the most pressured relevant significator in the birth and annual charts ({_STATE_EN[status]}, natal house {house}).",
        "hi": f"जन्म और वर्षफल कुंडली में {_PLANET_HI[planet]} संबंधित कारकों में अधिक बाधित है ({_STATE_HI[status]}, जन्म भाव {house})।",
    }
    return {
        "planet": planet,
        "house": house,
        "status": status,
        "status_label": {"en": _STATE_EN[status], "hi": _STATE_HI[status]},
        "reason": reason,
        "action": _REMEDIES[planet],
        "parhez": _PLANET_PARHEZ[planet],
        "duration_days": 43,
        "optional": True,
    }


def _period_details(lord: str, start: str, end: str) -> dict[str, str]:
    return {"lord": lord, "start_datetime": start, "end_datetime": end}


def _planet_breakdown(
    planet: str,
    natal_positions: dict[str, dict[str, Any]],
    natal_analysis: dict[str, dict[str, Any]],
    annual_positions: dict[str, dict[str, Any]],
    annual_analysis: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    natal_status = natal_analysis[planet]["status"]
    annual_status = annual_analysis[planet]["status"]
    return {
        "planet": planet,
        "janam_house": natal_positions[planet]["house"],
        "janam_status": natal_status,
        "varshphal_house": annual_positions[planet]["house"],
        "varshphal_status": annual_status,
        "status_labels": {
            "en": {"janam": _STATE_EN[natal_status], "varshphal": _STATE_EN[annual_status]},
            "hi": {"janam": _STATE_HI[natal_status], "varshphal": _STATE_HI[annual_status]},
        },
        "remedy": {
            "action": _REMEDIES[planet],
            "parhez": _PLANET_PARHEZ[planet],
            "duration_days": 43,
            "optional": True,
        },
    }


def _risk_alerts(
    goal_key: str,
    windows: list[dict[str, Any]],
    annual_intervals: list[dict[str, Any]],
    natal_positions: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    alerts = []
    seen = set()
    for window in windows:
        pressure_planets = []
        if window["transit_risks"]:
            pressure_planets.extend(
                item["planet"] for item in window["transit_risks"]
            )
        for item in window["responsible_planets"]:
            if item["janam_status"] == "MANDA" or item["varshphal_status"] == "MANDA":
                pressure_planets.append(item["planet"])
        annual = next(
            (item for item in annual_intervals if item["age"] == window["annual_age"]),
            annual_intervals[0],
        )
        for planet in ("Saturn", "Mars", "Rahu", "Ketu"):
            if (
                annual["positions"][planet]["house"] in {6, 8, 12}
                and annual["analysis"][planet]["status"] == "MANDA"
            ):
                pressure_planets.append(planet)
        if not pressure_planets:
            dasha_lords = (
                window["mahadasha_lord"], window["antardasha_lord"],
                window["pratyantardasha_lord"], window["sukshma_dasha_lord"],
            )
            pressure_planets = [
                planet for planet in dasha_lords
                if planet in {"Saturn", "Mars", "Rahu", "Ketu"}
            ]
        if not pressure_planets:
            continue
        planet = pressure_planets[0]
        marker = (window["start_date"], window["end_date"], planet)
        if marker in seen:
            continue
        seen.add(marker)
        alerts.append({
            "start_date": window["start_date"],
            "end_date": window["end_date"],
            "planet": planet,
            "janam_house": natal_positions[planet]["house"],
            "varshphal_house": annual["positions"][planet]["house"],
            "status": annual["analysis"][planet]["status"],
            "dasha_chain": window["dasha_chain"],
            "responsible_planets": window["responsible_planets"],
            "cause": window["transit_risks"][0]["cause"]
            if window["transit_risks"] and window["transit_risks"][0]["planet"] == planet
            else {
                "en": f"{planet} is under pressure in the annual chart or active Dasha chain; review commitments involving this topic carefully.",
                "hi": f"वर्षफल कुंडली या सक्रिय दशा-श्रृंखला में {_PLANET_HI[planet]} बाधित है; इस विषय से जुड़े निर्णय सावधानी से जांचें।",
            },
            "trigger_type": window["transit_risks"][0]["type"]
            if window["transit_risks"] and window["transit_risks"][0]["planet"] == planet
            else "DASHA_OR_VARSHAPHAL_PRESSURE",
            "parhez": _PLANET_PARHEZ[planet],
            "preventive_note": {
                "en": "Avoid new borrowing, lending, or irreversible commitments without independent affordability, contract, and safety checks.",
                "hi": "स्वतंत्र वहनीयता, अनुबंध और सुरक्षा-जांच के बिना नया कर्ज, उधार देना या अपरिवर्तनीय प्रतिबद्धता न करें।",
            },
        })
        if len(alerts) == 3:
            break
    return alerts


def _rin_activation(
    report: dict[str, Any],
    annual_intervals: list[dict[str, Any]],
    target: date,
    limit: datetime,
) -> list[dict[str, Any]]:
    rin_planets = {
        "Pitru Rin": ("Sun", "Jupiter", "Saturn", "Rahu", "Ketu"),
        "Matru Rin": ("Moon", "Saturn", "Rahu", "Ketu"),
        "Bhratri Rin": ("Mars", "Saturn", "Ketu"),
        "Stri Rin": ("Venus", "Saturn", "Rahu", "Ketu"),
        "Kanya Rin": ("Mercury", "Venus", "Saturn", "Rahu", "Ketu"),
        "Agyat Rin": ("Ketu", "Rahu", "Saturn"),
    }
    remedies_hi = {
        "Pitru Rin": "परिवार की सहमति से बुजुर्गों की सेवा या जरूरतमंदों के लिए अन्नदान करें।",
        "Matru Rin": "माता या देखभाल करने वाले की सहमति से सहायता करें और किसी सामुदायिक रसोई में अन्नदान करें।",
        "Bhratri Rin": "भाई-बहनों से संबंधों में न्याय रखें और सामर्थ्य अनुसार जरूरतमंद विद्यार्थी की सहायता करें।",
        "Stri Rin": "महिलाओं के सम्मान और सहमति को प्राथमिकता दें तथा विश्वसनीय महिला-सहायता संस्था को स्वैच्छिक दान दें।",
        "Kanya Rin": "परिवार की सहमति से बालिकाओं की शिक्षा के लिए विश्वसनीय संस्था को शैक्षिक सामग्री दें।",
        "Agyat Rin": "बिना प्रतिफल की अपेक्षा के सुरक्षित, स्वैच्छिक सामुदायिक सेवा करें।",
    }
    remedies_en = {
        "Pitru Rin": "With family consent, serve elders or donate food to people in need.",
        "Matru Rin": "Offer agreed support to a mother or caregiver and donate food through a community kitchen.",
        "Bhratri Rin": "Act fairly with siblings and support a student in need within your means.",
        "Stri Rin": "Prioritize women's dignity and consent; make a voluntary donation to a reputable women-support organization.",
        "Kanya Rin": "With family consent, donate learning materials through a reputable girls' education organization.",
        "Agyat Rin": "Choose safe, voluntary community service without expecting a return.",
    }
    rin_names_hi = {
        "Pitru Rin": "पितृ ऋण",
        "Matru Rin": "मातृ ऋण",
        "Bhratri Rin": "भ्रातृ ऋण",
        "Stri Rin": "स्त्री ऋण",
        "Kanya Rin": "कन्या ऋण",
        "Agyat Rin": "अज्ञात ऋण",
    }
    dasha = report["vimshottari_dasha"]
    matches = []
    for rin in report.get("karmic_rins", []):
        name = rin["name"]
        if name not in rin_planets:
            continue
        planets = rin_planets[name]
        annual_years = [
            {"age": annual["age"], "start_date": annual["start"].date().isoformat(),
             "end_date": annual["end"].date().isoformat()}
            for annual in annual_intervals
            if any(
                annual["positions"][planet]["house"] in {4, 6, 8, 12}
                and annual["analysis"][planet]["status"] in {"MANDA", "SLEEPING"}
                for planet in planets
            )
        ]
        dasha_periods = []
        for maha in dasha["mahadashas"]:
            if maha["lord"] not in planets:
                continue
            for antar in maha["antardashas"]:
                if antar["lord"] not in planets:
                    continue
                start = datetime.fromisoformat(antar["unclipped_start_datetime"].replace("Z", "+00:00"))
                end = datetime.fromisoformat(antar["unclipped_end_datetime"].replace("Z", "+00:00"))
                if end <= datetime.combine(target, datetime.min.time(), timezone.utc) or start >= limit:
                    continue
                dasha_periods.append({
                    "mahadasha_lord": maha["lord"],
                    "antardasha_lord": antar["lord"],
                    "start_date": max(start, datetime.combine(target, datetime.min.time(), timezone.utc)).date().isoformat(),
                    "end_date": min(end, limit).date().isoformat(),
                })
        matches.append({
            "name": {"en": name, "hi": rin_names_hi[name]},
            "matched_positions": rin.get("matched_positions", []),
            "active_ages": annual_years,
            "active_dasha_periods": dasha_periods[:3],
            "collective_family_remedy": {"hi": remedies_hi[name], "en": remedies_en[name]},
        })
    return matches


def _career_suitability(
    report: dict[str, Any],
    current_annual: dict[str, Any],
) -> dict[str, Any]:
    natal_positions = report["janam_kundali"]["planetary_positions"]
    natal_analysis = report["janam_kundali"]["planet_analysis"]
    active_rins = {rin["name"] for rin in report.get("karmic_rins", [])}
    job = {
        **_GOALS["job_career"],
        "rins": [rin for rin in _GOALS["job_career"]["rins"] if rin in active_rins],
    }
    business = {
        **_GOALS["business_startup"],
        "rins": [rin for rin in _GOALS["business_startup"]["rins"] if rin in active_rins],
    }
    job_score_natal, _ = _score_goal(job, natal_positions, natal_analysis)
    business_score_natal, _ = _score_goal(business, natal_positions, natal_analysis)
    job_score_annual, _ = _score_goal(
        job, current_annual["positions"], current_annual["analysis"]
    )
    business_score_annual, _ = _score_goal(
        business, current_annual["positions"], current_annual["analysis"]
    )
    job_score = round(job_score_natal * 0.6 + job_score_annual * 0.4)
    business_score = round(business_score_natal * 0.6 + business_score_annual * 0.4)
    difference = abs(job_score - business_score)
    stronger = "job_career" if job_score >= business_score else "business_startup"
    if difference < 5:
        en = "Job and business indicators are closely balanced; compare real costs, skills, and opportunities."
        hi = "नौकरी और व्यापार के संकेत लगभग बराबर हैं; वास्तविक खर्च, कौशल और अवसरों की तुलना करें।"
    elif stronger == "job_career":
        en = "The service/job indicators score higher in the Janam and active Varshphal profile."
        hi = "जन्म और सक्रिय वर्षफल संकेतों में नौकरी/सेवा का पक्ष अधिक मजबूत है।"
    else:
        en = "The trade/partnership indicators score higher in the Janam and active Varshphal profile."
        hi = "जन्म और सक्रिय वर्षफल संकेतों में व्यापार/साझेदारी का पक्ष अधिक मजबूत है।"
    return {
        "job_score": job_score,
        "business_score": business_score,
        "stronger_path": stronger if difference >= 5 else "balanced",
        "verdict": {"en": en, "hi": hi},
        "notice": {
            "en": "This compares symbolic chart factors only; it is not career or financial advice.",
            "hi": "यह केवल प्रतीकात्मक कुंडली-संकेतों की तुलना है; यह करियर या वित्तीय सलाह नहीं है।",
        },
    }


def build_event_analysis(report: dict[str, Any], goal_key: str) -> dict[str, Any]:
    all_goals = {**_GOALS, **_EXTENDED_GOALS}
    if goal_key not in all_goals:
        raise ValueError(f"Unsupported event goal: {goal_key}")
    goal = {**all_goals[goal_key], "key": goal_key}
    natal = report["janam_kundali"]
    target = date.fromisoformat(report["vimshottari_dasha"]["target_date"])
    birth_date = date.fromisoformat(report["birth_details"]["date"])
    dasha = report["vimshottari_dasha"]
    target_instant = datetime.combine(target, datetime.min.time(), timezone.utc)
    limit = target_instant + timedelta(days=DASHA_YEAR_DAYS * 6)
    annual_intervals = _annual_intervals(report, target, limit)
    current_annual = annual_intervals[0]
    goal_for_score = {
        **goal,
        "annual_analysis": current_annual["analysis"],
        "annual_positions": current_annual["positions"],
        "rins": [
            rin["name"] for rin in report.get("karmic_rins", [])
            if rin["name"] in goal["rins"]
        ],
    }
    combined_score, evidence = _score_goal(
        goal_for_score,
        natal["planetary_positions"],
        natal["planet_analysis"],
    )
    lifecycle = build_cycle_lifecycle(dasha, natal["planet_analysis"])
    lifecycle["transit_cycle"] = report["gochar_analysis"]["sade_sati_dhaiya"]["lifecycle"]
    target_houses = set(goal["houses"]) | {6, 8, 12}
    afflicting_planets = [
        planet for planet in ("Saturn", "Rahu", "Ketu", "Mars")
        if any(
            chart[planet]["house"] in target_houses and chart[planet]["status"] == "MANDA"
            for chart in (natal["planet_analysis"], current_annual["analysis"])
        )
    ]
    supportive_planets = [
        planet for planet in ("Jupiter", "Mercury", "Moon", "Sun")
        if any(
            chart[planet]["house"] in goal["houses"] and chart[planet]["status"] in {"SHUBH", "DHARMI"}
            for chart in (natal["planet_analysis"], current_annual["analysis"])
        )
    ]
    ease_score = max(1, min(10, round(combined_score / 10) - 2 * bool(afflicting_planets) + bool(supportive_planets)))
    if ease_score <= 3:
        hardship_tier = {
            "code": "HIGH_HARDSHIP",
            "label": {"en": "High hardship", "hi": "उच्च संघर्ष"},
            "explanation": {
                "en": f"{', '.join(afflicting_planets)} has Manda status in a relevant or difficult house; expect extra review, delay, or financial/legal pressure and seek qualified advice.",
                "hi": (
                    f"{' और '.join(_PLANET_HI[planet] for planet in afflicting_planets)} की बाधित स्थिति संबंधित या कठिन भाव में है; अतिरिक्त समीक्षा, देरी या वित्तीय/कानूनी दबाव संभव है और योग्य सलाह लें।"
                    if afflicting_planets else "मिश्रित ग्रह-संकेतों के कारण अतिरिक्त समीक्षा और व्यावहारिक तैयारी उचित है।"
                ),
            },
        }
    elif ease_score <= 6:
        hardship_tier = {
            "code": "MODERATE_EFFORT",
            "label": {"en": "Moderate effort — optional Upay", "hi": "मध्यम प्रयास — वैकल्पिक उपाय"},
            "explanation": {
                "en": "Mixed or sleeping indicators suggest steady effort, careful verification, and practical preparation; any 43-day practice is optional.",
                "hi": "मिश्रित या सुप्त संकेत नियमित प्रयास, सावधानीपूर्वक जांच और व्यावहारिक तैयारी का सुझाव देते हैं; ४३-दिन का उपाय वैकल्पिक है।",
            },
        }
    else:
        hardship_tier = {
            "code": "SMOOTH_RESOLUTION",
            "label": {"en": "Smoother progress indicated", "hi": "सुगम समाधान के संकेत"},
            "explanation": {
                "en": f"Supportive placements, including {', '.join(supportive_planets) or 'benefic significators'}, favor timely help or smoother progress; verify practical details.",
                "hi": f"सहायक स्थितियां, जिनमें {'، '.join(_PLANET_HI[planet] for planet in supportive_planets) or 'शुभ कारक'} शामिल हैं, समय पर सहायता या सहज प्रगति का संकेत देती हैं; व्यावहारिक विवरण जांचें।",
            },
        }
    houses = goal["trigger_houses"]
    house_lords = tuple(dict.fromkeys(HOUSE_LORDS[house] for house in houses))
    dasha_significators = set(goal["trigger_planets"]) | set(house_lords)
    financial_pressure_significators = (
        set(("Saturn", "Rahu", "Mars"))
        | {HOUSE_LORDS[house] for house in (6, 8, 12)}
    ) if goal_key == "wealth_debt" else set()
    candidates = []
    for maha in dasha["mahadashas"]:
        for antar in maha["antardashas"]:
            antar_start = datetime.fromisoformat(antar["unclipped_start_datetime"].replace("Z", "+00:00"))
            antar_end = datetime.fromisoformat(antar["unclipped_end_datetime"].replace("Z", "+00:00"))
            praty_periods = _pratyantardasha_segments(antar)
            for praty in praty_periods:
                dasha_start = max(target_instant, antar_start, praty["start"])
                dasha_end = min(limit, antar_end, praty["end"])
                if dasha_end <= dasha_start:
                    continue
                dasha_hits = [
                    lord for lord in (maha["lord"], antar["lord"], praty["lord"])
                    if lord in dasha_significators
                ]
                for annual in annual_intervals:
                    start = max(dasha_start, annual["start"])
                    end = min(dasha_end, annual["end"])
                    if end <= start:
                        continue
                    annual_activations = [
                        (planet, position["house"])
                        for planet, position in annual["positions"].items()
                        if position["house"] in goal["trigger_houses"]
                        and planet in dasha_significators
                    ]
                    pressure_annual_activations = [
                        (planet, position["house"])
                        for planet, position in annual["positions"].items()
                        if position["house"] in {6, 8, 12}
                        and planet in financial_pressure_significators
                        and annual["analysis"][planet]["status"] in {"MANDA", "SLEEPING"}
                    ]
                    pressure_dasha_hits = [
                        lord for lord in (maha["lord"], antar["lord"], praty["lord"])
                        if lord in financial_pressure_significators
                    ]
                    if not dasha_hits and not annual_activations and not pressure_annual_activations and not pressure_dasha_hits:
                        continue
                    for sukshma in _sukshma_segments(praty):
                        segment_start = max(start, sukshma["start"])
                        segment_end = min(end, sukshma["end"])
                        if segment_end <= segment_start:
                            continue
                        peak = _peak_transit_window(
                            segment_start,
                            segment_end,
                            sukshma["lord"],
                            dasha_start,
                            dasha_end,
                        )
                        if peak is None:
                            continue
                        peak_start, peak_end, transit_peak = peak
                        midpoint = peak_start + (peak_end - peak_start) / 2
                        transit_notes = _transit_support(transit_peak, report["ascendant_sign"], houses)
                        transit_risks = _transit_risk_factors(
                            transit_peak.date(),
                            report["ascendant_sign"],
                            tuple(sorted(
                                (planet, position["house"])
                                for planet, position in natal["planetary_positions"].items()
                            )),
                        )
                        caution_planets = []
                        for lord in dict.fromkeys((maha["lord"], antar["lord"], praty["lord"], sukshma["lord"])):
                            if (
                                lord in {"Mars", "Saturn", "Rahu", "Ketu"}
                                and natal["planetary_positions"][lord]["house"] in {6, 8, 12}
                                and natal["planet_analysis"][lord]["status"] in {"MANDA", "SLEEPING"}
                            ):
                                caution_planets.append(lord)
                        reason = _event_window_reason(
                            goal,
                            maha["lord"],
                            antar["lord"],
                            praty["lord"],
                            annual_activations,
                            transit_notes,
                        )
                        if pressure_dasha_hits or pressure_annual_activations:
                            reason["en"] += " Debt-pressure track: a 6th/8th/12th-house lord or a pressured Saturn, Rahu, or Mars is active; avoid new borrowing or lending without independent financial review."
                            reason["hi"] += " कर्ज-दबाव संकेत: छठे/आठवें/बारहवें भाव का स्वामी अथवा बाधित शनि, राहु या मंगल सक्रिय है; स्वतंत्र वित्तीय समीक्षा के बिना नया कर्ज या उधार देने से बचें।"
                        reason["en"] += f" The {sukshma['lord']} Sukshma period aligns with a Moon, Sun, or Jupiter transit through a nakshatra ruled by the same planet."
                        reason["hi"] += f" { _PLANET_HI[sukshma['lord']] } की सूक्ष्म दशा में चंद्र, सूर्य या गुरु उसी ग्रह-स्वामी वाले नक्षत्र से गुजरता है।"
                        risk_causes = [
                            planet for planet in ("Saturn", "Mars", "Rahu", "Ketu")
                            if (
                                annual["analysis"][planet]["house"] in {6, 8, 12}
                                and annual["analysis"][planet]["status"] == "MANDA"
                            )
                        ]
                        pressure_track = goal_key == "wealth_debt" and (
                            bool(risk_causes or pressure_annual_activations or pressure_dasha_hits)
                            or any(lord in {"Saturn", "Mars", "Rahu", "Ketu"} for lord in dasha_hits)
                        )
                        relief_track = goal_key == "wealth_debt" and (
                            bool(annual_activations)
                            or any(lord in {"Jupiter", "Moon", "Mercury"} for lord in dasha_hits)
                        )
                        dasha_chain = {
                            "mahadasha": _period_details(maha["lord"], maha["unclipped_start_datetime"], maha["unclipped_end_datetime"]),
                            "antardasha": _period_details(antar["lord"], antar["unclipped_start_datetime"], antar["unclipped_end_datetime"]),
                            "pratyantardasha": {
                                "lord": praty["lord"],
                                "start_datetime": praty["start"].isoformat().replace("+00:00", "Z"),
                                "end_datetime": praty["end"].isoformat().replace("+00:00", "Z"),
                            },
                            "sukshma_dasha": {
                                "lord": sukshma["lord"],
                                "start_datetime": sukshma["start"].isoformat().replace("+00:00", "Z"),
                                "end_datetime": sukshma["end"].isoformat().replace("+00:00", "Z"),
                            },
                        }
                        responsible_planets = list(dict.fromkeys(
                            lord for lord in (maha["lord"], antar["lord"], praty["lord"], sukshma["lord"])
                            if lord in dasha_significators
                        ))
                        if not responsible_planets:
                            responsible_planets = list(dict.fromkeys(planet for planet, _ in annual_activations))
                        if not responsible_planets:
                            responsible_planets = list(dict.fromkeys(
                                pressure_dasha_hits
                                + [planet for planet, _ in pressure_annual_activations]
                            ))
                        breakdown = [
                            _planet_breakdown(
                                planet,
                                natal["planetary_positions"],
                                natal["planet_analysis"],
                                annual["positions"],
                                annual["analysis"],
                            )
                            for planet in responsible_planets
                        ]
                        rank_score = (
                            sum(_STATUS_SCORE[natal["planet_analysis"][lord]["status"]] for lord in set(dasha_hits))
                            / max(1, len(set(dasha_hits)))
                            + (14 if annual_activations else 0)
                            + (6 if transit_notes else 0)
                        )
                        candidates.append({
                            "start_date": start.date().isoformat(),
                            "end_date": end.date().isoformat(),
                            "peak_window_start": peak_start.date().isoformat(),
                            "peak_window_end": peak_end.date().isoformat(),
                            "midpoint_date": midpoint.date().isoformat(),
                            "transit_peak_date": transit_peak.date().isoformat(),
                            "mahadasha_lord": maha["lord"],
                            "antardasha_lord": antar["lord"],
                            "pratyantardasha_lord": praty["lord"],
                            "sukshma_dasha_lord": sukshma["lord"],
                            "dasha_chain": dasha_chain,
                            "reason": reason,
                            "supporting_transits": transit_notes,
                            "transit_risks": [
                                {
                                    "planet": planet,
                                    "house": house,
                                    "type": risk_type,
                                    "cause": {
                                        "en": (
                                            f"{planet} transit activates challenging house {house}."
                                            if risk_type == "DUSTHANA_TRANSIT"
                                            else f"{planet} transit forms a Lal Kitab-style Takkar with a natal sensitive planet in house {house}."
                                        ),
                                        "hi": (
                                            f"{_PLANET_HI[planet]} का गोचर चुनौतीपूर्ण {house}वें भाव को सक्रिय करता है।"
                                            if risk_type == "DUSTHANA_TRANSIT"
                                            else f"{_PLANET_HI[planet]} का गोचर {house}वें भाव में जन्म के संवेदनशील ग्रह से लाल किताब शैली की टक्कर बनाता है।"
                                        ),
                                    },
                                }
                                for planet, house, risk_type in transit_risks
                            ],
                            "responsible_planets": breakdown,
                            "annual_age": annual["age"],
                            "caution": bool(caution_planets),
                            "caution_reason": {
                                "en": "Caution: " + ", ".join(caution_planets) + " is a pressured malefic in house 6, 8, or 12; this is not a medical assessment.",
                                "hi": "सावधानी: " + ", ".join(_PLANET_HI[planet] for planet in caution_planets) + " का 6, 8 या 12वें भाव में बाधित होना इस प्रतीकात्मक नियम का संकेत है; यह चिकित्सकीय आकलन नहीं है।",
                            } if caution_planets else None,
                            "financial_pressure": pressure_track,
                            "financial_relief": relief_track,
                            "rank_score": rank_score,
                        })
    candidates.sort(key=lambda item: (-item["rank_score"], item["start_date"]))
    windows = []
    selected_pairs = set()
    selected_dates = set()
    for item in candidates:
        pair = (item["mahadasha_lord"], item["antardasha_lord"])
        dates = (item["start_date"], item["end_date"])
        if pair in selected_pairs or dates in selected_dates:
            continue
        windows.append({key: value for key, value in item.items() if key != "rank_score"})
        selected_pairs.add(pair)
        selected_dates.add(dates)
        if len(windows) == 3:
            break
    if len(windows) < 3:
        for item in candidates:
            dates = (item["start_date"], item["end_date"])
            if dates in selected_dates:
                continue
            windows.append({key: value for key, value in item.items() if key != "rank_score"})
            selected_dates.add(dates)
            if len(windows) == 3:
                break
    risk_alerts = _risk_alerts(
        goal_key,
        [{key: value for key, value in item.items() if key != "rank_score"} for item in candidates],
        annual_intervals,
        natal["planetary_positions"],
    )
    for window in windows:
        window["ease_vs_hardship_score"] = ease_score
        window["hardship_tier"] = hardship_tier
        window["lifecycle"] = lifecycle
    financial_tracks = None
    if goal_key == "wealth_debt":
        financial_tracks = {
            "pressure": [
                {key: value for key, value in item.items() if key != "rank_score"}
                for item in candidates if item["financial_pressure"]
            ][:3],
            "relief": [
                {key: value for key, value in item.items() if key != "rank_score"}
                for item in candidates if item["financial_relief"]
            ][:3],
        }

    remedy = _event_remedy(
        goal,
        natal["planetary_positions"],
        natal["planet_analysis"],
        current_annual["positions"],
        current_annual["analysis"],
        windows[0] if windows else None,
    )
    verdict = (
        "STRONG_YOGA" if combined_score >= 72
        else "CONDITIONAL_UPAY" if combined_score >= 48
        else "DELAYED"
    )
    if verdict == "STRONG_YOGA":
        verdict_label = {
            "en": "Yes — Strong Yoga — Proceed after practical checks",
            "hi": "हाँ — प्रबल योग — व्यावहारिक जांच के बाद आगे बढ़ें",
        }
    elif verdict == "CONDITIONAL_UPAY":
        next_window = windows[0]["start_date"] if windows else None
        if goal_key == "vehicle" and remedy["planet"] == "Venus" and remedy["house"] == 4:
            verdict_label = {
                "en": f"Conditional — complete the 43-day Upay first; review vehicle plans from {next_window or 'the next matching period'}.",
                "hi": f"उपाय के बाद सफलता — पहले 43-दिन का उपाय करें; वाहन की योजना {next_window or 'अगली अनुकूल अवधि'} से जांचें।",
            }
        else:
            verdict_label = {
                "en": f"Conditional — address {remedy['planet']} ({_STATE_EN[remedy['status']]}) with the optional 43-day Upay before reviewing the window.",
                "hi": f"उपाय के बाद सफलता — अवधि पर विचार करने से पहले {_PLANET_HI[remedy['planet']]} की {_STATE_HI[remedy['status']]} स्थिति के लिए वैकल्पिक 43-दिन का उपाय करें।",
            }
    else:
        obstruction = next(
            (item for item in evidence if item["factor"] in {"makaan_saturn_obstruction", "makaan_affliction", "fourth_house_venus_affliction"} or item["factor"].startswith("rin:")),
            None,
        )
        obstruction_hi = (
            f"{_PLANET_HI[obstruction['planet']]} की स्थिति/ऋण-संकेत"
            if obstruction else f"{_PLANET_HI[remedy['planet']]} की {_STATE_HI[remedy['status']]} स्थिति"
        )
        obstruction_en = (
            f"{obstruction['planet']} condition or Rin indicator"
            if obstruction else f"{remedy['planet']} in {_STATE_EN[remedy['status']]} state"
        )
        next_window = windows[0]["start_date"] if windows else None
        verdict_label = {
            "en": f"Delayed — review the {obstruction_en} and wait for a matching window{f' from {next_window}' if next_window else ''}.",
            "hi": f"अभी टालें / विलंब — {obstruction_hi} की समीक्षा करें और अगली अनुकूल अवधि{f' ({next_window})' if next_window else ''} तक प्रतीक्षा करें।",
        }

    return {
        "goal": goal_key,
        "title": {"en": goal["en"][0], "hi": goal["hi"][0]},
        "summary": {"en": goal["en"][1], "hi": goal["hi"][1]},
        "promise_score": combined_score,
        "ease_vs_hardship_score": ease_score,
        "hardship_tier": hardship_tier,
        "lifecycle": lifecycle,
        "verdict": verdict,
        "verdict_label": verdict_label,
        "evidence": evidence,
        "varshphal": {
            "running_age": current_annual["age"],
            "score": round(sum(_STATUS_SCORE[current_annual["analysis"][planet]["status"]] for planet in goal["trigger_planets"]) / len(goal["trigger_planets"])),
            "relevant_planets": [
                {"planet": planet, "house": current_annual["positions"][planet]["house"], "status": current_annual["analysis"][planet]["status"]}
                for planet in goal["trigger_planets"]
            ],
        },
        "candidate_windows": windows,
        "risk_alerts": risk_alerts,
        "financial_tracks": financial_tracks,
        "karmic_rin_activation": _rin_activation(
            report, annual_intervals, target, limit
        ) if goal_key == "wealth_debt" else [],
        "career_suitability": _career_suitability(report, current_annual)
        if goal_key in {"job_career", "business_startup"} else None,
        "window_method": {
            "en": "The next six years are split at exact Vimshottari Antardasha and Pratyantardasha boundaries and the app's annual Varshphal birthday rotations. Only a Dasha lord or shifted event significator that directly matches the selected event's houses/planets qualifies; Jupiter/Saturn contacts rank and explain these intervals. Dates and peak windows are symbolic review periods, not event predictions or guarantees.",
            "hi": "अगले छह वर्षों को विंशोत्तरी अंतरदशा और प्रत्यंतरदशा की सीमाओं तथा ऐप के वार्षिक वर्षफल जन्मदिन-चक्रों पर बांटा गया है। केवल वही अवधि चुनी जाती है जिसमें दशा-स्वामी या वर्षफल में स्थानांतरित विषय-कारक चुने हुए भाव/ग्रह को सीधे सक्रिय करे; गुरु और शनि के गोचर इन अवधियों की व्याख्या और क्रम में सहायक हैं। तारीखें और चरम-अवधि प्रतीकात्मक समीक्षा के लिए हैं, घटना की भविष्यवाणी या गारंटी नहीं।",
        },
        "remedy": remedy,
        "parhez": remedy["parhez"],
        "optional_practice": remedy["action"],
        "karya_siddhi_yoga": report.get("karya_siddhi_yogas", {}).get(goal_key),
        "medical_notice": goal_key == "health_recovery",
        "ruleset_version": report["rin_ruleset_version"],
    }


def build_annual_forecast(report: dict[str, Any]) -> dict[str, Any]:
    cards = []
    for goal_key, goal in _GOALS.items():
        natal_positions = report["janam_kundali"]["planetary_positions"]
        natal_analysis = report["janam_kundali"]["planet_analysis"]
        annual_positions = report["varshphal_kundali"]["planetary_positions"]
        annual_analysis = report["varshphal_kundali"]["planet_analysis"]
        active_rins = [
            rin["name"] for rin in report.get("karmic_rins", [])
            if rin["name"] in goal["rins"]
        ]
        goal_for_score = {**goal, "rins": active_rins, "key": goal_key}
        natal_score, natal_evidence = _score_goal(
            {
                **goal_for_score,
                "annual_analysis": natal_analysis,
                "annual_positions": natal_positions,
            },
            natal_positions,
            natal_analysis,
        )
        annual_score, annual_evidence = _score_goal(
            {
                **goal_for_score,
                "annual_analysis": annual_analysis,
                "annual_positions": annual_positions,
            },
            annual_positions,
            annual_analysis,
        )
        score = round(natal_score * 0.4 + annual_score * 0.6)
        cards.append({
            "goal": goal_key,
            "title": {"en": goal["en"][0], "hi": goal["hi"][0]},
            "summary": {"en": goal["en"][1], "hi": goal["hi"][1]},
            "score": score,
            "decision": {
                "en": "Review with practical evidence" if score < 60 else "Proceed only after practical checks",
                "hi": "व्यावहारिक जांच के साथ समीक्षा करें" if score < 60 else "व्यावहारिक जांच के बाद ही आगे बढ़ें",
            },
            "houses": list(goal["trigger_houses"]),
            "natal_evidence": natal_evidence,
            "varshphal_evidence": annual_evidence,
        })
    return {
        "running_age": report["varshphal_kundali"]["running_age"],
        "cards": cards,
        "dos": {
            "en": ["Review budgets and written plans.", "Seek qualified medical, legal, or financial advice where relevant."],
            "hi": ["बजट और लिखित योजनाओं की समीक्षा करें।", "जहां जरूरी हो योग्य चिकित्सा, कानूनी या वित्तीय सलाह लें।"],
        },
        "donts": {
            "en": ["Do not make high-impact decisions solely from astrology.", "Do not replace professional care with a remedy."],
            "hi": ["केवल ज्योतिष के आधार पर बड़ा निर्णय न लें।", "उपाय के कारण पेशेवर सहायता टालें नहीं।"],
        },
        "notice": {
            "en": "This is an interpretive, rule-profile summary, not a forecast of certain outcomes.",
            "hi": "यह नियम-प्रोफ़ाइल पर आधारित व्याख्या है, निश्चित परिणामों की भविष्यवाणी नहीं।",
        },
    }
