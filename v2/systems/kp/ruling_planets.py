"""M9 kp.ruling_planets: Ruling Planets at a moment and place (docs/04 section 4.5).

Needs a judgment place (lat, lon, tz): there is no fallback to the birthplace. The core is a pure function
of longitudes so it can be tested by hand; `ruling_planets` supplies them from M0, M1 and M2.
"""
from __future__ import annotations

from datetime import datetime

from v2.core import ephemeris, houses
from v2.core.time import vaar
from v2.rules import load_rule
from v2.systems.kp.coordinates import kp_coordinate
from v2.systems.kp.significators import GRAHAS, NODES, _aspected_signs, _sign

_R = load_rule("kp_ruling_planets")["data"]


class RulingPlanetError(ValueError):
    pass


def compute(asc_lon: float, moon_lon: float, day_lord: str, longitudes: dict[str, float],
            retrograde: dict[str, bool], profile: str, retro_rule: str) -> dict:
    """Pure Ruling Planets from the lagna, Moon, day lord and the positions of the 9 grahas."""
    if profile not in _R["profiles"]:
        raise RulingPlanetError(f"unknown profile {profile!r}; choose from {sorted(_R['profiles'])}")
    if retro_rule not in _R["retro_rules"]:
        raise RulingPlanetError(f"unknown retro rule {retro_rule!r}; choose from {_R['retro_rules']}")
    asc, moon = kp_coordinate(asc_lon), kp_coordinate(moon_lon)
    source = {"asc_star": asc["star_lord"], "asc_sign": asc["sign_lord"], "asc_sub": asc["sub_lord"],
              "moon_star": moon["star_lord"], "moon_sign": moon["sign_lord"], "moon_sub": moon["sub_lord"],
              "day": day_lord}
    roles: dict[str, list[str]] = {}
    order: list[str] = []
    for key in _R["profiles"][profile]:
        p = source[key]
        roles.setdefault(p, []).append(key)
        if p not in order:
            order.append(p)

    # Node agency (D5): a node joins when it sits in an RP's sign, is conjoined with an RP, or is aspected by one.
    added: dict[str, list[str]] = {}
    for node in NODES:
        if node in order:
            continue
        why = []
        owner = kp_coordinate(longitudes[node])["sign_lord"]
        if owner in order:
            why.append(("sign_owned_by", owner))
        for rp in order:
            if rp in NODES:
                continue
            if _sign(longitudes[rp]) == _sign(longitudes[node]):
                why.append(("conjoined_with", rp))
            if _sign(longitudes[node]) in _aspected_signs(rp, longitudes[rp]):
                why.append(("aspected_by", rp))
        if why:
            added[node] = why
    for node, why in added.items():  # directly after the best-ranked RP it represents
        rep = min((w[1] for w in why), key=order.index)
        order.insert(order.index(rep) + 1, node)

    rejected, kept = [], []
    for p in order:
        c = kp_coordinate(longitudes[p])
        bad = None
        if retro_rule != "off":
            checks = [("star", c["star_lord"])] + ([("sub", c["sub_lord"])] if retro_rule == "star_or_sub" else [])
            for where, lord in checks:
                if lord not in NODES and retrograde.get(lord):  # nodes are always retrograde: excluded (D14)
                    bad = {"code": "lord_retrograde", "position": where, "lord": lord}
                    break
        (rejected if bad else kept).append({"planet": p, **bad} if bad else p)
    ruling = []
    for rank, p in enumerate(kept, 1):
        item = {"planet": p, "roles": roles.get(p, []), "rank": rank}
        if p in added:
            item["added_by_node_rule"] = [{"code": a, "rp": b} for a, b in added[p]]
        ruling.append(item)
    return {"lagna": {"lon": asc_lon, "sign_lord": asc["sign_lord"], "star_lord": asc["star_lord"],
                      "sub_lord": asc["sub_lord"]},
            "moon": {"lon": moon_lon, "sign_lord": moon["sign_lord"], "star_lord": moon["star_lord"],
                     "sub_lord": moon["sub_lord"]},
            "day_lord": day_lord, "profile": profile, "retro_rule": retro_rule,
            "ruling_planets": ruling, "rejected": rejected}


def ruling_planets(moment: datetime, place: dict | None, profile: str | None = None, node: str = "mean",
                   retro_rule: str | None = None, ayanamsha: str = "KRISHNAMURTI") -> dict:
    """Ruling Planets at `moment` for the judgment `place` {lat, lon, tz}. The place is required."""
    if not place or not all(k in place for k in ("lat", "lon", "tz")):
        raise RulingPlanetError("judgment place with lat, lon and tz is required; there is no birthplace fallback")
    eph = ephemeris.positions(moment, ayanamsha, node)
    g = eph["grahas"]
    lon = {n: g[n]["lon_sidereal"] for n in GRAHAS}
    asc = houses.ascendant(moment, place["lat"], place["lon"], ayanamsha)
    day = vaar(moment, place["lat"], place["lon"], place["tz"])
    out = compute(asc, lon["Moon"], day["lord"], lon, {n: g[n]["retrograde"] for n in GRAHAS},
                  profile or _R["default_profile"], retro_rule or _R["default_retro_rule"])
    return {"moment": moment, "place": place, **out, "sunrise": day["sunrise"],
            "ayanamsha": eph["ayanamsha"], "ephemeris": eph["ephemeris"],
            "rule_ids": [f"kp.rp.{out['profile']}", "kp.ruling_planets"]}
