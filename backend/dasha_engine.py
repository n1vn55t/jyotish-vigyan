"""Pure-Python Vimshottari Dasha timelines using a 365.25-day year."""

from datetime import date, datetime, time, timedelta, timezone
from math import floor
from typing import Any

DASHA_YEAR_DAYS = 365.25
NAKSHATRA_SPAN = 360.0 / 27.0
NAKSHATRA_LORDS = (
    "Ketu",
    "Venus",
    "Sun",
    "Moon",
    "Mars",
    "Rahu",
    "Jupiter",
    "Saturn",
    "Mercury",
)
MAHADASHA_YEARS = {
    "Ketu": 7,
    "Venus": 20,
    "Sun": 6,
    "Moon": 10,
    "Mars": 7,
    "Rahu": 18,
    "Jupiter": 16,
    "Saturn": 19,
    "Mercury": 17,
}
PLANET_NAMES_HI = {
    "Ketu": "केतु",
    "Venus": "शुक्र",
    "Sun": "सूर्य",
    "Moon": "चंद्र",
    "Mars": "मंगल",
    "Rahu": "राहु",
    "Jupiter": "गुरु",
    "Saturn": "शनि",
    "Mercury": "बुध",
}
NAKSHATRA_NAMES = (
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
    "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni",
    "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha",
    "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana",
    "Dhanishta", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada",
    "Revati",
)


def _iso(value: datetime) -> str:
    return value.isoformat(timespec="microseconds").replace("+00:00", "Z")


def _clipped(value: datetime, birth_datetime: datetime) -> datetime:
    return max(value, birth_datetime)


def _period(
    lord: str,
    start: datetime,
    duration_years: float,
    birth_datetime: datetime,
    *,
    children: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    end = start + timedelta(days=duration_years * DASHA_YEAR_DAYS)
    clipped_start = _clipped(start, birth_datetime)
    result = {
        "lord": lord,
        "start_datetime": _iso(clipped_start),
        "end_datetime": _iso(end),
        "unclipped_start_datetime": _iso(start),
        "unclipped_end_datetime": _iso(end),
        "start_date": clipped_start.date().isoformat(),
        "end_date": end.date().isoformat(),
        "duration_years": duration_years,
        "duration_days": duration_years * DASHA_YEAR_DAYS,
    }
    if children is not None:
        result["antardashas"] = children
    return result


def _subperiods(
    parent_lord: str,
    start: datetime,
    duration_years: float,
    birth_datetime: datetime,
    *,
    include_pratyantardashas: bool = False,
) -> list[dict[str, Any]]:
    first_index = NAKSHATRA_LORDS.index(parent_lord)
    result = []
    elapsed_years = 0.0
    for offset in range(len(NAKSHATRA_LORDS)):
        child_lord = NAKSHATRA_LORDS[(first_index + offset) % 9]
        child_years = duration_years * MAHADASHA_YEARS[child_lord] / 120.0
        child_start = start + timedelta(days=elapsed_years * DASHA_YEAR_DAYS)
        pratyantardashas = None
        if include_pratyantardashas:
            pratyantardashas = _subperiods(
                child_lord,
                child_start,
                child_years,
                birth_datetime,
            )
        result.append(_period(
            child_lord,
            child_start,
            child_years,
            birth_datetime,
            children=pratyantardashas,
        ))
        elapsed_years += child_years
    return result


def _sukshma_periods(
    parent_lord: str,
    start: datetime,
    duration_years: float,
) -> list[dict[str, Any]]:
    first_index = NAKSHATRA_LORDS.index(parent_lord)
    periods = []
    elapsed_years = 0.0
    for offset in range(len(NAKSHATRA_LORDS)):
        lord = NAKSHATRA_LORDS[(first_index + offset) % len(NAKSHATRA_LORDS)]
        years = duration_years * MAHADASHA_YEARS[lord] / 120.0
        period_start = start + timedelta(days=elapsed_years * DASHA_YEAR_DAYS)
        period_end = period_start + timedelta(days=years * DASHA_YEAR_DAYS)
        periods.append({
            "lord": lord,
            "start_datetime": _iso(period_start),
            "end_datetime": _iso(period_end),
            "start_date": period_start.date().isoformat(),
            "end_date": period_end.date().isoformat(),
            "duration_years": years,
            "duration_days": years * DASHA_YEAR_DAYS,
        })
        elapsed_years += years
    return periods


def _find_active(
    periods: list[dict[str, Any]], instant: datetime
) -> dict[str, Any] | None:
    for item in periods:
        start = datetime.fromisoformat(
            item["unclipped_start_datetime"].replace("Z", "+00:00")
        )
        end = datetime.fromisoformat(
            item["unclipped_end_datetime"].replace("Z", "+00:00")
        )
        if start <= instant < end:
            return item
    return None


def _active_period_view(item: dict[str, Any], instant: datetime) -> dict[str, Any]:
    start = datetime.fromisoformat(item["unclipped_start_datetime"].replace("Z", "+00:00"))
    end = datetime.fromisoformat(item["unclipped_end_datetime"].replace("Z", "+00:00"))
    elapsed = (instant - start).total_seconds()
    duration = (end - start).total_seconds()
    return {
        key: item[key]
        for key in (
            "lord",
            "start_datetime",
            "end_datetime",
            "start_date",
            "end_date",
            "duration_years",
            "duration_days",
        )
    } | {
        "progress": min(1.0, max(0.0, elapsed / duration)) if duration else 0.0,
    }


def build_cycle_lifecycle(
    timeline: dict[str, Any],
    planet_analysis: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Describe the active Dasha pair and the next matching pair, if any."""
    active = timeline["active_period"]
    maha = active["mahadasha"]
    antar = active["antardasha"]
    target = date.fromisoformat(timeline["target_date"])
    horizon = datetime.combine(target + timedelta(days=365.25 * 5), time.min, timezone.utc)
    pair = (maha["lord"], antar["lord"])
    next_match = None
    for period in timeline["mahadashas"]:
        for subperiod in period["antardashas"]:
            start = datetime.fromisoformat(subperiod["unclipped_start_datetime"].replace("Z", "+00:00"))
            if (
                (period["lord"], subperiod["lord"]) == pair
                and start > datetime.combine(target, time.min, timezone.utc)
                and start <= horizon
            ):
                next_match = subperiod
                break
        if next_match:
            break

    states = {
        planet_analysis[lord]["status"]
        for lord in pair
        if lord in planet_analysis
    }
    if "MANDA" in states:
        intensity = ("HIGH_CONFLICT", "High struggle", "उच्च संघर्ष")
    elif "SLEEPING" in states:
        intensity = ("MODERATE_PRESSURE", "Moderate pressure", "मध्यम दबाव")
    else:
        intensity = ("FAVORABLE_FLOW", "Favorable flow", "अनुकूल प्रवाह")

    start_date = max(maha["start_date"], antar["start_date"])
    end_date = min(maha["end_date"], antar["end_date"])
    recurrence = {
        "found": bool(next_match),
        "start_date": next_match["start_date"] if next_match else None,
        "end_date": next_match["end_date"] if next_match else None,
        "label": {
            "en": (
                f"Yes — active again {next_match['start_date']} to {next_match['end_date']}"
                if next_match else "No — no matching Dasha pair in the next five years"
            ),
            "hi": (
                f"हाँ — {next_match['start_date']} से {next_match['end_date']} तक फिर सक्रिय"
                if next_match else "नहीं — अगले पाँच वर्षों में यही दशा-जोड़ी फिर सक्रिय नहीं होगी"
            ),
        },
    }
    return {
        "past_trigger_date": {
            "date": start_date,
            "label": {
                "en": f"Active since {start_date}",
                "hi": f"{start_date} से सक्रिय",
            },
            "duration": "LONG_TERM" if (date.fromisoformat(end_date) - date.fromisoformat(start_date)).days > 365 else "TEMPORARY",
            "duration_label": {
                "en": "Long-term" if (date.fromisoformat(end_date) - date.fromisoformat(start_date)).days > 365 else "Temporary",
                "hi": "दीर्घकालिक" if (date.fromisoformat(end_date) - date.fromisoformat(start_date)).days > 365 else "अस्थायी",
            },
        },
        "current_intensity": {
            "code": intensity[0],
            "label": {"en": intensity[1], "hi": intensity[2]},
            "governing_planets": {
                "en": ", ".join(pair),
                "hi": " और ".join(PLANET_NAMES_HI[lord] for lord in pair),
            },
        },
        "resolution_date": {
            "date": end_date,
            "label": {"en": f"Current Antardasha ends {end_date}", "hi": f"वर्तमान अंतरदशा {end_date} को समाप्त"},
        },
        "future_recurrence_5yr": recurrence,
    }


def build_vimshottari_timeline(
    moon_longitude: float,
    birth_datetime: datetime,
    target_date: date | None = None,
) -> dict[str, Any]:
    """Return one complete 120-year Dasha cycle and the selected active periods."""
    if not 0.0 <= moon_longitude < 360.0:
        raise ValueError("Sidereal Moon longitude must be in [0, 360).")
    if birth_datetime.tzinfo is None or birth_datetime.utcoffset() is None:
        raise ValueError("Birth datetime must include a timezone.")
    birth_utc = birth_datetime.astimezone(timezone.utc)
    target_date = target_date or date.today()
    if target_date < birth_utc.date():
        raise ValueError("Target date cannot be before the birth date.")
    target_instant = datetime.combine(target_date, time.min, tzinfo=timezone.utc)
    target_instant = max(target_instant, birth_utc)

    nakshatra_index = min(26, floor(moon_longitude / NAKSHATRA_SPAN))
    elapsed_degrees = moon_longitude - nakshatra_index * NAKSHATRA_SPAN
    elapsed_fraction = elapsed_degrees / NAKSHATRA_SPAN
    remaining_fraction = 1.0 - elapsed_fraction
    birth_lord = NAKSHATRA_LORDS[nakshatra_index % 9]
    birth_balance_years = MAHADASHA_YEARS[birth_lord] * remaining_fraction
    elapsed_mahadasha_years = MAHADASHA_YEARS[birth_lord] - birth_balance_years
    first_start = birth_utc - timedelta(
        days=elapsed_mahadasha_years * DASHA_YEAR_DAYS
    )

    mahadashas = []
    elapsed_cycle_years = 0.0
    for offset in range(9):
        lord = NAKSHATRA_LORDS[(nakshatra_index % 9 + offset) % 9]
        duration_years = float(MAHADASHA_YEARS[lord])
        start = first_start + timedelta(days=elapsed_cycle_years * DASHA_YEAR_DAYS)
        antardashas = _subperiods(
            lord,
            start,
            duration_years,
            birth_utc,
        )
        entry = _period(
            lord,
            start,
            duration_years,
            birth_utc,
            children=antardashas,
        )
        entry["is_birth_mahadasha"] = offset == 0
        mahadashas.append(entry)
        elapsed_cycle_years += duration_years

    active_mahadasha = _find_active(mahadashas, target_instant)
    active_antardasha = (
        _find_active(active_mahadasha["antardashas"], target_instant)
        if active_mahadasha else None
    )
    if not active_antardasha:
        raise ValueError("Target date falls outside the generated 120-year Vimshottari cycle.")
    active_antardasha["pratyantardashas"] = _subperiods(
        active_antardasha["lord"],
        datetime.fromisoformat(
            active_antardasha["unclipped_start_datetime"].replace("Z", "+00:00")
        ),
        active_antardasha["duration_years"],
        birth_utc,
    )
    active_pratyantardasha = _find_active(
        active_antardasha["pratyantardashas"],
        target_instant,
    )
    if not active_pratyantardasha:
        raise ValueError("Unable to resolve the active Pratyantardasha.")
    active_praty_start = datetime.fromisoformat(
        active_pratyantardasha["unclipped_start_datetime"].replace("Z", "+00:00")
    )
    active_pratyantardasha["sukshma_dashas"] = _sukshma_periods(
        active_pratyantardasha["lord"],
        active_praty_start,
        active_pratyantardasha["duration_years"],
    )
    active_sukshma = _find_active(
        [
            {
                **period,
                "unclipped_start_datetime": period["start_datetime"],
                "unclipped_end_datetime": period["end_datetime"],
            }
            for period in active_pratyantardasha["sukshma_dashas"]
        ],
        target_instant,
    )
    if not active_sukshma:
        raise ValueError("Unable to resolve the active Sukshma Dasha.")

    return {
        "method": "Vimshottari; Nakshatra-based birth balance and proportionate subperiods.",
        "year_length_days": DASHA_YEAR_DAYS,
        "cycle_length_years": 120,
        "target_date": target_date.isoformat(),
        "target_instant_utc": _iso(target_instant),
        "birth_datetime_utc": _iso(birth_utc),
        "birth_moon_longitude": moon_longitude,
        "birth_nakshatra": {
            "index": nakshatra_index + 1,
            "name": NAKSHATRA_NAMES[nakshatra_index],
            "lord": birth_lord,
            "elapsed_degrees": elapsed_degrees,
            "elapsed_fraction": elapsed_fraction,
            "remaining_fraction": remaining_fraction,
            "balance_years": birth_balance_years,
            "balance_days": birth_balance_years * DASHA_YEAR_DAYS,
        },
        "mahadashas": mahadashas,
        "active_period": {
            "mahadasha": _active_period_view(active_mahadasha, target_instant),
            "antardasha": _active_period_view(active_antardasha, target_instant),
            "pratyantardasha": _active_period_view(active_pratyantardasha, target_instant),
            "sukshma_dasha": {
                "lord": active_sukshma["lord"],
                "start_datetime": active_sukshma["start_datetime"],
                "end_datetime": active_sukshma["end_datetime"],
                "start_date": active_sukshma["start_date"],
                "end_date": active_sukshma["end_date"],
                "duration_years": active_sukshma["duration_years"],
                "duration_days": active_sukshma["duration_days"],
            },
        },
        "metadata": {
            "year_convention": "One Vimshottari year is exactly 365.25 days.",
            "subperiod_formula": "child_years = parent_years * child_lord_years / 120",
            "sukshma_formula": "sukshma_years = pratyantardasha_years * sukshma_lord_years / 120",
            "ruleset_version": "vimshottari-timeline-v1.1",
        },
    }
