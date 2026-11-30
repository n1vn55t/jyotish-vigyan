"""M16b lal_kitab.house_remedies: the remedy for each planet in each house (docs/12 section 12.3), from rules/lk_house_<Planet>.yaml.

Web-sourced and provisional until checked against the 1952 book (L12). Nothing is invented here: a placement without a
rule entry returns None. Each remedy carries its own timing (`when`, `days`), because 'daytime for 43 days' is not universal.
"""
from __future__ import annotations

from datetime import date

from v2.rules import load_rule

PLANETS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")
KINDS = ("act", "donate", "conduct", "avoid")
WHEN = ("day", "ongoing", "morning", "night", "sunset", "before_work", "before_meal", "saturday")
_RULES = {p: load_rule(f"lk_house_{p}") for p in PLANETS}
_AGES = load_rule("lk_ages")


def placement(planet: str, house: int) -> dict | None:
    """The remedies and age cautions for `planet` in `house` (1-12), or None if the rule file has no entry."""
    r = _RULES[planet]
    h = r["data"]["houses"].get(house)
    if h is None:
        return None
    return {"rule_id": f"{r['rule_id']}.{house}", "planet": planet, "house": house, "nature": h["nature"],
            "source_conflict": bool(h.get("conflict")), "provisional": True, "support": r["support"],
            "remedies": [{"kind": k, "when": w, "days": d, "en": en, "hi": hi} for k, w, d, en, hi in h["rem"]],
            "age_cautions": [{"from_age": a, "to_age": b, "en": en, "hi": hi} for a, b, en, hi in h.get("age", [])]}


def for_chart(teva: dict) -> dict:
    """Placement entries for every planet of a teva (lal_kitab.teva output)."""
    return {p: placement(p, rec["house"]) for p, rec in teva["planets"].items()}


def add_years(d: date, years: int) -> date:
    try:
        return d.replace(year=d.year + years)
    except ValueError:  # 29 February
        return d.replace(year=d.year + years, day=28)


def special_years(birth: date, teva: dict) -> list[dict]:
    """The year of life in which each planet gives the result of its house (rules/lk_ages.yaml)."""
    out = []
    for p, age in _AGES["data"]["year_of_life"].items():
        h = teva["planets"][p]["house"]
        out.append({"rule_id": _AGES["rule_id"], "planet": p, "house": h, "age": age,
                    "from": add_years(birth, age - 1), "to": add_years(birth, age),
                    "nature": placement(p, h)["nature"]})
    return sorted(out, key=lambda x: x["age"])


def age_cautions(birth: date, teva: dict) -> list[dict]:
    """Dated cautions written into the house texts (e.g. no marriage between 24 and 27 for Moon in 1)."""
    out = []
    for p, pl in for_chart(teva).items():
        for c in pl["age_cautions"]:
            out.append({"rule_id": pl["rule_id"], "planet": p, "house": pl["house"], **c,
                        "from": add_years(birth, c["from_age"]), "to": add_years(birth, c["to_age"])})
    return sorted(out, key=lambda x: x["from"])
