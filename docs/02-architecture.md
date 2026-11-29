# 2. Architecture and modules

## Stack
- **Backend:** Python 3.12, FastAPI, `pyswisseph`. Every calculation lives here.
- **Frontend:** React and Vite, bilingual (hi/en). It renders only what the API returns and contains no astrology logic.
- **Rule data:** `backend/rules/*.yaml`, versioned and with sources (see `01-data-policy.md`).

## Layering
Layers only depend downward.

```
api/                      HTTP, validation, response shaping
  ↑
systems/kp/  systems/lal_kitab/  systems/parashari/    rule engines
  ↑
core/                     ephemeris, ayanamsha, houses, time, sunrise
  ↑
rules/*.yaml              classical rule data (no code)
```
No module in `systems/` imports another system. When a feature needs both systems, the composition happens in `api/`.

## Modules and build order
Each module ships with its tests and a rule file before the next one starts.

| # | Module | Depends on | Output (contract) | Acceptance |
|---|---|---|---|---|
| M0 | `core.time` | none | UTC instant, local sunrise and sunset, Hindu weekday (sunrise to sunrise) | Sunrise matches a reference within 1 minute for 5 cities |
| M1 | `core.ephemeris` | M0 | Tropical and sidereal longitude, latitude and speed for 9 grahas; retrograde flag; true or mean node (config) | Within 1 arcsec of JPL Horizons (see `03`) |
| M2 | `core.houses` | M1 | Whole-sign houses (Parashari, Lal Kitab) and Placidus cusps (KP) | Cusps match a reference within 1 arcmin; error above the Placidus latitude limit |
| M3 | `parashari.chart` | M1, M2 | D1, nakshatra and pada, the divisional charts in scope | Positions agree with M1; varga formulas unit-tested |
| M4 | `parashari.panchang` | M0, M1 | Tithi, vara, nakshatra, yoga, karana at the query time | 3 reference dates |
| M5 | `parashari.vimshottari` | M1 | MD, AD, PD, SD and PrD with start and end instants | Balance at birth correct to the minute vs reference |
| M6 | `kp.coordinates` | M1, M2 | Sign, star, sub and sub-sub lord for any longitude; the 249-row table **derived in code**, not hardcoded | Table has exactly 249 rows; boundaries sum to 360° |
| M7 | `kp.significators` | M6 | 4-level significators per house and per planet, node agency, self-strength | Hand-worked charts from the astrologer |
| M8 | `kp.promise` | M7, rules | Cuspal sub lord (CSL) verdict per event (promised / denied / mixed) with evidence | Each house-group rule has a positive and a negative test |
| M9 | `kp.ruling_planets` | M0, M1, M2, M6 | RPs at any instant and place, with roles, order, node and retrograde handling | 3 hand-worked moments |
| M10 | `kp.timing` | M5, M7–M9 | DBA windows for an event, then a transit fine-tune (Sun, **Moon**, Lagna) | Window boundaries equal dasha boundaries; Moon ingress times within 1 minute |
| M11 | `parashari.gochar` | M1 | Transits incl. **Chandra gochar** from natal Moon, with vedha and Chandrashtama | Rule tests per house |
| M12 | `lal_kitab.teva` | M3 | Fixed-house chart, pakka ghar, exalted and debilitated status | Mapping tests |
| M13 | `lal_kitab.relations` | M12, rules | Aspects, sleeping planets and houses, masnui planets | Rule tests |
| M14 | `lal_kitab.rin` | M12, rules | Debts present, with the triggering planets and houses | One test per rin |
| M15 | `lal_kitab.varshphal` | M12, **120-year table** | Annual chart for running year 1–120 | **Blocked** until the table is digitised from source (see `05`) |
| M16 | `lal_kitab.remedies` | M12–M15 | Remedies tied to the condition that fired, with timing rules | Every remedy references a rule_id |
| M17 | `api` | all | `/chart`, `/kp`, `/lal-kitab`, `/ask`, `/timing` | Contract tests and `01` CI checks |
| M18 | `frontend` | M17 | Kundli UI, chat, bilingual | Renders API output only |

Matching, doshas (Kaalsarp, Manglik, Sade Sati), horary (1–249), muhurta (Choghadiya) and an LLM narrator come after M18; each needs its own spec first. Which v1 file feeds which module is in `09-v1-audit.md` §5. A module whose v1 source is not yet audited (KP, gochar, Lal Kitab, ask) is audited before it is built. An LLM, if used, may only rephrase API evidence and must never add claims.

## Input contract (all endpoints)
```json
{"birth": {"date": "1990-01-15", "time": "10:30:00", "tz": "Asia/Kolkata",
           "lat": 25.4358, "lon": 81.8463},
 "query_time": "2026-11-28T10:00:00+05:30",
 "judgment_place": {"lat": 28.6139, "lon": 77.2090},
 "options": {"ayanamsha_kp": "KRISHNAMURTI", "node": "mean", "rp_profile": "ksk5"}}
```
`judgment_place` is required for Ruling Planets and timing (`04` §4.5). The frontend gets it from browser geolocation or a city search. `tz` is an IANA name. Historical offsets come from the tz database, never from a fixed +5:30. Every option has a default from `06-open-decisions.md`.

## Licensing note
Swiss Ephemeris is dual-licensed: AGPL, or a paid Swiss Ephemeris Professional License. A closed-source commercial web app needs the professional license, or the app's source must be published under AGPL. This has to be decided before launch.
