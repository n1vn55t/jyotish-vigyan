"""M7 kp.significators: 4-level planet significations, A-E house significators, node agency, self-strength
(docs/04 section 4.3, KSK order). Pure functions of longitudes and cusps; the API supplies them from M1/M2.
"""
from __future__ import annotations

from v2.core.houses import cusp_house
from v2.rules import load_rule
from v2.systems.kp.coordinates import kp_coordinate

_ASP = load_rule("kp_aspects")
GRAHAS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")
NODES = ("Rahu", "Ketu")


class SignificatorError(ValueError):
    pass


def _sign(lon: float) -> int:
    return int((lon % 360) // 30) + 1


def _aspected_signs(planet: str, lon: float) -> set[int]:
    s = _sign(lon)
    return {(s - 1 + n - 1) % 12 + 1 for n in _ASP["data"]["aspects"][planet] if n != 1}


def significators(longitudes: dict[str, float], cusps: list[float], use_sub_lord: bool = False) -> dict:
    """`longitudes`: sidereal (KP ayanamsha) longitude of each of the 9 grahas. `cusps`: 12 Placidus cusps."""
    if use_sub_lord:
        raise SignificatorError("sub-lord significators (decision D7) are not implemented; KSK default is off")
    if set(longitudes) != set(GRAHAS):
        raise SignificatorError(f"need exactly the 9 grahas, got {sorted(longitudes)}")
    coords = {p: kp_coordinate(l) for p, l in longitudes.items()}
    star = {p: coords[p]["star_lord"] for p in GRAHAS}
    occupies = {p: cusp_house(longitudes[p], cusps) for p in GRAHAS}
    owner = {h: kp_coordinate(cusps[h - 1])["sign_lord"] for h in range(1, 13)}  # lord of the cusp's sign
    owns = {p: [h for h in range(1, 13) if owner[h] == p] for p in GRAHAS}
    occupants = {h: [p for p in GRAHAS if occupies[p] == h] for h in range(1, 13)}
    in_star_of = {p: [q for q in GRAHAS if star[q] == p] for p in GRAHAS}

    # Planets that conjoin (same sign) or aspect each planet: used for level E and node agency.
    conj = {p: [q for q in GRAHAS if q != p and _sign(longitudes[q]) == _sign(longitudes[p])] for p in GRAHAS}
    aspectors = {p: [q for q in GRAHAS if q != p and _sign(longitudes[p]) in _aspected_signs(q, longitudes[q])]
                 for p in GRAHAS}

    planets = {}
    for p in GRAHAS:
        lv = {1: [occupies[star[p]]], 2: [occupies[p]], 3: owns[star[p]], 4: owns[p]}
        rec = {"star_lord": star[p], "occupies": occupies[p], "owns": owns[p], "levels": lv,
               "self_strong": not in_star_of[p]}
        if p in NODES:  # agency (Chapter 2, majority): conjoined and aspecting planets, and the sign lord
            # The opposite node always aspects and is never an agent (engineering choice, docs/04 4.3, D6).
            other = "Ketu" if p == "Rahu" else "Rahu"
            agents = sorted((set(conj[p]) | set(aspectors[p]) | {coords[p]["sign_lord"]}) - {other})
            rec["agency"] = {"agents": agents, "houses": {a: _levels_of(a, star, occupies, owns) for a in agents}}
        planets[p] = rec

    houses = {}
    for h in range(1, 13):
        A = [p for o in occupants[h] for p in in_star_of[o]]
        B = list(occupants[h])
        C = in_star_of[owner[h]]
        D = [owner[h]]
        core = set(A + B + C + D)
        E = sorted((set(conj_q for p in core for conj_q in conj[p]) | set(a for p in core for a in aspectors[p])) - core)
        ordered, seen = [], {}
        for lvl, group in (("A", A), ("B", B), ("C", C), ("D", D), ("E", E)):
            for p in group:
                seen.setdefault(p, []).append(lvl)
        for p, roles in seen.items():
            ordered.append({"planet": p, "level": roles[0], "roles": roles})
        houses[h] = {"owner": owner[h], "occupants": B, "A": sorted(set(A)), "B": B, "C": sorted(set(C)), "D": D,
                     "E": E, "ordered": ordered}
    return {"planets": planets, "houses": houses, "rule": [_ASP["rule_id"], _ASP["version"], _ASP["support"]]}


def _levels_of(p, star, occupies, owns) -> dict:
    return {1: [occupies[star[p]]], 2: [occupies[p]], 3: owns[star[p]], 4: owns[p]}


def houses_signified(planet_record: dict, include_agency: bool = True) -> list[int]:
    """Houses a planet signifies, strongest level first, no repeats. Node agency houses follow its own."""
    out: list[int] = []
    recs = [planet_record["levels"]]
    if include_agency and "agency" in planet_record:
        recs += list(planet_record["agency"]["houses"].values())
    for levels in recs:
        for lvl in (1, 2, 3, 4):
            for h in levels[lvl]:
                if h not in out:
                    out.append(h)
    return out
