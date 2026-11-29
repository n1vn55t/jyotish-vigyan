"""M11 parashari.gochar: transits and Chandra gochar from the natal Moon (docs/04 section 4.7, rules/chandra_gochar.yaml).

Lahiri ayanamsha, whole-sign houses counted from the natal Moon sign. The Moon's sign interval (ingress and egress)
is found by stepping and bisection to 1 second. KP ayanamsha is deliberately not used here.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from v2.core import ephemeris
from v2.rules import load_rule

_R = load_rule("chandra_gochar")
_D = _R["data"]
FAVOURABLE = set(_D["favourable_houses"])
VEDHA = {int(k): v for k, v in _D["vedha"].items()}
GRAHAS = ephemeris.GRAHAS


class GocharError(ValueError):
    pass


def _sign(lon: float) -> int:
    return int((lon % 360) // 30) + 1


def _house(sign: int, natal_sign: int) -> int:
    return (sign - natal_sign) % 12 + 1


def evaluate(natal_moon_sign: int, transit_signs: dict[str, int], krishna_softening: bool = False) -> dict:
    """Chandra gochar verdict from signs only (pure). `transit_signs` has all 9 grahas incl. the Moon."""
    if krishna_softening:
        raise GocharError("Chandrashtama softening in Krishna paksha (decision D11) is not decided; default is off")
    if set(transit_signs) != set(GRAHAS) or not 1 <= natal_moon_sign <= 12:
        raise GocharError("need natal Moon sign 1-12 and the signs of all 9 grahas")
    h = _house(transit_signs["Moon"], natal_moon_sign)
    out = {"moon_house": h, "favourable_house": h in FAVOURABLE, "vedha": None, "chandrashtama": h == _D["chandrashtama_house"]}
    if h in FAVOURABLE:
        vh = VEDHA[h]
        blockers = [p for p in GRAHAS if p != "Moon" and p not in _D["vedha_exempt"]
                    and _house(transit_signs[p], natal_moon_sign) == vh]
        out["vedha"] = {"house": vh, "blocked_by": blockers, "cancelled": bool(blockers)}
    out["result"] = ("chandrashtama" if out["chandrashtama"] else
                     "favourable" if out["favourable_house"] and not out["vedha"]["cancelled"] else
                     "favourable_cancelled_by_vedha" if out["favourable_house"] else "unfavourable")
    return out


def moon_sign_interval(instant: datetime, node: str = "mean") -> dict:
    """Exact ingress and egress of the Moon's sidereal (Lahiri) sign at `instant`, to within 1 second."""
    sign_at = lambda t: _sign(ephemeris.longitude(t, "Moon", "LAHIRI", node))
    sign = sign_at(instant)

    def edge(direction: int) -> datetime:
        lo, step = instant, timedelta(hours=1) * direction
        for _ in range(24 * 4):
            hi = lo + step
            if sign_at(hi) != sign:
                inside, outside = lo, hi  # lo is still in the sign, hi is out
                while abs(outside - inside) > timedelta(seconds=1):
                    mid = inside + (outside - inside) / 2
                    inside, outside = (mid, outside) if sign_at(mid) == sign else (inside, mid)
                return outside if direction > 0 else inside
            lo = hi
        raise GocharError("Moon stayed in one sign for more than 4 days; ephemeris error")

    return {"sign": sign, "from": edge(-1), "to": edge(+1)}


def chandra_gochar(natal_moon_lon: float, instant: datetime, node: str = "mean",
                   krishna_softening: bool = False) -> dict:
    """Chandra gochar at `instant` from the natal Moon's sidereal (Lahiri) longitude."""
    if instant.tzinfo is None:
        raise GocharError("instant must be timezone-aware")
    pos = ephemeris.positions(instant, "LAHIRI", node)
    signs = {n: _sign(g["lon_sidereal"]) for n, g in pos["grahas"].items()}
    natal = _sign(natal_moon_lon)
    out = evaluate(natal, signs, krishna_softening)
    iv = moon_sign_interval(instant, node)
    return {"natal_moon_sign": natal, "instant": instant, "moon_sign": signs["Moon"],
            "moon_in_sign_from": iv["from"], "moon_in_sign_to": iv["to"], **out,
            "transits": {n: {"sign": s, "house_from_natal_moon": _house(s, natal)} for n, s in signs.items()},
            "ayanamsha": "LAHIRI", "ephemeris": pos["ephemeris"], "rule_id": _R["rule_id"],
            "support": _R["support"]}


def chandra_gochar_timeline(natal_moon_lon: float, start: datetime, end: datetime, node: str = "mean") -> list[dict]:
    """Moon's sign intervals from start to end with house and verdict; vedha is judged at each interval's midpoint."""
    if start.tzinfo is None or end.tzinfo is None or end <= start:
        raise GocharError("start and end must be aware datetimes with end after start")
    out, t = [], start
    while t < end:
        iv = moon_sign_interval(t, node)
        mid_lo, mid_hi = max(iv["from"], start), min(iv["to"], end)
        mid = mid_lo + (mid_hi - mid_lo) / 2
        r = chandra_gochar(natal_moon_lon, mid, node)
        out.append({"from": mid_lo, "to": mid_hi, "sign": iv["sign"], "house": r["moon_house"],
                    "result": r["result"], "vedha": r["vedha"], "vedha_judged_at": mid,
                    "chandrashtama": r["chandrashtama"]})
        t = iv["to"] + timedelta(seconds=1)
    return out
