"""M12 lal_kitab.teva: the Lal Kitab chart (docs/05 sections 5.1-5.3).

Each planet keeps its house counted from the ascendant (Lahiri, whole sign); signs are discarded and house n is
treated as the n-th sign from Aries (Kaal Purush). Uses core only, no import from another system.
"""
from __future__ import annotations

from datetime import datetime

from v2.core import ephemeris, houses
from v2.rules import load_rule

_KP, _PG, _EX = load_rule("lk_kaal_purush"), load_rule("lk_pakka_ghar"), load_rule("lk_exaltation")
GRAHAS = ephemeris.GRAHAS


class TevaError(ValueError):
    pass


def teva_from_houses(planet_houses: dict[str, int]) -> dict:
    """Teva record from each graha's house (1-12 from the ascendant)."""
    if set(planet_houses) != set(GRAHAS) or any(not 1 <= h <= 12 for h in planet_houses.values()):
        raise TevaError("need all 9 grahas with houses 1-12")
    ex, deb = _EX["data"]["exalted"], _EX["data"]["debilitated"]
    planets = {}
    for p, h in planet_houses.items():
        planets[p] = {"house": h, "kaal_purush_sign": _KP["data"]["house_signs"][h - 1],
                      "house_lord": _KP["data"]["house_lords"][h],
                      "pakka_ghar": _PG["data"][p], "in_pakka_ghar": h in _PG["data"][p],
                      "status": ("exalted" if ex.get(p) == h else "debilitated" if deb.get(p) == h else "neutral")}
    occupants = {h: [p for p in GRAHAS if planet_houses[p] == h] for h in range(1, 13)}
    return {"planets": planets, "occupants": occupants,
            "rules": {"kaal_purush": [_KP["rule_id"], _KP["version"], _KP["support"]],
                      "pakka_ghar": [_PG["rule_id"], _PG["version"], _PG["support"]],
                      "exaltation": [_EX["rule_id"], _EX["version"], _EX["support"]]}}


def teva(dt_utc: datetime, lat: float, lon: float, node: str = "mean") -> dict:
    """Teva for a birth moment and place: Lahiri sidereal positions, whole-sign house from the ascendant."""
    eph = ephemeris.positions(dt_utc, "LAHIRI", node)
    asc = houses.ascendant(dt_utc, lat, lon, "LAHIRI")
    ph = {n: houses.whole_sign_house(g["lon_sidereal"], asc) for n, g in eph["grahas"].items()}
    out = teva_from_houses(ph)
    out.update(ascendant_sign=int(asc // 30) + 1, ayanamsha=eph["ayanamsha"], ephemeris=eph["ephemeris"], node=node)
    return out
