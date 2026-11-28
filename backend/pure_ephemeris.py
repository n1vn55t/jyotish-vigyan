"""Pure-Python Meeus-style sidereal ephemeris for the nine classical grahas."""

from datetime import date, datetime, time, timedelta, timezone
from math import acos, asin, atan2, cos, degrees, floor, radians, sin, sqrt, tan
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    import swisseph as _swe  # type: ignore[import-not-found]
    _HAS_SWISSEPH = True
except ImportError:  # pragma: no cover
    _swe = None
    _HAS_SWISSEPH = False


_J2000 = 2451545.0
_DAY_SECONDS = 86400.0
_AYANAMSHA_J2000 = 23.857092
_PRECESSION_ARCSECONDS_PER_YEAR = 50.290966

# J2000 mean orbital elements and secular rates per Julian century.
# Values are degrees except the semi-major axis (AU) and eccentricity.
_ORBITAL_ELEMENTS = {
    "Earth": {
        "semi_major_axis": 1.000001018,
        "longitude": (100.466457, 35999.3728565),
        "eccentricity": (0.016708634, -0.000042037, -0.0000001267),
        "inclination": (0.0, 0.0, 0.0),
        "node": (0.0, 0.0, 0.0),
        "perihelion": (102.937348, 0.3225557, 0.00015026),
    },
    "Mercury": {
        "semi_major_axis": 0.387098,
        "longitude": (252.250906, 149472.6746358),
        "eccentricity": (0.20563175, 0.000020406, -0.0000000284),
        "inclination": (7.004986, -0.0059516, 0.00000081),
        "node": (48.330893, -0.1254229, -0.00008833),
        "perihelion": (77.456119, 0.1588643, -0.00001342),
    },
    "Venus": {
        "semi_major_axis": 0.723332,
        "longitude": (181.979801, 58517.8156760),
        "eccentricity": (0.00677188, -0.000047766, 0.0000000975),
        "inclination": (3.394662, -0.0008568, -0.00003244),
        "node": (76.679920, -0.2780080, -0.00014256),
        "perihelion": (131.563707, 0.0048646, -0.00138232),
    },
    "Mars": {
        "semi_major_axis": 1.523679,
        "longitude": (355.433275, 19140.2993313),
        "eccentricity": (0.09340062, 0.000090483, -0.0000000806),
        "inclination": (1.849726, -0.0081479, -0.00002255),
        "node": (49.558093, -0.2949846, -0.00063993),
        "perihelion": (336.060234, 0.4439016, -0.00017313),
    },
    "Jupiter": {
        "semi_major_axis": 5.20260,
        "longitude": (34.351519, 3034.9056606),
        "eccentricity": (0.04849485, 0.000163244, -0.0000004719),
        "inclination": (1.303267, -0.0019877, 0.0000332),
        "node": (100.464407, 0.1766828, 0.00090387),
        "perihelion": (14.331207, 0.2155209, 0.00072211),
    },
    "Saturn": {
        "semi_major_axis": 9.55491,
        "longitude": (50.077444, 1222.1138488),
        "eccentricity": (0.05550862, -0.000346818, -0.0000006456),
        "inclination": (2.488878, 0.0025515, -0.00004903),
        "node": (113.665503, -0.2566722, -0.00018399),
        "perihelion": (93.057237, 0.5665415, 0.00052850),
    },
}

_MOON_LONGITUDE_TERMS = (
    (0, 0, 1, 0, 6288774),
    (2, 0, -1, 0, 1274027),
    (2, 0, 0, 0, 658314),
    (0, 0, 2, 0, 213618),
    (0, 1, 0, 0, -185116),
    (0, 0, 0, 2, -114332),
    (2, 0, -2, 0, 58793),
    (2, -1, -1, 0, 57066),
    (2, 0, 1, 0, 53322),
    (2, -1, 0, 0, 45758),
    (0, 1, -1, 0, -40923),
    (1, 0, 0, 0, -34720),
    (0, 1, 1, 0, -30383),
    (2, 0, 0, -2, 15327),
    (0, 0, 1, 2, -12528),
    (0, 0, 1, -2, 10980),
    (4, 0, -1, 0, 10675),
    (0, 0, 3, 0, 10034),
    (4, 0, -2, 0, 8548),
    (2, 1, -1, 0, -7888),
    (2, 1, 0, 0, -6766),
    (1, 0, -1, 0, -5163),
    (1, 1, 0, 0, 4987),
    (2, -1, 1, 0, 4036),
    (2, 0, 2, 0, 3994),
    (4, 0, 0, 0, 3861),
    (2, 0, -3, 0, 3665),
    (0, 1, -2, 0, -2689),
    (2, 0, -1, 2, -2602),
    (2, -1, -2, 0, 2390),
    (1, 0, 1, 0, -2348),
    (2, -2, 0, 0, 2236),
    (0, 1, 2, 0, -2120),
    (0, 2, 0, 0, -2069),
    (2, -2, -1, 0, 2048),
    (2, 0, 1, -2, -1773),
    (2, 0, 0, 2, -1595),
    (4, -1, -1, 0, 1215),
    (0, 0, 2, 2, -1110),
    (3, 0, -1, 0, -892),
    (2, 1, 1, 0, -810),
    (4, -1, -2, 0, 759),
    (0, 2, -1, 0, -713),
    (2, 2, -1, 0, -700),
    (2, 1, -2, 0, 691),
    (2, -1, 0, -2, 596),
    (4, 0, 1, 0, 549),
    (0, 0, 4, 0, 537),
    (4, -1, 0, 0, 520),
    (1, 0, -2, 0, -487),
    (2, 1, 0, -2, -399),
    (0, 0, 2, -2, -381),
    (1, 1, 1, 0, 351),
    (3, 0, -2, 0, -340),
    (4, 0, -3, 0, 330),
    (2, -1, 2, 0, 327),
    (0, 2, 1, 0, -323),
    (1, 1, -1, 0, 299),
    (2, 0, 3, 0, 294),
)

_NUTATION_TERMS = (
    (0, 0, 0, 0, 1, -171996, -174.2, 92025, 8.9),
    (-2, 0, 0, 2, 2, -13187, -1.6, 5736, -3.1),
    (0, 0, 0, 2, 2, -2274, -0.2, 977, -0.5),
    (0, 0, 0, 0, 2, 2062, 0.2, -895, 0.5),
    (0, 1, 0, 0, 0, 1426, -3.4, 54, -0.1),
    (0, 0, 1, 0, 0, 712, 0.1, -7, 0.0),
    (-2, 1, 0, 2, 2, -517, 1.2, 224, -0.6),
    (0, 0, 0, 2, 1, -386, -0.4, 200, 0.0),
    (0, 0, 1, 2, 2, -301, 0.0, 129, -0.1),
    (-2, -1, 0, 2, 2, 217, -0.5, -95, 0.3),
)


def _polynomial(coefficients, centuries):
    return sum(coefficient * centuries**power for power, coefficient in enumerate(coefficients))


def _normalize(degrees_value):
    return degrees_value % 360.0


def _radians(degrees_value):
    return radians(_normalize(degrees_value))


def julian_day(utc_datetime):
    """Return the Gregorian Julian Day for an aware datetime."""
    if utc_datetime.tzinfo is None or utc_datetime.utcoffset() is None:
        raise ValueError("A timezone-aware datetime is required.")
    utc_value = utc_datetime.astimezone(timezone.utc)
    epoch = datetime(2000, 1, 1, 12, tzinfo=timezone.utc)
    return _J2000 + (utc_value - epoch).total_seconds() / _DAY_SECONDS


def julian_centuries(jd):
    """Return Julian centuries from J2000.0."""
    return (jd - _J2000) / 36525.0


def _delta_t_seconds(jd):
    instant = datetime(2000, 1, 1, 12, tzinfo=timezone.utc) + timedelta(
        days=jd - _J2000
    )
    year_start = datetime(instant.year, 1, 1, tzinfo=timezone.utc)
    next_year = datetime(instant.year + 1, 1, 1, tzinfo=timezone.utc)
    year = instant.year + (instant - year_start).total_seconds() / (
        next_year - year_start
    ).total_seconds()
    if year < 1860:
        t = year - 1800.0
        return (
            13.72
            - 0.332447 * t
            + 0.0068612 * t**2
            + 0.0041116 * t**3
            - 0.00037436 * t**4
            + 0.0000121272 * t**5
            - 0.0000001699 * t**6
            + 0.000000000875 * t**7
        )
    if year < 1900:
        t = year - 1860.0
        return (
            7.62
            + 0.5737 * t
            - 0.251754 * t**2
            + 0.01680668 * t**3
            - 0.0004473624 * t**4
            + t**5 / 233174.0
        )
    if year < 1920:
        t = year - 1900.0
        return (
            -2.79
            + 1.494119 * t
            - 0.0598939 * t**2
            + 0.0061966 * t**3
            - 0.000197 * t**4
        )
    if year < 1941:
        t = year - 1920.0
        return 21.20 + 0.84493 * t - 0.076100 * t**2 + 0.0020936 * t**3
    if year < 1961:
        t = year - 1950.0
        return 29.07 + 0.407 * t - t**2 / 233.0 + t**3 / 2547.0
    if year < 1986:
        t = year - 1975.0
        return 45.45 + 1.067 * t - t**2 / 260.0 - t**3 / 718.0
    if year < 2005:
        t = year - 2000.0
        return (
            63.86
            + 0.3345 * t
            - 0.060374 * t**2
            + 0.0017275 * t**3
            + 0.000651814 * t**4
            + 0.00002373599 * t**5
        )
    if year < 2050:
        t = year - 2000.0
        return 62.92 + 0.32217 * t + 0.005589 * t**2
    t = (year - 1820.0) / 100.0
    delta_t = -20.0 + 32.0 * t**2
    if year < 2150:
        delta_t -= 0.5628 * (2150.0 - year)
    return delta_t


def _terrestrial_julian_day(jd):
    return jd + _delta_t_seconds(jd) / _DAY_SECONDS


def lahiri_ayanamsha(jd):
    """Return Lahiri (Chitrapaksha) ayanamsha in degrees."""
    julian_years = (jd - _J2000) / 365.25
    return _AYANAMSHA_J2000 + (
        _PRECESSION_ARCSECONDS_PER_YEAR * julian_years / 3600.0
    )


def nutation(jd):
    """Return the ten largest Meeus nutation terms in longitude and obliquity."""
    centuries = julian_centuries(_terrestrial_julian_day(jd))
    arguments = (
        297.85036 + 445267.111480 * centuries - 0.0019142 * centuries**2
        + centuries**3 / 189474.0,
        357.52772 + 35999.050340 * centuries - 0.0001603 * centuries**2
        - centuries**3 / 300000.0,
        134.96298 + 477198.867398 * centuries + 0.0086972 * centuries**2
        + centuries**3 / 56250.0,
        93.27191 + 483202.017538 * centuries - 0.0036825 * centuries**2
        + centuries**3 / 327270.0,
        125.04452 - 1934.136261 * centuries + 0.0020708 * centuries**2
        + centuries**3 / 450000.0,
    )
    arguments_radians = tuple(radians(_normalize(value)) for value in arguments)
    delta_psi = 0.0
    delta_epsilon = 0.0
    for row in _NUTATION_TERMS:
        angle = sum(row[index] * arguments_radians[index] for index in range(5))
        delta_psi += (row[5] + row[6] * centuries) * sin(angle)
        delta_epsilon += (row[7] + row[8] * centuries) * cos(angle)
    return delta_psi / 36_000_000.0, delta_epsilon / 36_000_000.0


def true_lahiri_ayanamsha(jd):
    """Return Lahiri ayanamsha referred to the true equinox of date."""
    delta_psi, _ = nutation(jd)
    return lahiri_ayanamsha(jd) + delta_psi


def _solve_kepler(mean_anomaly, eccentricity):
    mean = radians(_normalize(mean_anomaly))
    eccentric = mean
    for _ in range(12):
        correction = (eccentric - eccentricity * sin(eccentric) - mean) / (
            1.0 - eccentricity * cos(eccentric)
        )
        eccentric -= correction
        if abs(correction) < 1e-12:
            break
    return eccentric


def _heliocentric_position(body, centuries):
    elements = _ORBITAL_ELEMENTS[body]
    longitude = _polynomial(elements["longitude"], centuries)
    eccentricity = _polynomial(elements["eccentricity"], centuries)
    inclination = radians(_polynomial(elements["inclination"], centuries))
    node = radians(_polynomial(elements["node"], centuries))
    perihelion = _polynomial(elements["perihelion"], centuries)
    mean_anomaly = longitude - perihelion
    eccentric_anomaly = _solve_kepler(mean_anomaly, eccentricity)

    x_orbit = cos(eccentric_anomaly) - eccentricity
    y_orbit = sqrt(1.0 - eccentricity * eccentricity) * sin(eccentric_anomaly)
    true_anomaly = atan2(y_orbit, x_orbit)
    equation_of_center = true_anomaly - radians(_normalize(mean_anomaly))
    radius = elements["semi_major_axis"] * sqrt(
        x_orbit * x_orbit + y_orbit * y_orbit
    )
    argument = radians(longitude) - node + equation_of_center
    x = radius * (cos(node) * cos(argument) - sin(node) * sin(argument) * cos(inclination))
    y = radius * (sin(node) * cos(argument) + cos(node) * sin(argument) * cos(inclination))
    z = radius * sin(argument) * sin(inclination)
    return x, y, z


def _moon_tropical_longitude(centuries):
    t = centuries
    mean_longitude = 218.3164477 + 481267.88123421 * t - 0.0015786 * t**2 + t**3 / 538841 - t**4 / 65194000
    elongation = 297.8501921 + 445267.1114034 * t - 0.0018819 * t**2 + t**3 / 545868 - t**4 / 113065000
    sun_anomaly = 357.5291092 + 35999.0502909 * t - 0.0001536 * t**2 + t**3 / 24490000
    moon_anomaly = 134.9633964 + 477198.8675055 * t + 0.0087414 * t**2 + t**3 / 69699 - t**4 / 14712000
    latitude_argument = 93.2720950 + 483202.0175233 * t - 0.0036539 * t**2 - t**3 / 3526000 + t**4 / 863310000

    d = radians(_normalize(elongation))
    m = radians(_normalize(sun_anomaly))
    moon_m = radians(_normalize(moon_anomaly))
    f = radians(_normalize(latitude_argument))
    eccentricity_factor = 1.0 - 0.002516 * t - 0.0000074 * t**2
    correction_microdegrees = 0.0
    for d_coefficient, m_coefficient, moon_coefficient, f_coefficient, coefficient in (
        _MOON_LONGITUDE_TERMS
    ):
        eccentricity_power = abs(m_coefficient)
        factor = eccentricity_factor**eccentricity_power
        argument = (
            d_coefficient * d
            + m_coefficient * m
            + moon_coefficient * moon_m
            + f_coefficient * f
        )
        correction_microdegrees += coefficient * factor * sin(argument)

    a1 = radians(_normalize(119.75 + 131.849 * t))
    a2 = radians(_normalize(53.09 + 479264.290 * t))
    correction_microdegrees += (
        3958.0 * sin(a1)
        + 1962.0 * sin(radians(_normalize(mean_longitude)) - f)
        + 318.0 * sin(a2)
    )
    return _normalize(mean_longitude + correction_microdegrees / 1_000_000.0)


def _great_inequality_correction(planet, centuries):
    jupiter_longitude = _polynomial(
        _ORBITAL_ELEMENTS["Jupiter"]["longitude"],
        centuries,
    )
    saturn_longitude = _polynomial(
        _ORBITAL_ELEMENTS["Saturn"]["longitude"],
        centuries,
    )
    argument = radians(
        _normalize(2.0 * jupiter_longitude - 5.0 * saturn_longitude - 67.6)
    )
    if planet == "Jupiter":
        return -0.332 * sin(argument)
    if planet == "Saturn":
        return 0.812 * sin(argument)
    return 0.0


_SWE_BODIES = {"Sun": 0, "Moon": 1, "Mercury": 2, "Venus": 3, "Mars": 4, "Jupiter": 5, "Saturn": 6}


def _swe_tropical_longitudes(jd):
    """Tropical longitudes (true equinox of date) from Swiss Ephemeris (built-in Moshier, no data files)."""
    return {
        name: _normalize(_swe.calc_ut(jd, body, _swe.FLG_MOSEPH)[0][0])
        for name, body in _SWE_BODIES.items()
    }


def planetary_longitudes(jd):
    """Return geocentric tropical and Lahiri sidereal longitudes by planet."""
    centuries = julian_centuries(_terrestrial_julian_day(jd))
    earth = _heliocentric_position("Earth", centuries)
    delta_psi, _ = nutation(jd)
    ayanamsha = true_lahiri_ayanamsha(jd)
    tropical = {
        "Moon": _normalize(_moon_tropical_longitude(centuries) + delta_psi)
    }
    for planet in ("Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn"):
        if planet == "Sun":
            geo_x, geo_y, _ = (-earth[0], -earth[1], -earth[2])
        else:
            position = _heliocentric_position(planet, centuries)
            correction = _great_inequality_correction(planet, centuries)
            if correction:
                correction_radians = radians(correction)
                position = (
                    position[0] * cos(correction_radians)
                    - position[1] * sin(correction_radians),
                    position[0] * sin(correction_radians)
                    + position[1] * cos(correction_radians),
                    position[2],
                )
            geo_x = position[0] - earth[0]
            geo_y = position[1] - earth[1]
        # Orbital elements are J2000 ecliptic; precess to the mean equinox of date.
        precession = (5028.796195 * centuries + 1.1054348 * centuries**2) / 3600.0
        tropical[planet] = _normalize(
            degrees(atan2(geo_y, geo_x)) + precession + delta_psi
        )

    if _HAS_SWISSEPH and _swe is not None:
        try:
            tropical = _swe_tropical_longitudes(jd)
        except Exception:  # ponytail: silent fallback to Meeus (~1-80' error); log if this ever fires in prod
            pass
    sidereal = {
        planet: _normalize(longitude - ayanamsha)
        for planet, longitude in tropical.items()
    }
    mean_node = _normalize(125.04452 - 1934.136261 * centuries)
    sidereal["Rahu"] = _normalize(mean_node - lahiri_ayanamsha(jd))
    sidereal["Ketu"] = _normalize(sidereal["Rahu"] + 180.0)
    return tropical, sidereal


_RETROGRADE_PLANETS = ("Mars", "Mercury", "Jupiter", "Venus", "Saturn")


def _wrapped_delta(after, before):
    return (after - before + 180.0) % 360.0 - 180.0


def planetary_speeds_and_retrograde(jd):
    """Return daily sidereal speed (deg/day) and retrograde boolean for all 9 grahas."""
    _, before = planetary_longitudes(jd - 0.5)
    _, after = planetary_longitudes(jd + 0.5)
    speeds = {}
    retrograde = {}
    for planet in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
        speed = _wrapped_delta(after[planet], before[planet])
        speeds[planet] = round(speed, 6)
        if planet in ("Rahu", "Ketu"):
            retrograde[planet] = True
        elif planet in _RETROGRADE_PLANETS:
            retrograde[planet] = speed < 0.0
        else:
            retrograde[planet] = False
    return speeds, retrograde


def _mean_obliquity(centuries):
    seconds = (
        21.448
        - 46.8150 * centuries
        - 0.00059 * centuries**2
        + 0.001813 * centuries**3
    )
    return 23.0 + 26.0 / 60.0 + seconds / 3600.0


def _mean_sidereal_time(jd):
    centuries = julian_centuries(jd)
    return _normalize(
        280.46061837
        + 360.98564736629 * (jd - _J2000)
        + 0.000387933 * centuries**2
        - centuries**3 / 38710000.0
    )


def _sidereal_time(jd):
    centuries = julian_centuries(jd)
    delta_psi, delta_epsilon = nutation(jd)
    true_obliquity = _mean_obliquity(centuries) + delta_epsilon
    return _normalize(
        _mean_sidereal_time(jd)
        + delta_psi * cos(radians(true_obliquity))
    )


def _angles(jd, latitude, longitude, ayanamsha):
    centuries = julian_centuries(jd)
    delta_epsilon = nutation(jd)[1]
    obliquity = radians(_mean_obliquity(centuries) + delta_epsilon)
    local_sidereal_degrees = _normalize(_sidereal_time(jd) + longitude)
    local_sidereal = radians(local_sidereal_degrees)
    latitude_radians = radians(latitude)
    ascendant_tropical = degrees(
        atan2(
            cos(local_sidereal),
            -(
                sin(obliquity) * tan(latitude_radians)
                + cos(obliquity) * sin(local_sidereal)
            ),
        )
    )
    midheaven_tropical = degrees(
        atan2(
            sin(local_sidereal),
            cos(local_sidereal) * cos(obliquity),
        )
    )
    return (
        _normalize(ascendant_tropical - ayanamsha),
        _normalize(midheaven_tropical - ayanamsha),
        obliquity,
    )


def _swe_jd_ut(utc_dt: datetime) -> float:
    utc_val = utc_dt.astimezone(timezone.utc)
    if _HAS_SWISSEPH and _swe is not None:
        ut_hour = (
            utc_val.hour
            + utc_val.minute / 60.0
            + utc_val.second / 3600.0
            + utc_val.microsecond / 3_600_000_000.0
        )
        return float(_swe.julday(utc_val.year, utc_val.month, utc_val.day, ut_hour))
    return julian_day(utc_val)


def _datetime_utc_from_jd(jd_ut: float) -> datetime:
    if _HAS_SWISSEPH and _swe is not None:
        year, month, day, hour_frac = _swe.revjul(jd_ut)
        whole_sec = int(round(hour_frac * 3600.0))
        return datetime(year, month, day, tzinfo=timezone.utc) + timedelta(seconds=whole_sec)
    unix_days = jd_ut - 2440587.5
    return (datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(days=unix_days)).replace(microsecond=0)


def _solar_rise_set_for_local_date(
    local_date: date,
    latitude: float,
    longitude: float,
) -> tuple[datetime | None, datetime | None, str]:
    """Compute UTC sunrise and sunset for `local_date` at (latitude, longitude)."""
    solar_offset = timedelta(hours=longitude / 15.0)
    local_midnight_utc = datetime.combine(local_date, time(0, 0), tzinfo=timezone.utc) - solar_offset

    if _HAS_SWISSEPH and _swe is not None:
        try:
            jd_start = _swe_jd_ut(local_midnight_utc)
            res_rise, tret_rise = _swe.rise_trans(jd_start, _swe.SUN, _swe.CALC_RISE, (longitude, latitude, 0.0))
            res_set, tret_set = _swe.rise_trans(jd_start, _swe.SUN, _swe.CALC_SET, (longitude, latitude, 0.0))
            sunrise_utc = _datetime_utc_from_jd(float(tret_rise[0])) if res_rise == 0 else None
            sunset_utc = _datetime_utc_from_jd(float(tret_set[0])) if res_set == 0 else None
            return sunrise_utc, sunset_utc, "pyswisseph"
        except Exception:
            pass

    # Pure-Python astronomical hour-angle fallback if swisseph is unavailable or polar
    jd_noon = julian_day(local_midnight_utc + timedelta(hours=12))
    centuries = julian_centuries(jd_noon)
    mean_lon = (280.46646 + centuries * (36000.76983 + centuries * 0.0003032)) % 360.0
    anom = radians(357.52911 + centuries * (35999.05029 - 0.0001537 * centuries))
    ecl_lon = radians(
        mean_lon
        + (1.914602 - centuries * (0.004817 + 0.000014 * centuries)) * sin(anom)
        + 0.019993 * sin(2.0 * anom)
    )
    obl = radians(23.439291 - 0.0130042 * centuries)
    sin_decl = sin(obl) * sin(ecl_lon)
    cos_decl = cos(asin(max(-1.0, min(1.0, sin_decl))))
    lat_rad = radians(latitude)
    cos_ha = (cos(radians(90.833)) - sin(lat_rad) * sin_decl) / max(1e-9, cos(lat_rad) * cos_decl)
    if cos_ha < -1.0 or cos_ha > 1.0:
        return None, None, "polar_fallback"
    ha_deg = degrees(acos(max(-1.0, min(1.0, cos_ha))))
    noon_utc = datetime.combine(local_date, time(12, 0), tzinfo=timezone.utc) - solar_offset
    half_day = timedelta(hours=ha_deg / 15.0)
    return (noon_utc - half_day), (noon_utc + half_day), "pure_python_solar"


def compute_local_sunrise_sunset(
    dt: datetime,
    latitude: float,
    longitude: float,
    *,
    tzinfo: Any = None,
) -> dict[str, Any]:
    """
    Compute birthplace local sunrise, sunset, next sunrise, and sunrise-to-sunrise
    Hindu Vedic date/weekday using pyswisseph swe.rise_trans() (with solar fallback).
    """
    if not -90.0 <= latitude <= 90.0:
        raise ValueError("Latitude must be between -90 and 90 degrees.")
    if not -180.0 <= longitude <= 180.0:
        raise ValueError("Longitude must be between -180 and 180 degrees.")

    local_tz = tzinfo or dt.tzinfo or timezone.utc
    aware_dt = dt.replace(tzinfo=local_tz) if dt.tzinfo is None else dt
    dt_utc = aware_dt.astimezone(timezone.utc)
    dt_local = dt_utc.astimezone(local_tz)

    solar_offset = timedelta(hours=longitude / 15.0)
    solar_date = (dt_utc + solar_offset).date()

    rise_prev, set_prev, engine = _solar_rise_set_for_local_date(solar_date - timedelta(days=1), latitude, longitude)
    rise_curr, set_curr, _ = _solar_rise_set_for_local_date(solar_date, latitude, longitude)
    rise_next, set_next, _ = _solar_rise_set_for_local_date(solar_date + timedelta(days=1), latitude, longitude)

    if rise_curr is None:
        return {
            "engine": engine,
            "query_utc": dt_utc,
            "query_local": dt_local,
            "local_tz": local_tz,
            "calendar_date": dt_local.date(),
            "vedic_date": dt_local.date(),
            "vedic_weekday": dt_local.weekday(),
            "vaar_basis": "local_solar_date_fallback",
            "sunrise_utc": None,
            "sunset_utc": None,
            "next_sunrise_utc": None,
            "sunrise_local": None,
            "sunset_local": None,
            "next_sunrise_local": None,
            "is_daytime": None,
            "calendar_sunrise_utc": None,
            "calendar_sunset_utc": None,
            "calendar_sunrise_local": None,
            "calendar_sunset_local": None,
        }

    if rise_next is not None and dt_utc >= rise_next:
        vedic_date = solar_date + timedelta(days=1)
        day_sunrise, day_sunset = rise_next, set_next
        after_sunrise, _, _ = _solar_rise_set_for_local_date(solar_date + timedelta(days=2), latitude, longitude)
    elif dt_utc >= rise_curr:
        vedic_date = solar_date
        day_sunrise, day_sunset = rise_curr, set_curr
        after_sunrise = rise_next
    else:
        vedic_date = solar_date - timedelta(days=1)
        day_sunrise, day_sunset = rise_prev, set_prev
        after_sunrise = rise_curr

    is_daytime = bool(day_sunrise is not None and day_sunset is not None and day_sunrise <= dt_utc < day_sunset)
    return {
        "engine": engine,
        "query_utc": dt_utc,
        "query_local": dt_local,
        "local_tz": local_tz,
        "calendar_date": dt_local.date(),
        "vedic_date": vedic_date,
        "vedic_weekday": vedic_date.weekday(),
        "vaar_basis": "local_sunrise" if day_sunrise is not None else "local_solar_date_fallback",
        "sunrise_utc": day_sunrise,
        "sunset_utc": day_sunset,
        "next_sunrise_utc": after_sunrise,
        "sunrise_local": day_sunrise.astimezone(local_tz) if day_sunrise else None,
        "sunset_local": day_sunset.astimezone(local_tz) if day_sunset else None,
        "next_sunrise_local": after_sunrise.astimezone(local_tz) if after_sunrise else None,
        "is_daytime": is_daytime,
        "calendar_sunrise_utc": rise_curr,
        "calendar_sunset_utc": set_curr,
        "calendar_sunrise_local": rise_curr.astimezone(local_tz) if rise_curr else None,
        "calendar_sunset_local": set_curr.astimezone(local_tz) if set_curr else None,
    }


def calculate_chart(
    birth_date,
    birth_time,
    latitude,
    longitude,
    *,
    utc_offset_hours=None,
    timezone_name=None,
):
    """Calculate a Lahiri sidereal chart with whole-sign houses."""
    if not -90.0 <= latitude <= 90.0:
        raise ValueError("Latitude must be between -90 and 90 degrees.")
    if not -180.0 <= longitude <= 180.0:
        raise ValueError("Longitude must be between -180 and 180 degrees.")
    if (utc_offset_hours is None) == (timezone_name is None):
        raise ValueError("Provide exactly one of utc_offset_hours or timezone_name.")

    local_datetime = datetime.combine(birth_date, birth_time)
    if timezone_name is not None:
        try:
            birth_zone = ZoneInfo(timezone_name)
        except ZoneInfoNotFoundError as error:
            raise ValueError(f"Unknown timezone: {timezone_name}") from error
        local_datetime = local_datetime.replace(tzinfo=birth_zone)
        if (
            local_datetime.astimezone(timezone.utc)
            .astimezone(birth_zone)
            .replace(tzinfo=None)
            != local_datetime.replace(tzinfo=None)
        ):
            raise ValueError(
                f"The local birth time does not exist in timezone {timezone_name} "
                "because of a daylight-saving transition."
            )
    else:
        if not -14.0 <= utc_offset_hours <= 14.0:
            raise ValueError("UTC offset must be between -14 and 14 hours.")
        local_datetime = local_datetime.replace(
            tzinfo=timezone(timedelta(hours=utc_offset_hours))
        )

    jd = julian_day(local_datetime)
    centuries = julian_centuries(jd)
    delta_t = _delta_t_seconds(jd)
    ayanamsha = lahiri_ayanamsha(jd)
    delta_psi, delta_epsilon = nutation(jd)
    true_ayanamsha = ayanamsha + delta_psi
    tropical, sidereal = planetary_longitudes(jd)
    speeds, retrograde = planetary_speeds_and_retrograde(jd)
    ascendant, midheaven, obliquity = _angles(
        jd, latitude, longitude, true_ayanamsha
    )
    ascendant_sign = int(floor(ascendant / 30.0)) + 1
    houses = {}
    for planet, planet_longitude in sidereal.items():
        planet_sign = int(floor(planet_longitude / 30.0)) + 1
        houses[planet] = (planet_sign - ascendant_sign) % 12 + 1

    house_cusps = [
        _normalize((ascendant_sign - 1) * 30.0 + (house - 1) * 30.0)
        for house in range(1, 13)
    ]
    lunar_elongation = _normalize(
        sidereal["Moon"] - sidereal["Sun"]
    )
    nakshatra_span = 360.0 / 27.0
    solar_times = compute_local_sunrise_sunset(
        local_datetime,
        latitude,
        longitude,
        tzinfo=local_datetime.tzinfo,
    )
    panchang = {
        "weekday": solar_times["vedic_weekday"],
        "tithi": int(floor(lunar_elongation / 12.0)) + 1,
        "paksha": "Shukla" if lunar_elongation < 180.0 else "Krishna",
        "nakshatra": int(floor(sidereal["Moon"] / nakshatra_span)) + 1,
        "nakshatra_pada": int(
            floor((sidereal["Moon"] % nakshatra_span) / (nakshatra_span / 4.0))
        )
        + 1,
        "yoga": int(
            floor(_normalize(sidereal["Sun"] + sidereal["Moon"]) / nakshatra_span)
        )
        + 1,
        "karana": int(floor(lunar_elongation / 6.0)) + 1,
    }
    return {
        "julian_day": jd,
        "julian_centuries": centuries,
        "delta_t_seconds": delta_t,
        "ayanamsha": ayanamsha,
        "true_ayanamsha": true_ayanamsha,
        "nutation_longitude": delta_psi,
        "nutation_obliquity": delta_epsilon,
        "tropical_longitudes": tropical,
        "sidereal_longitudes": sidereal,
        "speeds": speeds,
        "retrograde": retrograde,
        "houses": houses,
        "ascendant": ascendant,
        "ascendant_sign": ascendant_sign,
        "midheaven": midheaven,
        "obliquity": degrees(obliquity),
        "panchang": panchang,
        "sunrise_utc": solar_times["calendar_sunrise_utc"].isoformat() if solar_times["calendar_sunrise_utc"] else None,
        "sunset_utc": solar_times["calendar_sunset_utc"].isoformat() if solar_times["calendar_sunset_utc"] else None,
        "sunrise_local": solar_times["calendar_sunrise_local"].isoformat() if solar_times["calendar_sunrise_local"] else None,
        "sunset_local": solar_times["calendar_sunset_local"].isoformat() if solar_times["calendar_sunset_local"] else None,
        "vaar_basis": solar_times["vaar_basis"],
        "timezone_name": timezone_name,
        "utc_offset_hours": local_datetime.utcoffset().total_seconds() / 3600.0,
        "birth_datetime_utc": local_datetime.astimezone(timezone.utc).isoformat(),
        "house_cusps": house_cusps,
    }
