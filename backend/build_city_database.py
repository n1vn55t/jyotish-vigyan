import io
import sqlite3
import tempfile
import unicodedata
import urllib.request
import zipfile
from datetime import date
from pathlib import Path


_DOWNLOAD_BASE = "https://download.geonames.org/export/dump/"
_OUTPUT_PATH = Path(__file__).with_name("data") / "geonames.sqlite3"


def _download(filename: str) -> bytes:
    request = urllib.request.Request(
        f"{_DOWNLOAD_BASE}{filename}",
        headers={"User-Agent": "AstroProApp/1.0 (offline city database build)"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def _text_lines(filename: str) -> list[str]:
    return _download(filename).decode("utf-8").splitlines()


def _normalize(value: str) -> str:
    return unicodedata.normalize("NFKC", value).casefold().strip()


def _code_names(filename: str) -> dict[str, str]:
    names = {}
    for line in _text_lines(filename):
        fields = line.split("\t")
        if len(fields) >= 2:
            names[fields[0]] = fields[1]
    return names


def _country_names() -> dict[str, str]:
    names = {}
    for line in _text_lines("countryInfo.txt"):
        if not line or line.startswith("#"):
            continue
        fields = line.split("\t")
        if len(fields) > 4:
            names[fields[0]] = fields[4]
    return names


def _geoname_rows(filename: str):
    with zipfile.ZipFile(io.BytesIO(_download(filename))) as archive:
        data_file = next(
            name for name in archive.namelist() if name.lower().endswith(".txt")
        )
        with archive.open(data_file) as source:
            for raw_line in io.TextIOWrapper(source, encoding="utf-8"):
                fields = raw_line.rstrip("\r\n").split("\t")
                if len(fields) >= 19 and fields[6] == "P":
                    yield fields


def _place_values(fields, states, districts, countries):
    country_code = fields[8]
    admin1_code = fields[10]
    admin2_code = fields[11]
    state = states.get(f"{country_code}.{admin1_code}", "")
    district = districts.get(
        f"{country_code}.{admin1_code}.{admin2_code}",
        "",
    )
    aliases = fields[3].replace(",", " ")
    country = countries.get(country_code, country_code)
    return (
        int(fields[0]),
        fields[1],
        _normalize(fields[1]),
        fields[2],
        _normalize(fields[2]),
        _normalize(aliases),
        float(fields[4]),
        float(fields[5]),
        country_code,
        country,
        _normalize(country),
        admin1_code,
        state,
        _normalize(state),
        admin2_code,
        district,
        _normalize(district),
        int(fields[14] or 0),
        fields[17],
    )


def build_database() -> int:
    _OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    states = _code_names("admin1CodesASCII.txt")
    districts = _code_names("admin2Codes.txt")
    countries = _country_names()

    with tempfile.NamedTemporaryFile(
        prefix="geonames-",
        suffix=".sqlite3",
        dir=_OUTPUT_PATH.parent,
        delete=False,
    ) as temporary:
        temporary_path = Path(temporary.name)

    connection = sqlite3.connect(temporary_path)
    try:
        with connection:
            connection.execute(
                """
                CREATE TABLE places (
                    geonameid INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    name_key TEXT NOT NULL,
                    ascii_name TEXT NOT NULL,
                    ascii_key TEXT NOT NULL,
                    aliases_key TEXT NOT NULL,
                    latitude REAL NOT NULL,
                    longitude REAL NOT NULL,
                    country_code TEXT NOT NULL,
                    country TEXT NOT NULL,
                    country_key TEXT NOT NULL,
                    admin1_code TEXT NOT NULL,
                    state TEXT NOT NULL,
                    state_key TEXT NOT NULL,
                    admin2_code TEXT NOT NULL,
                    district TEXT NOT NULL,
                    district_key TEXT NOT NULL,
                    population INTEGER NOT NULL,
                    timezone_name TEXT NOT NULL
                )
                """
            )
            insert = """
                INSERT OR IGNORE INTO places VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
            """
            for filename in ("cities15000.zip", "IN.zip"):
                for fields in _geoname_rows(filename):
                    connection.execute(
                        insert,
                        _place_values(fields, states, districts, countries),
                    )

            connection.execute("CREATE INDEX places_name_key ON places(name_key)")
            connection.execute("CREATE INDEX places_ascii_key ON places(ascii_key)")
            connection.execute("CREATE INDEX places_country ON places(country_code)")
            connection.execute(
                "CREATE TABLE metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
            )
            connection.executemany(
                "INSERT INTO metadata VALUES (?, ?)",
                (
                    ("source", "GeoNames cities15000.zip and IN.zip"),
                    ("license", "Creative Commons Attribution 4.0"),
                    ("generated_on", date.today().isoformat()),
                ),
            )
            count = connection.execute("SELECT COUNT(*) FROM places").fetchone()[0]

        connection.close()
        temporary_path.replace(_OUTPUT_PATH)
    except Exception:
        connection.close()
        temporary_path.unlink(missing_ok=True)
        raise

    return count


if __name__ == "__main__":
    print(f"Built {build_database():,} offline places at {_OUTPUT_PATH}")
