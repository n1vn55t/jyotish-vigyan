# 2. Architecture and modules

## Stack
Three technologies, each with one job (decision of 2026-11-29):

| Tier | Technology | Owns | Must not |
|---|---|---|---|
| Customer-facing | **React** (Vite), bilingual hi/en | Kundli UI, forms, charts, chat shell | Contain astrology logic or invent text; it renders API output only |
| Basic services | **Node.js** | Public HTTP entry point (gateway), request validation of shape, auth and sessions, saved profiles, city search, rate limiting, serving the React build, calling the Python service | Compute any astrological value, hold rule data, or fall back to its own calculation when Python fails (it returns the Python error) |
| Compute | **Python 3.12**, FastAPI, `pyswisseph` | Every calculation and rule: `core/`, `systems/*`, `rules/*.yaml`, evidence envelope, CI policy checks | Handle users, sessions or storage |

```
Browser (React)  ->  Node.js gateway  ->  Python compute service (FastAPI, internal only)
                      auth, profiles,       /chart /kp /lal-kitab /ask /timing
                      city search           (the `api/` layer below)
```
- The Python service is not exposed to the internet. Only Node calls it.
- Node passes the input contract (below) through unchanged after a shape check. It adds the caller's identity for saved profiles, never astrological fields. `judgment_place` and `query_time` come from the browser and are forwarded as given.
- The API contract between Node and Python is the `api/` module (M17) and is covered by contract tests. Node has no copy of the rules, so a rule change needs no Node release.
- Rule data lives in `v2/rules/*.yaml`, read by Python only.
- Licensing: only the Python service links Swiss Ephemeris, so AGPL scope (see Licensing note) is the Python service and what it is combined with.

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
| M3 | `parashari.chart` | M1, M2 | D1, nakshatra and pada, and the divisional charts in scope (D1, D2, D3, D4, D7, D9, D10, D12, D16, D20, D24; decision D16) | Positions agree with M1; varga formulas unit-tested |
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
| M17 | `api` (Python, FastAPI, internal) | all | `/chart`, `/kp`, `/lal-kitab`, `/ask`, `/timing` | Contract tests and `01` CI checks |
| M17b | `gateway` (Node.js) | M17 | Public entry point, auth, saved profiles, city search, rate limiting, proxy to M17 | Proxy returns Python errors unchanged; contract test against M17; no astrological field produced in Node |
| M18 | `frontend` (React) | M17b | Kundli UI, chat, bilingual | Renders API output only |

Matching, doshas (Kaalsarp, Manglik, Sade Sati), horary (1–249), muhurta (Choghadiya) and an LLM narrator come after M18; each needs its own spec first. Which v1 file feeds which module is in `09-v1-audit.md` §5. A module whose v1 source is not yet audited (KP, gochar, Lal Kitab, ask) is audited before it is built. An LLM, if used, may only rephrase API evidence and must never add claims.

## Input contract (all endpoints)
```json
{"birth": {"date": "1990-01-15", "time": "10:30:00", "tz": "Asia/Kolkata",
           "lat": 25.4358, "lon": 81.8463},
 "query_time": "2026-11-28T10:00:00+05:30",
 "judgment_place": {"lat": 28.6139, "lon": 77.2090, "tz": "Asia/Kolkata"},
 "options": {"ayanamsha_kp": "KRISHNAMURTI", "node": "mean", "rp_profile": "ksk5"}}
```
`judgment_place` (lat, lon and an IANA `tz`) is required for Ruling Planets and timing (`04` §4.5). The `tz` is needed because the Hindu weekday runs sunrise to sunrise and is named by the civil date at that place. The frontend gets it from browser geolocation or a city search. `tz` is an IANA name. Historical offsets come from the tz database, never from a fixed +5:30. Every option has a default from `06-open-decisions.md`.

## Licensing note
Swiss Ephemeris is dual-licensed: AGPL, or a paid Swiss Ephemeris Professional License. A closed-source commercial web app needs the professional license, or the app's source must be published under AGPL. This has to be decided before launch.
