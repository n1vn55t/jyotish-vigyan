"""M5 parashari.vimshottari: MD, AD, PD, SD and PrD with exact start and end instants (rules/vimshottari.yaml).

Boundaries are computed in exact fractions of a day from the start of the first mahadasha, so children
always tile their parent with no drift; rounding to a microsecond happens once, at output.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from fractions import Fraction

from v2.rules import load_rule
from v2.systems.parashari.chart import nakshatra

_R = load_rule("vimshottari")
_D = _R["data"]
ORDER, YEARS, LEVELS = _D["order"], _D["years"], _D["levels"]
_TOTAL = sum(YEARS.values())  # 120
_YEAR_DAYS = Fraction(str(_D["year_days"]))


class DashaError(ValueError):
    pass


def _origin(birth: datetime, moon_longitude: float) -> tuple[datetime, str, Fraction]:
    """Start of the mahadasha running at birth (before birth), its lord, and the fraction already elapsed."""
    if birth.tzinfo is None:
        raise DashaError("birth must be timezone-aware")
    lon = moon_longitude % 360
    scaled = Fraction(lon) * 27 / 360  # exact: float -> Fraction is lossless
    elapsed = scaled - int(scaled)
    lord = nakshatra(lon)["lord"]
    days_into = elapsed * YEARS[lord] * _YEAR_DAYS
    return birth - _to_delta(days_into), lord, elapsed


def _to_delta(days: Fraction) -> timedelta:
    return timedelta(microseconds=round(days * 86_400_000_000))


def _split(start: Fraction, length: Fraction, lord: str, level: int) -> list[dict]:
    """Subperiods of a period starting with its own lord, lengths proportional to the lords' years."""
    i = ORDER.index(lord)
    out, t = [], start
    for lord_k in (ORDER[(i + k) % 9] for k in range(9)):
        span = length * YEARS[lord_k] / _TOTAL
        out.append({"level": LEVELS[level], "lord": lord_k, "_s": t, "_e": t + span})
        t += span
    return out


def _mahadashas(lord0: str) -> list[dict]:
    out, t, i = [], Fraction(0), ORDER.index(lord0)
    for k in range(9):
        lord = ORDER[(i + k) % 9]
        span = YEARS[lord] * _YEAR_DAYS
        out.append({"level": LEVELS[0], "lord": lord, "_s": t, "_e": t + span})
        t += span
    return out


def _render(p: dict, origin: datetime, children: list | None = None) -> dict:
    r = {"level": p["level"], "lord": p["lord"], "start": origin + _to_delta(p["_s"]),
         "end": origin + _to_delta(p["_e"])}
    if children is not None:
        r["sub"] = children
    return r


def _tree(p: dict, origin: datetime, depth: int) -> dict:
    lvl = LEVELS.index(p["level"])
    if lvl + 1 >= depth:
        return _render(p, origin)
    kids = [_tree(c, origin, depth) for c in _split(p["_s"], p["_e"] - p["_s"], p["lord"], lvl + 1)]
    return _render(p, origin, kids)


def timeline(birth: datetime, moon_longitude: float, depth: int = 2) -> dict:
    """Mahadashas (and subperiods down to `depth` levels, 1-5) from the birth Moon's sidereal longitude.

    The first mahadasha starts before birth; `balance` is what remains of it at birth.
    """
    if not 1 <= depth <= 5:
        raise DashaError("depth must be 1-5")
    origin, lord0, elapsed = _origin(birth, moon_longitude)
    mds = [_tree(m, origin, depth) for m in _mahadashas(lord0)]
    balance_days = (1 - elapsed) * YEARS[lord0] * _YEAR_DAYS
    return {"birth_lord": lord0, "balance": {"lord": lord0, "years": float(balance_days / _YEAR_DAYS),
                                             "ends": mds[0]["end"]},
            "year_days": float(_YEAR_DAYS), "mahadashas": mds,
            "rule": [_R["rule_id"], _R["version"], _R["support"]]}


def active(birth: datetime, moon_longitude: float, instant: datetime, levels: int = 5) -> list[dict]:
    """The running period at each level (MD down to `levels`) at an exact instant."""
    if instant.tzinfo is None:
        raise DashaError("instant must be timezone-aware")
    if instant < birth:
        raise DashaError("instant is before birth")
    if not 1 <= levels <= 5:
        raise DashaError("levels must be 1-5")
    origin, lord0, _ = _origin(birth, moon_longitude)
    off = Fraction((instant - origin) // timedelta(microseconds=1), 86_400_000_000)
    level_periods = _mahadashas(lord0)
    chain = []
    for lvl in range(levels):
        hit = next((p for p in level_periods if p["_s"] <= off < p["_e"]), None)
        if hit is None:
            raise DashaError("instant is beyond the 120-year cycle")
        chain.append(_render(hit, origin))
        if lvl + 1 < levels:
            level_periods = _split(hit["_s"], hit["_e"] - hit["_s"], hit["lord"], lvl + 1)
    return chain
