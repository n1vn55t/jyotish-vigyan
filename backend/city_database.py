import sqlite3
import unicodedata
from pathlib import Path
from typing import Any


_DATABASE_PATH = Path(__file__).with_name("data") / "geonames.sqlite3"


def _normalize(value: str) -> str:
    return unicodedata.normalize("NFKC", value).casefold().strip()


def search_places(query: str, limit: int = 8) -> list[dict[str, Any]]:
    normalized_query = _normalize(query)
    if len(normalized_query) < 2:
        return []

    with sqlite3.connect(_DATABASE_PATH) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT name, state, district, country, latitude, longitude,
                   timezone_name, population, geonameid
            FROM places
            WHERE instr(name_key, ?) > 0
               OR instr(ascii_key, ?) > 0
               OR instr(aliases_key, ?) > 0
               OR instr(state_key, ?) > 0
               OR instr(district_key, ?) > 0
               OR instr(country_key, ?) > 0
            ORDER BY
                CASE
                    WHEN name_key = ? OR ascii_key = ? THEN 0
                    WHEN name_key LIKE ? OR ascii_key LIKE ? THEN 1
                    ELSE 2
                END,
                population DESC,
                name
            LIMIT ?
            """,
            (
                normalized_query,
                normalized_query,
                normalized_query,
                normalized_query,
                normalized_query,
                normalized_query,
                normalized_query,
                normalized_query,
                f"{normalized_query}%",
                f"{normalized_query}%",
                limit,
            ),
        ).fetchall()

    places = []
    for row in rows:
        display_parts = []
        for value in (row["name"], row["district"], row["state"], row["country"]):
            if value and value not in display_parts:
                display_parts.append(value)
        places.append({
            "name": row["name"],
            "state": row["state"],
            "district": row["district"],
            "country": row["country"],
            "display_name": ", ".join(display_parts),
            "latitude": row["latitude"],
            "longitude": row["longitude"],
            "timezone_name": row["timezone_name"],
        })
    return places
