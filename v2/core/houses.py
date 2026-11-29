"""M2 core.houses: whole-sign houses (Parashari, Lal Kitab) and Placidus cusps (KP), docs/03.

Placidus is computed tropically by Swiss Ephemeris, then the ayanamsha is subtracted (FLG_SIDEREAL).
Where Placidus is undefined an error is raised; no other house system is substituted.
"""
from __future__ import annotations

from datetime import datetime

import swisseph as swe

from v2.core.ephemeris import AYANAMSHAS, EphemerisError
from v2.core.time import _FLAGS, julian_day


class HouseError(ValueError):
    pass


class PlacidusUndefinedError(HouseError):
    pass


def placidus(dt_utc: datetime, lat: float, lon: float, ayanamsha_name: str = "KRISHNAMURTI") -> dict:
    """Sidereal Placidus cusps 1..12 (list index 0 = cusp 1), plus ascendant and MC."""
    if dt_utc.tzinfo is None:
        raise HouseError("dt_utc must be timezone-aware")
    if ayanamsha_name not in AYANAMSHAS:
        raise EphemerisError(f"unknown ayanamsha {ayanamsha_name!r}; choose from {sorted(AYANAMSHAS)}")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise HouseError(f"latitude/longitude out of range: {lat}, {lon}")
    jd = julian_day(dt_utc)
    swe.set_sid_mode(AYANAMSHAS[ayanamsha_name])
    try:
        cusps, ascmc = swe.houses_ex(jd, lat, lon, b"P", swe.FLG_SIDEREAL | _FLAGS)
    except swe.Error as e:
        raise PlacidusUndefinedError(f"Placidus is undefined at latitude {lat} (near the polar circle): {e}") from e
    return {"cusps": list(cusps), "ascendant": ascmc[0], "mc": ascmc[1], "system": "placidus",
            "ayanamsha": ayanamsha_name}


def whole_sign(ascendant_sidereal: float) -> list[int]:
    """Sign number (1-12) of houses 1..12 from a sidereal ascendant longitude."""
    first = int((ascendant_sidereal % 360) // 30)
    return [(first + i) % 12 + 1 for i in range(12)]


def whole_sign_house(longitude: float, ascendant_sidereal: float) -> int:
    return (int((longitude % 360) // 30) - int((ascendant_sidereal % 360) // 30)) % 12 + 1


def cusp_house(longitude: float, cusps: list[float]) -> int:
    """House n if longitude lies in [cusp n, cusp n+1), handling the 360 degree wrap."""
    if len(cusps) != 12:
        raise HouseError("need 12 cusps")
    lon = longitude % 360
    for n in range(12):
        start, end = cusps[n] % 360, cusps[(n + 1) % 12] % 360
        if (lon - start) % 360 < (end - start) % 360:
            return n + 1
    raise HouseError(f"longitude {longitude} fell in no house; cusps not increasing")


def ascendant(dt_utc: datetime, lat: float, lon: float, ayanamsha_name: str = "LAHIRI") -> float:
    """Sidereal ascendant longitude. Uses the whole-sign system, so it works at any latitude."""
    if dt_utc.tzinfo is None:
        raise HouseError("dt_utc must be timezone-aware")
    if ayanamsha_name not in AYANAMSHAS:
        raise EphemerisError(f"unknown ayanamsha {ayanamsha_name!r}; choose from {sorted(AYANAMSHAS)}")
    swe.set_sid_mode(AYANAMSHAS[ayanamsha_name])
    try:
        _, ascmc = swe.houses_ex(julian_day(dt_utc), lat, lon, b"W", swe.FLG_SIDEREAL | _FLAGS)
    except swe.Error as e:
        raise HouseError(f"ascendant undefined at latitude {lat}: {e}") from e
    return ascmc[0]
