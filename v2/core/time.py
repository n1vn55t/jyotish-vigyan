"""M0 core.time: UTC instants, local sunrise/sunset, Hindu weekday (docs/03-astronomy-core.md).

Defaults follow docs/06-open-decisions.md D2: upper limb + standard refraction.
No fallback values: every failure is an explicit exception (docs/01-data-policy.md).
"""
from __future__ import annotations

from datetime import date, datetime, time as dtime, timedelta, timezone
from zoneinfo import ZoneInfo

import swisseph as swe

from v2.rules import load_rule

EPHEMERIS = "moshier"  # reported in every result; swap when .se1 files are bundled
_FLAGS = swe.FLG_MOSEPH


class TimeError(ValueError):
    """Base class for time problems."""


class AmbiguousTimeError(TimeError):
    """Wall time occurs twice (clock set back); caller must choose fold."""


class NonexistentTimeError(TimeError):
    """Wall time was skipped (clock set forward)."""


class PolarError(TimeError):
    """Sun does not rise or set at this place and date."""


def to_utc(d: date, t: dtime, tz: str, fold: int | None = None) -> datetime:
    """Local wall time in an IANA zone -> aware UTC datetime, using historical offsets."""
    zone = ZoneInfo(tz)
    naive = datetime.combine(d, t.replace(tzinfo=None))
    a, b = naive.replace(tzinfo=zone, fold=0), naive.replace(tzinfo=zone, fold=1)
    off_a, off_b = a.utcoffset(), b.utcoffset()
    if off_a != off_b:
        if off_a < off_b:  # fold=0 offset smaller => clocks moved forward: wall time skipped
            raise NonexistentTimeError(f"{naive} does not exist in {tz}")
        if fold is None:
            raise AmbiguousTimeError(f"{naive} occurs twice in {tz}; pass fold=0 or 1")
        return (a if fold == 0 else b).astimezone(timezone.utc)
    return a.astimezone(timezone.utc)


def julian_day(dt_utc: datetime) -> float:
    """Julian Day (UT) of an aware datetime."""
    u = dt_utc.astimezone(timezone.utc)
    return swe.julday(u.year, u.month, u.day, u.hour + u.minute / 60 + u.second / 3600 + u.microsecond / 3.6e9)


def from_julian_day(jd: float) -> datetime:
    y, m, d, h = swe.revjul(jd)
    return datetime(y, m, d, tzinfo=timezone.utc) + timedelta(hours=h)


def _next_event(jd: float, kind: int, lat: float, lon: float, altitude: float) -> float:
    status, tret = swe.rise_trans(jd, swe.SUN, kind, (lon, lat, altitude), 1013.25, 15.0, _FLAGS)
    if status == -2:
        raise PolarError("Sun does not rise or set here at this time of year")
    if status < 0:
        raise TimeError(f"swe.rise_trans failed ({status})")
    return tret[0]


def sunrise_sunset(dt_utc: datetime, lat: float, lon: float, altitude: float = 0.0) -> dict:
    """The Hindu day containing dt_utc: last sunrise <= dt, the sunset after it, next sunrise."""
    t = julian_day(dt_utc)
    rise = _next_event(t - 2.0, swe.CALC_RISE, lat, lon, altitude)
    while True:  # step from half a day past a sunrise: asking from the exact instant can return it again
        nxt = _next_event(rise + 0.5, swe.CALC_RISE, lat, lon, altitude)
        if nxt > t:
            break
        rise = nxt
    return {
        "sunrise": from_julian_day(rise),
        "sunset": from_julian_day(_next_event(rise, swe.CALC_SET, lat, lon, altitude)),
        "next_sunrise": from_julian_day(nxt),
        "ephemeris": EPHEMERIS,
    }


def vaar(dt_utc: datetime, lat: float, lon: float, tz: str) -> dict:
    """Hindu weekday: runs sunrise to sunrise, named by the civil weekday of that sunrise."""
    sun = sunrise_sunset(dt_utc, lat, lon)
    local_date = sun["sunrise"].astimezone(ZoneInfo(tz)).date()
    lords = load_rule("weekday_lords")["data"]
    return {"weekday": local_date.weekday(), "lord": lords[local_date.weekday()], **sun}
