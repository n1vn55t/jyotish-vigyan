"""M13 lal_kitab.relations: aspects, sleeping planets and houses, masnui planets (docs/05 sections 5.4-5.6).

Pure functions of the teva houses. Aspects are one-way from the listed house and only Agreed rows are used
unless `include_conflict` is set (decisions L4, L11).
"""
from __future__ import annotations

from itertools import combinations

from v2.rules import load_rule
from v2.systems.lal_kitab.teva import GRAHAS

_A, _M, _PG = load_rule("lk_aspects"), load_rule("lk_masnui"), load_rule("lk_pakka_ghar")


class RelationError(ValueError):
    pass


def _aspects(include_conflict: bool) -> dict[int, dict]:
    return {h: r for h, r in _A["data"].items() if include_conflict or r["support"] == "Agreed"}


def analyse(planet_houses: dict[str, int], include_conflict: bool = False) -> dict:
    """Aspects cast and received, sleeping planets and houses, and masnui planets."""
    if set(planet_houses) != set(GRAHAS) or any(not 1 <= h <= 12 for h in planet_houses.values()):
        raise RelationError("need all 9 grahas with houses 1-12")
    table = _aspects(include_conflict)
    occupants = {h: [p for p in GRAHAS if planet_houses[p] == h] for h in range(1, 13)}

    cast, received = {}, {h: [] for h in range(1, 13)}
    for p in GRAHAS:
        row = table.get(planet_houses[p])
        cast[p] = []
        if row:
            for to in row["to"]:
                cast[p].append({"to_house": to, "strength": row["strength"], "on": occupants[to],
                                "support": row["support"]})
                received[to].append({"from": p, "from_house": planet_houses[p], "strength": row["strength"]})

    planets = {}
    for p in GRAHAS:
        in_pakka = planet_houses[p] in _PG["data"][p]
        hits = [x for c in cast[p] for x in c["on"] if x != p]
        sleeping = not in_pakka and not hits
        planets[p] = {"house": planet_houses[p], "aspects_cast": cast[p], "in_pakka_ghar": in_pakka,
                      "sleeping": sleeping,
                      "reason": ("in pakka ghar, so awake" if in_pakka else
                                 "casts no aspect (house has none in the aspect table)" if not cast[p] else
                                 "every house it aspects is empty") if sleeping or in_pakka else
                                f"aspects occupied house(s) {sorted({c['to_house'] for c in cast[p] if c['on']})}"}

    house_rows = {}
    for h in range(1, 13):
        house_rows[h] = {"occupants": occupants[h], "aspects_received": received[h],
                         "sleeping": not occupants[h] and not received[h]}

    masnui = []
    for h in range(1, 13):
        for a, b in combinations(occupants[h], 2):
            for row in _M["data"]:
                if set(row["pair"]) == {a, b}:
                    masnui.append({"house": h, "planets": [a, b], "acts_as": row["acts_as"],
                                   "possible": row.get("possible", True)})
    return {"planets": planets, "houses": house_rows,
            "sleeping_planets": [p for p in GRAHAS if planets[p]["sleeping"]],
            "sleeping_houses": [h for h in range(1, 13) if house_rows[h]["sleeping"]],
            "masnui": masnui, "include_conflict": include_conflict,
            "rules": {"aspects": [_A["rule_id"], _A["version"], _A["support"]],
                      "masnui": [_M["rule_id"], _M["version"], _M["support"]]}}
