"""M4 parashari.panchang: tithi, vara, nakshatra, yoga, karana at an instant, with end times (rules/panchang.yaml).

Lahiri ayanamsha. Each element's end time is found by stepping forward then bisecting; nothing is looked up.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from v2.core import ephemeris
from v2.core.time import vaar
from v2.rules import load_rule
from v2.systems.parashari.chart import nakshatra

_R = load_rule("panchang")
_D = _R["data"]
_STEP_DAYS = 1 / 48  # 30 minutes; every element lasts longer than that


def _angles(dt: datetime) -> dict:
    g = ephemeris.positions(dt, "LAHIRI")["grahas"]
    sun, moon = g["Sun"]["lon_sidereal"], g["Moon"]["lon_sidereal"]
    return {"elongation": (moon - sun) % 360, "moon": moon, "sum": (sun + moon) % 360}


def _end_time(dt: datetime, key: str, unit: float) -> datetime:
    """When angle `key` (always increasing) next crosses a multiple of `unit` degrees, to within 1 second."""
    start = _angles(dt)[key]
    target = (int(start * 1e9 // (unit * 1e9)) + 1) * unit  # next boundary; start is never exactly on one in practice
    need = (target - start) % 360 or unit

    def passed(t: datetime) -> bool:
        return (_angles(t)[key] - start) % 360 >= need

    lo = dt
    for _ in range(int(4 / _STEP_DAYS)):
        hi = lo + timedelta(days=_STEP_DAYS)
        if passed(hi):
            for _ in range(40):  # bisection: 30 min / 2^40 is far below 1 s
                mid = lo + (hi - lo) / 2
                lo, hi = (lo, mid) if passed(mid) else (mid, hi)
            return hi
        lo = hi
    raise RuntimeError(f"no boundary of {key} found within 4 days; ephemeris returned a non-monotone angle")


def _tithi(e: float) -> dict:
    n = int(e // 12) + 1  # 1..30
    paksha = "shukla" if n <= 15 else "krishna"
    name = _D["amavasya_name"] if n == 30 else _D["tithi_names"][(n - 1) % 15]
    return {"number": n, "name": name, "paksha": paksha, "number_in_paksha": (n - 1) % 15 + 1}


def _karana_name(k: int) -> str:
    if k == 1:
        return _D["karana_first"]
    if k >= 58:
        return _D["karana_last"][k - 58]
    return _D["karana_movable"][(k - 2) % 7]


def panchang(dt_utc: datetime, lat: float, lon: float, tz: str) -> dict:
    """Five limbs at an instant. `lat`/`lon`/`tz` are the place used for the sunrise-based weekday."""
    a = _angles(dt_utc)
    k = int(a["elongation"] // 6) + 1  # 1..60
    y = int(a["sum"] * 27 // 360) + 1
    nk = nakshatra(a["moon"])
    ends = {"tithi": _end_time(dt_utc, "elongation", 12), "karana": _end_time(dt_utc, "elongation", 6),
            "nakshatra": _end_time(dt_utc, "moon", 360 / 27), "yoga": _end_time(dt_utc, "sum", 360 / 27)}
    v = vaar(dt_utc, lat, lon, tz)
    return {"tithi": {**_tithi(a["elongation"]), "ends": ends["tithi"]},
            "vara": v,
            "nakshatra": {**nk, "ends": ends["nakshatra"]},
            "yoga": {"number": y, "name": _D["yoga_names"][y - 1], "ends": ends["yoga"]},
            "karana": {"number": k, "name": _karana_name(k), "ends": ends["karana"]},
            "ayanamsha": "LAHIRI", "ephemeris": ephemeris.EPHEMERIS,
            "rule": [_R["rule_id"], _R["version"], _R["support"]]}
