"""M1 core.ephemeris: geocentric apparent positions of the 9 grahas (docs/03).

Tropical longitude comes from Swiss Ephemeris; sidereal = tropical - ayanamsha.
Ketu = Rahu + 180. Nothing is cached or estimated; errors are raised, not hidden.
"""
from __future__ import annotations

from datetime import datetime

import swisseph as swe

from v2.core.time import EPHEMERIS, _FLAGS, julian_day

GRAHAS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")
_IDS = {"Sun": swe.SUN, "Moon": swe.MOON, "Mars": swe.MARS, "Mercury": swe.MERCURY,
        "Jupiter": swe.JUPITER, "Venus": swe.VENUS, "Saturn": swe.SATURN}
_NODES = {"mean": swe.MEAN_NODE, "true": swe.TRUE_NODE}
AYANAMSHAS = {"LAHIRI": swe.SIDM_LAHIRI, "KRISHNAMURTI": swe.SIDM_KRISHNAMURTI,
              "KRISHNAMURTI_VP291": swe.SIDM_KRISHNAMURTI_VP291}


class EphemerisError(ValueError):
    pass


def ayanamsha(dt_utc: datetime, name: str) -> float:
    """Ayanamsha in degrees, from Swiss Ephemeris (never 'Lahiri minus a constant')."""
    if name not in AYANAMSHAS:
        raise EphemerisError(f"unknown ayanamsha {name!r}; choose from {sorted(AYANAMSHAS)}")
    swe.set_sid_mode(AYANAMSHAS[name])
    return swe.get_ayanamsa_ex_ut(julian_day(dt_utc), _FLAGS)[1]


def positions(dt_utc: datetime, ayanamsha_name: str = "LAHIRI", node: str = "mean") -> dict:
    """All 9 grahas at an instant. Speeds are deg/day in tropical longitude (equal to sidereal speed)."""
    if dt_utc.tzinfo is None:
        raise EphemerisError("dt_utc must be timezone-aware")
    if node not in _NODES:
        raise EphemerisError(f"node must be 'mean' or 'true', got {node!r}")
    jd = julian_day(dt_utc)
    ayan = ayanamsha(dt_utc, ayanamsha_name)
    raw = {n: swe.calc_ut(jd, i, _FLAGS | swe.FLG_SPEED)[0] for n, i in _IDS.items()}
    raw["Rahu"] = swe.calc_ut(jd, _NODES[node], _FLAGS | swe.FLG_SPEED)[0]
    r = raw["Rahu"]
    raw["Ketu"] = ((r[0] + 180) % 360, -r[1], r[2], r[3], r[4], r[5])
    grahas = {}
    for n in GRAHAS:
        lon, lat, _, speed = raw[n][:4]
        grahas[n] = {"lon_tropical": lon, "lon_sidereal": (lon - ayan) % 360, "lat": lat,
                     "speed": speed, "retrograde": speed < 0}
    return {"grahas": grahas, "ayanamsha": {"name": ayanamsha_name, "value": ayan},
            "node": node, "ephemeris": EPHEMERIS, "jd_ut": jd}


def longitude(dt_utc: datetime, body: str, ayanamsha_name: str = "LAHIRI", node: str = "mean") -> float:
    """Sidereal longitude of one graha. Cheaper than `positions` for transit scans; same numbers."""
    if body not in GRAHAS:
        raise EphemerisError(f"unknown graha {body!r}")
    if dt_utc.tzinfo is None:
        raise EphemerisError("dt_utc must be timezone-aware")
    jd = julian_day(dt_utc)
    if body in ("Rahu", "Ketu"):
        if node not in _NODES:
            raise EphemerisError(f"node must be 'mean' or 'true', got {node!r}")
        lon = swe.calc_ut(jd, _NODES[node], _FLAGS)[0][0] + (180 if body == "Ketu" else 0)
    else:
        lon = swe.calc_ut(jd, _IDS[body], _FLAGS)[0][0]
    return (lon - ayanamsha(dt_utc, ayanamsha_name)) % 360
