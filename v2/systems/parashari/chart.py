"""M3 parashari.chart: D1 with nakshatra/pada and the divisional charts (rules/vargas.yaml).

Lahiri ayanamsha, whole-sign houses. All tables come from rules/*.yaml; this file holds only arithmetic.
"""
from __future__ import annotations

from datetime import datetime

from v2.core import ephemeris, houses
from v2.rules import load_rule

_SIGNS = load_rule("signs")["data"]
_NAK = load_rule("nakshatras")["data"]
_VARGAS = load_rule("vargas")
_MODALITY = {0: "movable", 1: "fixed", 2: "dual"}
_ELEMENT = {0: "fire", 1: "earth", 2: "air", 3: "water"}


class ChartError(ValueError):
    pass


def _norm(longitude: float) -> float:
    if longitude != longitude or longitude in (float("inf"), float("-inf")):
        raise ChartError(f"invalid longitude {longitude!r}")
    return longitude % 360.0


def sign_of(longitude: float) -> int:
    return int(_norm(longitude) // 30) + 1


def nakshatra(longitude: float) -> dict:
    lon = _norm(longitude)
    idx = int(lon * 27 // 360)  # multiply first: lon // (360/27) misreads exact boundaries like 120.0
    pada = int(lon * 108 // 360) % 4 + 1
    return {"index": idx + 1, "name_en": _NAK["names_en"][idx], "name_hi": _NAK["names_hi"][idx],
            "lord": _NAK["lord_cycle"][idx % 9], "pada": pada}


def varga_sign(longitude: float, varga: str) -> int:
    """Sign (1-12) of a sidereal longitude in a divisional chart."""
    if varga not in _VARGAS["data"]:
        raise ChartError(f"varga {varga!r} not in scope; available: {sorted(_VARGAS['data'])}")
    rule = _VARGAS["data"][varga]
    lon = _norm(longitude)
    sign = int(lon // 30) + 1
    part = min(int((lon % 30) * rule["parts"] // 30), rule["parts"] - 1)
    key = {"all": "all", "parity": "odd" if sign % 2 else "even",
           "modality": _MODALITY[(sign - 1) % 3], "element": _ELEMENT[(sign - 1) % 4]}[rule["by"]]
    start = rule["values"][key]
    if rule["mode"] == "table":
        return start[part]
    base = sign + start if rule["mode"] == "from_sign" else start
    return (base - 1 + part * rule["step"]) % 12 + 1


def divisional_chart(varga: str, longitudes: dict[str, float], ascendant_lon: float) -> dict:
    lagna = varga_sign(ascendant_lon, varga)
    planets = {}
    for name, lon in longitudes.items():
        s = varga_sign(lon, varga)
        planets[name] = {"sign": s, "house": (s - lagna) % 12 + 1}
    return {"varga": varga, "name": _VARGAS["names"][varga], "lagna_sign": lagna, "planets": planets}


def build_chart(dt_utc: datetime, lat: float, lon: float, node: str = "mean",
                vargas: tuple[str, ...] | None = None) -> dict:
    """D1 and divisional charts from birth data. Ayanamsha is Lahiri."""
    eph = ephemeris.positions(dt_utc, "LAHIRI", node)
    asc = houses.ascendant(dt_utc, lat, lon, "LAHIRI")
    sid = {n: g["lon_sidereal"] for n, g in eph["grahas"].items()}
    d1 = {}
    for n, g in eph["grahas"].items():
        l = g["lon_sidereal"]
        s = sign_of(l)
        d1[n] = {"longitude": l, "sign": s, "sign_en": _SIGNS["names_en"][s - 1], "degree_in_sign": l % 30,
                 "house": houses.whole_sign_house(l, asc), "lord_of_sign": _SIGNS["lords"][s - 1],
                 "nakshatra": nakshatra(l), "retrograde": g["retrograde"], "speed": g["speed"]}
    a_sign = sign_of(asc)
    codes = vargas or tuple(_VARGAS["data"])
    return {"ayanamsha": eph["ayanamsha"], "node": node, "ephemeris": eph["ephemeris"],
            "ascendant": {"longitude": asc, "sign": a_sign, "sign_en": _SIGNS["names_en"][a_sign - 1],
                          "degree_in_sign": asc % 30, "nakshatra": nakshatra(asc)},
            "grahas": d1,
            "vargas": {c: divisional_chart(c, sid, asc) for c in codes},
            "rules": {"vargas": [_VARGAS["rule_id"], _VARGAS["version"], _VARGAS["support"]]}}
