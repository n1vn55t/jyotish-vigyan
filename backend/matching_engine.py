"""Pure-Python Ashtakoota and Lal Kitab relationship compatibility rules."""

from typing import Any

from lalKitabEngine.engine import (
    PLANETS,
    UCHCH_GHAR,
    _analyze_planets,
    _make_rins,
)

MATCH_RULESET_VERSION = "lal-kitab-relationship-profile-v1.0"
NAKSHATRA_SPAN = 360.0 / 27.0
MANGALIK_HOUSES = {1, 2, 4, 7, 8, 12}

RASHI_LORDS = (
    None,
    "Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury",
    "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter",
)
VARNA_BY_RASHI = (
    None,
    "Kshatriya", "Vaishya", "Shudra", "Brahmin", "Kshatriya", "Vaishya",
    "Shudra", "Brahmin", "Kshatriya", "Vaishya", "Shudra", "Brahmin",
)
VASHYA_BY_RASHI = (
    None,
    "Chatushpada", "Chatushpada", "Manava", "Jalachara", "Vanachara",
    "Manava", "Manava", "Keeta", "Manava", "Chatushpada", "Manava",
    "Jalachara",
)
NAKSHATRA_NAMES = (
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
    "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni",
    "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha",
    "Anuradha", "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha",
    "Shravana", "Dhanishtha", "Shatabhisha", "Purva Bhadrapada",
    "Uttara Bhadrapada", "Revati",
)
GANA_BY_NAKSHATRA = (
    "Deva", "Manushya", "Rakshasa", "Manushya", "Deva", "Manushya",
    "Deva", "Deva", "Rakshasa", "Rakshasa", "Manushya", "Manushya",
    "Deva", "Rakshasa", "Deva", "Rakshasa", "Deva", "Rakshasa",
    "Rakshasa", "Manushya", "Manushya", "Deva", "Rakshasa", "Rakshasa",
    "Manushya", "Manushya", "Deva",
)
YONI_BY_NAKSHATRA = (
    "Horse", "Elephant", "Sheep", "Serpent", "Serpent", "Dog", "Cat",
    "Sheep", "Cat", "Rat", "Rat", "Cow", "Buffalo", "Tiger", "Buffalo",
    "Tiger", "Deer", "Deer", "Dog", "Monkey", "Mongoose", "Monkey",
    "Lion", "Horse", "Lion", "Cow", "Elephant",
)
NADI_BY_NAKSHATRA = (
    "Adi", "Madhya", "Antya", "Antya", "Madhya", "Adi", "Adi", "Madhya",
    "Antya", "Antya", "Madhya", "Adi", "Adi", "Madhya", "Antya",
    "Antya", "Madhya", "Adi", "Adi", "Madhya", "Antya", "Antya",
    "Madhya", "Adi", "Adi", "Madhya", "Antya",
)

_YONI_ENEMIES = frozenset({
    frozenset(("Horse", "Buffalo")),
    frozenset(("Elephant", "Lion")),
    frozenset(("Sheep", "Monkey")),
    frozenset(("Serpent", "Mongoose")),
    frozenset(("Dog", "Deer")),
    frozenset(("Cat", "Rat")),
    frozenset(("Cow", "Tiger")),
})
_YONI_ALLIES = frozenset({
    frozenset(("Horse", "Elephant")),
    frozenset(("Sheep", "Cow")),
    frozenset(("Dog", "Monkey")),
    frozenset(("Cat", "Deer")),
    frozenset(("Serpent", "Rat")),
    frozenset(("Buffalo", "Lion")),
    frozenset(("Tiger", "Mongoose")),
})
_GANA_SCORE = {
    frozenset(("Deva", "Deva")): 6,
    frozenset(("Manushya", "Manushya")): 6,
    frozenset(("Rakshasa", "Rakshasa")): 6,
    frozenset(("Deva", "Manushya")): 5,
    frozenset(("Deva", "Rakshasa")): 0,
    frozenset(("Manushya", "Rakshasa")): 1,
}
_NATURAL_FRIENDS = {
    "Sun": {"Moon", "Mars", "Jupiter"},
    "Moon": {"Sun", "Mercury"},
    "Mars": {"Sun", "Moon", "Jupiter"},
    "Mercury": {"Sun", "Venus"},
    "Jupiter": {"Sun", "Moon", "Mars"},
    "Venus": {"Mercury", "Saturn"},
    "Saturn": {"Mercury", "Venus"},
}
_NATURAL_ENEMIES = {
    "Sun": {"Venus", "Saturn"},
    "Moon": set(),
    "Mars": {"Mercury"},
    "Mercury": {"Moon"},
    "Jupiter": {"Mercury", "Venus"},
    "Venus": {"Sun", "Moon"},
    "Saturn": {"Sun", "Moon", "Mars"},
}

MATCH_REMEDY_GUIDANCE = (
    "Optional reflection practices only; no remedy guarantees an outcome. "
    "Keep every action safe, affordable, consensual, and culturally appropriate. "
    "Never delay professional advice or use fire, fasting, animal harm, or disposal "
    "of objects into waterways."
)


def _moon_factors(longitude: float) -> dict[str, Any]:
    normalized = longitude % 360.0
    rashi = int(normalized // 30.0) + 1
    nakshatra = int(normalized // NAKSHATRA_SPAN) + 1
    pada = int((normalized % NAKSHATRA_SPAN) // (NAKSHATRA_SPAN / 4.0)) + 1
    return {
        "longitude": round(normalized, 6),
        "rashi": rashi,
        "rashi_lord": RASHI_LORDS[rashi],
        "varna": VARNA_BY_RASHI[rashi],
        "vashya": VASHYA_BY_RASHI[rashi],
        "nakshatra": nakshatra,
        "nakshatra_name": NAKSHATRA_NAMES[nakshatra - 1],
        "pada": pada,
        "yoni": YONI_BY_NAKSHATRA[nakshatra - 1],
        "gana": GANA_BY_NAKSHATRA[nakshatra - 1],
        "nadi": NADI_BY_NAKSHATRA[nakshatra - 1],
    }


def _tara_score(first_star: int, second_star: int) -> tuple[float, dict[str, Any]]:
    forward = (second_star - first_star) % 27 + 1
    backward = (first_star - second_star) % 27 + 1
    favorable_taras = {2, 4, 6, 8, 9}
    first_good = forward % 9 in favorable_taras or forward % 9 == 0
    second_good = backward % 9 in favorable_taras or backward % 9 == 0
    return 1.5 * (int(first_good) + int(second_good)), {
        "a_to_b_count": forward,
        "a_to_b_favorable": first_good,
        "b_to_a_count": backward,
        "b_to_a_favorable": second_good,
    }


def _friendship(first: str | None, second: str | None) -> str:
    if not first or not second:
        return "neutral"
    if first == second:
        return "same"
    first_friends = _NATURAL_FRIENDS.get(first, set())
    second_friends = _NATURAL_FRIENDS.get(second, set())
    first_enemies = _NATURAL_ENEMIES.get(first, set())
    second_enemies = _NATURAL_ENEMIES.get(second, set())
    if second in first_friends and first in second_friends:
        return "friend"
    if second in first_enemies and first in second_enemies:
        return "enemy"
    if (
        second in first_friends or first in second_friends
        or second in first_enemies or first in second_enemies
    ):
        return "mixed"
    return "neutral"


def _graha_maitri_score(first: str, second: str) -> int:
    def relation(planet: str, other: str) -> str:
        if other in _NATURAL_FRIENDS.get(planet, set()):
            return "friend"
        if other in _NATURAL_ENEMIES.get(planet, set()):
            return "enemy"
        return "neutral"

    if first == second:
        return 5
    mutual = relation(first, second), relation(second, first)
    if mutual == ("friend", "friend"):
        return 5
    if "friend" in mutual and "neutral" in mutual:
        return 4
    if mutual == ("neutral", "neutral"):
        return 3
    if "friend" in mutual and "enemy" in mutual:
        return 1
    return 0


def _koota(first: dict[str, Any], second: dict[str, Any]) -> dict[str, Any]:
    varna_points = int(first["varna"] == second["varna"])
    vashya_relation = frozenset((first["vashya"], second["vashya"]))
    vashya_points = 2 if first["vashya"] == second["vashya"] else (
        1 if vashya_relation in {
            frozenset(("Chatushpada", "Manava")),
            frozenset(("Manava", "Jalachara")),
            frozenset(("Manava", "Vanachara")),
            frozenset(("Jalachara", "Keeta")),
        } else 0
    )
    tara_points, tara = _tara_score(first["nakshatra"], second["nakshatra"])
    yoni_pair = frozenset((first["yoni"], second["yoni"]))
    yoni_points = (
        4 if first["yoni"] == second["yoni"]
        else 0 if yoni_pair in _YONI_ENEMIES
        else 3 if yoni_pair in _YONI_ALLIES
        else 2
    )
    maitri_relation = _friendship(first["rashi_lord"], second["rashi_lord"])
    maitri_points = _graha_maitri_score(
        first["rashi_lord"], second["rashi_lord"]
    )
    gana_pair = frozenset((first["gana"], second["gana"]))
    gana_points = _GANA_SCORE[gana_pair]

    sign_separation = min(
        (second["rashi"] - first["rashi"]) % 12,
        (first["rashi"] - second["rashi"]) % 12,
    )
    bhakoot_dosha = sign_separation in {1, 4, 5}
    bhakoot_cancellation = (
        bhakoot_dosha
        and _friendship(first["rashi_lord"], second["rashi_lord"])
        in {"same", "friend"}
    )
    bhakoot_points = 7 if not bhakoot_dosha or bhakoot_cancellation else 0
    bhakoot_pair = (
        "2-12" if sign_separation == 1
        else "5-9" if sign_separation == 4
        else "6-8" if sign_separation == 5
        else None
    )

    nadi_dosha = first["nadi"] == second["nadi"]
    nadi_exception = (
        first["rashi"] == second["rashi"]
        and first["nakshatra"] != second["nakshatra"]
    ) or (
        first["nakshatra"] == second["nakshatra"]
        and first["pada"] != second["pada"]
    )
    nadi_cancelled = nadi_dosha and nadi_exception
    nadi_points = 8 if not nadi_dosha or nadi_cancelled else 0

    details = (
        ("Varna", 1, varna_points, first["varna"], second["varna"],
         "Equal Moon-sign Varna earns the point; this symmetric rule avoids assuming partner roles."),
        ("Vashya", 2, vashya_points, first["vashya"], second["vashya"],
         "Animal/human sign groups use the compatibility table in this rules profile."),
        ("Tara", 3, tara_points, tara["a_to_b_count"], tara["b_to_a_count"],
         f"A→B favorable: {tara['a_to_b_favorable']}; B→A favorable: {tara['b_to_a_favorable']}."),
        ("Yoni", 4, yoni_points, first["yoni"], second["yoni"],
         "Four for same yoni, zero for listed traditional adversaries, three for allies, otherwise two."),
        ("Graha Maitri", 5, maitri_points, first["rashi_lord"], second["rashi_lord"],
         f"Natural Moon-sign lord relationship: {maitri_relation}."),
        ("Gana", 6, gana_points, first["gana"], second["gana"],
         "Behavioral grouping uses the Deva/Manushya/Rakshasa score matrix."),
        ("Bhakoot", 7, bhakoot_points, first["rashi"], second["rashi"],
         f"{bhakoot_pair or 'No flagged distance'}; dosha {'cancelled' if bhakoot_cancellation else 'not cancelled' if bhakoot_dosha else 'not present'}."),
        ("Nadi", 8, nadi_points, first["nadi"], second["nadi"],
         f"Same Nadi dosha {'cancelled by the stated exception' if nadi_cancelled else 'not cancelled' if nadi_dosha else 'not present'}."),
    )
    breakdown = [
        {
            "name": name,
            "max_points": maximum,
            "partner_a_value": a_value,
            "partner_b_value": b_value,
            "obtained_points": points,
            "note": note,
        }
        for name, maximum, points, a_value, b_value, note in details
    ]
    return {
        "total_score": round(sum(item["obtained_points"] for item in breakdown), 1),
        "maximum_score": 36,
        "verdict_tier": (
            "Not Recommended" if sum(x["obtained_points"] for x in breakdown) < 18
            else "Average/Acceptable with Remedies" if sum(x["obtained_points"] for x in breakdown) < 25
            else "Very Good" if sum(x["obtained_points"] for x in breakdown) < 33
            else "Excellent"
        ),
        "breakdown": breakdown,
        "doshas": {
            "nadi": {
                "present": nadi_dosha,
                "cancelled": nadi_cancelled,
                "exception": (
                    "Same Rashi with different Nakshatra"
                    if first["rashi"] == second["rashi"]
                    and first["nakshatra"] != second["nakshatra"]
                    else "Same Nakshatra with different Pada"
                    if first["nakshatra"] == second["nakshatra"]
                    and first["pada"] != second["pada"]
                    else None
                ),
            },
            "bhakoot": {
                "present": bhakoot_dosha,
                "pair": bhakoot_pair,
                "cancelled": bhakoot_cancellation,
                "cancellation_reason": (
                    "Rashi lords are identical or mutual natural friends."
                    if bhakoot_cancellation else None
                ),
            },
        },
        "ruleset_version": "ashtakoota-profile-v1.0",
    }


def _manglik_analysis(chart: dict[str, Any]) -> dict[str, Any]:
    positions = chart["planetary_positions"]
    analysis = chart["planet_analysis"]
    mars_house = positions["Mars"]["house"]
    moon_house = (positions["Mars"]["sign"] - positions["Moon"]["sign"]) % 12 + 1
    mars_sign = positions["Mars"]["sign"]
    cancellations = []
    if mars_sign in {1, 8, 10}:
        cancellations.append("Mars occupies its own sign (Aries/Scorpio) or exaltation sign (Capricorn).")
    strong_benefics = [
        planet
        for planet in ("Jupiter", "Venus")
        if positions[planet]["house"] in {1, 7}
        and analysis[planet]["status"] in {"SHUBH", "DHARMI"}
    ]
    if strong_benefics:
        cancellations.append(
            "Strong benefic in the 1st/7th house: " + ", ".join(strong_benefics) + "."
        )
    return {
        "manglik": mars_house in MANGALIK_HOUSES,
        "mars_lagna_house": mars_house,
        "mars_moon_chart_house": moon_house,
        "manglik_from_moon": moon_house in MANGALIK_HOUSES,
        "mars_sign": mars_sign,
        "cancellations": cancellations,
        "cancelled": bool(cancellations),
        "effective_manglik": mars_house in MANGALIK_HOUSES and not cancellations,
    }


def _relationship_houses(chart: dict[str, Any]) -> dict[str, Any]:
    analysis = chart["planet_analysis"]
    positions = chart["planetary_positions"]
    house_planets = {
        str(house): [
            {"planet": planet, "status": analysis[planet]["status"]}
            for planet in PLANETS if positions[planet]["house"] == house
        ]
        for house in (2, 7)
    }

    def house_status(tenants: list[dict[str, str]]) -> str:
        if not tenants:
            return "SLEEPING"
        statuses = {tenant["status"] for tenant in tenants}
        if "DHARMI" in statuses:
            return "DHARMI"
        if "MANDA" in statuses:
            return "MANDA"
        if statuses == {"SLEEPING"}:
            return "SLEEPING"
        return "SHUBH"

    return {
        "2": house_planets["2"],
        "7": house_planets["7"],
        "house_status": {
            house: house_status(tenants)
            for house, tenants in house_planets.items()
        },
        "Venus": {
            "house": positions["Venus"]["house"],
            "status": analysis["Venus"]["status"],
            "is_sleeping": analysis["Venus"]["is_sleeping"],
        },
        "Jupiter": {
            "house": positions["Jupiter"]["house"],
            "status": analysis["Jupiter"]["status"],
            "is_sleeping": analysis["Jupiter"]["is_sleeping"],
        },
    }


def _overlay_events(source: dict[str, Any], target: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    source_positions = source["planetary_positions"]
    source_analysis = source["planet_analysis"]
    target_positions = target["planetary_positions"]
    target_analysis = target["planet_analysis"]
    activations = []
    collisions = []
    for incoming in PLANETS:
        incoming_position = source_positions[incoming]
        incoming_sign = incoming_position["sign"]
        incoming_strength = (
            source_analysis[incoming]["status"] in {"SHUBH", "DHARMI"}
            or incoming_position["house"] == UCHCH_GHAR[incoming]
        )
        for sleeping_planet in PLANETS:
            target_position = target_positions[sleeping_planet]
            if (
                target_analysis[sleeping_planet]["status"] == "SLEEPING"
                and target_position["house"] in {2, 4, 7}
                and target_position["sign"] == incoming_sign
                and incoming_strength
                and incoming != sleeping_planet
            ):
                activations.append({
                    "incoming_planet": incoming,
                    "activated_planet": sleeping_planet,
                    "house": target_position["house"],
                    "incoming_strength": source_analysis[incoming]["status"],
                    "type": "Jagana",
                })

        for sensitive in ("Moon", "Venus", "Jupiter"):
            target_sensitive = target_positions[sensitive]
            direct_enemy = (
                incoming in _NATURAL_ENEMIES.get(sensitive, set())
                or sensitive in _NATURAL_ENEMIES.get(incoming, set())
            )
            if incoming != sensitive and direct_enemy and incoming_sign == target_sensitive["sign"]:
                collisions.append({
                    "incoming_planet": incoming,
                    "pressured_planet": sensitive,
                    "house": target_sensitive["house"],
                    "type": "Takkar",
                })
        seventh_sign = (target["ascendant_sign"] + 5) % 12 + 1
        seventh_lord = RASHI_LORDS[seventh_sign]
        if (
            incoming_sign == seventh_sign
            and incoming != seventh_lord
            and (
                incoming in _NATURAL_ENEMIES.get(seventh_lord, set())
                or seventh_lord in _NATURAL_ENEMIES.get(incoming, set())
            )
        ):
            collisions.append({
                "incoming_planet": incoming,
                "pressured_planet": "7th house",
                "house": 7,
                "type": "Takkar",
            })
    return {"jagana_activations": activations, "takkar_collisions": collisions}


def _rin_axis_impact(chart: dict[str, Any], partner: str) -> list[dict[str, Any]]:
    positions = chart["planetary_positions"]
    axis_planets = {
        planet for planet in PLANETS if positions[planet]["house"] in {2, 7}
    }
    active = {item["name"]: item for item in _make_rins(positions)}
    impacts = []
    for rin_name, related_planets in (
        ("Stri Rin", {"Venus", "Saturn", "Rahu", "Ketu"}),
        ("Pitru Rin", {"Sun", "Jupiter", "Saturn", "Rahu", "Ketu"}),
    ):
        rin = active.get(rin_name)
        if not rin:
            continue
        matched_axis = sorted(
            planet for planet in axis_planets & related_planets
        )
        if matched_axis:
            impacts.append({
                "partner": partner,
                "rin": rin_name,
                "axis_planets": matched_axis,
                "houses": sorted({
                    positions[planet]["house"] for planet in matched_axis
                }),
                "matched_positions": rin["matched_positions"],
            })
    return impacts


def _lal_kitab_compatibility(chart_a: dict[str, Any], chart_b: dict[str, Any]) -> dict[str, Any]:
    audit_a = _relationship_houses(chart_a)
    audit_b = _relationship_houses(chart_b)
    overlay_a = _overlay_events(chart_b, chart_a)
    overlay_b = _overlay_events(chart_a, chart_b)
    rin_impacts = _rin_axis_impact(chart_a, "A") + _rin_axis_impact(chart_b, "B")
    remedies = []
    if any(entry["status"] == "MANDA" for entry in audit_a["7"] + audit_b["7"]):
        remedies.append({
            "priority": 1,
            "code": "manda-seventh",
            "scope": "individual",
            "upay": "For 43 days, practice one agreed act of attentive listening and keep a calm weekly check-in; no payment or ritual is required.",
            "parhez": "Avoid using blame, threats, or astrological labels to control a partner.",
        })
    if overlay_a["takkar_collisions"] or overlay_b["takkar_collisions"]:
        remedies.append({
            "priority": 2,
            "code": "takkar",
            "scope": "joint",
            "upay": "For 43 days, use a short pause-and-repeat conversation practice before resolving disagreements; seek a neutral counselor if both freely wish.",
            "parhez": "Avoid escalating arguments or making major relationship decisions solely from this symbolic indicator.",
        })
    if rin_impacts:
        remedies.append({
            "priority": 3,
            "code": "rin-axis",
            "scope": "individual or joint",
            "upay": "For 43 days, choose a modest, voluntary act of family/community care with clear consent and boundaries.",
            "parhez": "Do not assign inherited guilt, demand money, or pressure either family.",
        })
    if not remedies:
        remedies.append({
            "priority": 1,
            "code": "maintenance",
            "scope": "joint",
            "upay": "For 43 days, make one small, mutually chosen appreciation or shared-planning practice part of the week.",
            "parhez": "Treat the chart as reflection, not a verdict on either person's worth or future.",
        })
    remedies.sort(key=lambda item: item["priority"])
    collision_count = len(
        overlay_a["takkar_collisions"] + overlay_b["takkar_collisions"]
    )
    activation_count = len(
        overlay_a["jagana_activations"] + overlay_b["jagana_activations"]
    )
    return {
        "ruleset_version": MATCH_RULESET_VERSION,
        "ruleset_notice": (
            "Common Lal Kitab Relationship Profile v1.0, using this app's explicit "
            "house-status rules; editions differ and these are reflective indicators."
        ),
        "partner_a": audit_a,
        "partner_b": audit_b,
        "cross_chart": {
            "partner_b_overlaid_on_a": overlay_a,
            "partner_a_overlaid_on_b": overlay_b,
        },
        "karmic_rin_axis_impact": rin_impacts,
        "harmony_rating": (
            "Needs thoughtful communication" if collision_count >= 3
            else "Mixed, with supportive activations" if collision_count and activation_count
            else "Review communication themes" if collision_count
            else "Supportive symbolic harmony" if activation_count
            else "Balanced reflection profile"
        ),
        "prioritized_remedies": remedies,
        "safety_notice": MATCH_REMEDY_GUIDANCE,
    }


def build_matching_report(
    chart_a: dict[str, Any],
    chart_b: dict[str, Any],
) -> dict[str, Any]:
    """Score two already-calculated sidereal charts and their house placements."""
    moon_a = _moon_factors(chart_a["planetary_positions"]["Moon"]["longitude"])
    moon_b = _moon_factors(chart_b["planetary_positions"]["Moon"]["longitude"])
    ashtakoota = _koota(moon_a, moon_b)
    manglik_a = _manglik_analysis(chart_a)
    manglik_b = _manglik_analysis(chart_b)
    both_manglik = manglik_a["manglik"] and manglik_b["manglik"]
    if both_manglik:
        couple_status = "Balanced: both charts meet the traditional Manglik criterion."
    elif manglik_a["effective_manglik"] or manglik_b["effective_manglik"]:
        couple_status = "Potential imbalance under this traditional rule profile."
    else:
        couple_status = "No uncancelled Lagna-based Manglik imbalance indicated."
    manglik_analysis = {
        "partner_a": manglik_a,
        "partner_b": manglik_b,
        "both_manglik_cancellation": both_manglik,
        "compatibility_status": couple_status,
    }
    return {
        "moon_factors": {"partner_a": moon_a, "partner_b": moon_b},
        "ashtakoota": ashtakoota,
        "manglik_analysis": manglik_analysis,
        "lal_kitab_compatibility": _lal_kitab_compatibility(chart_a, chart_b),
    }


__all__ = ["build_matching_report"]
