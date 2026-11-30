# Jyotish Vigyan v2: build docs

Branch: `rebuild/modular`. The app is rebuilt module by module. Each module is specified here first. A module is built only when its spec exists and its open decisions are closed.

## What we are building
A web app that produces a **full kundli** for any person, computed entirely from their birth data (date, time, place). It combines three rule systems:

| System | Used for |
|---|---|
| Parashari core | Birth chart (D1), divisional charts, panchang, Vimshottari dasha, Chandra gochar |
| Krishnamurti Paddhati (KP) | Placidus cusps, sign-star-sub lords, significators, cuspal sub lord promise, **Ruling Planets**, **Moon transit timing** |
| Lal Kitab | Teva (fixed-house chart), pakka ghar, aspects, sleeping planets and houses, rin, masnui planets, varshphal, remedies |

## Documents
| # | File | What it covers |
|---|---|---|
| 1 | [01-data-policy.md](01-data-policy.md) | The "no static or dummy predictions" rule, stated as testable requirements |
| 2 | [02-architecture.md](02-architecture.md) | Modules, dependency order, input/output contracts, build sequence |
| 3 | [03-astronomy-core.md](03-astronomy-core.md) | Ephemeris, ayanamsha, houses, time, sunrise |
| 4 | [04-kp-system.md](04-kp-system.md) | KP rules: sub table, significators, CSL promise, Ruling Planets, Moon transit, timing |
| 5 | [05-lal-kitab.md](05-lal-kitab.md) | Lal Kitab rules and the data each rule needs |
| 6 | [06-open-decisions.md](06-open-decisions.md) | Points where sources disagree. The project astrologer must decide these before the module is built |
| 7 | [07-v1-gaps.md](07-v1-gaps.md) | What the old code got wrong and should not be copied |
| 8 | [08-rule-review.md](08-rule-review.md) | Problems found in the rules and how each was resolved |
| 9 | [09-v1-audit.md](09-v1-audit.md) | File-by-file audit of v1 against these docs: what to retire, refactor or defer; live v1 bugs; migration roadmap |
| 10 | [10-product-modes.md](10-product-modes.md) | Two user types (Simple chat, Advanced tabs), name input, rule-based chat, KP-Nadi, provisional remedies |
| 11 | [11-gap-plan.md](11-gap-plan.md) | Gaps after the first demo build and how to close each (Phase 1 built; Phases 2-4 wait on the astrologer, the book, printouts and hosting decisions): Simple-mode plain answers, follow-ups, uncovered topics, book-dependent remedies, accuracy checks, hosting |
| 12 | [12-prediction-research.md](12-prediction-research.md) | Research for the Prediction tab: KP period reading and exact-date method, past/present/future, 108 Lal Kitab house remedies (cross-checked), Lal Kitab planet ages and 35-year cycle, build plan P0–P4 |
| 13 | [13-deploy.md](13-deploy.md) | Deploying the frontend on Vercel and the backend on Render: the environment variables, the order of steps, and what to expect |
| 14 | [sources.md](sources.md) | Every source used, and how reliable it is |

## How to read the rule docs
Every rule is tagged with how well it is supported:
- **[Agreed]**: all sources consulted state the same rule.
- **[Majority]**: most sources agree; dissent is noted.
- **[Conflict]**: sources disagree. The rule goes to `06-open-decisions.md` and is built as a config option, never hardcoded.
- **[Missing]**: no reliable source was found. The module is blocked until one is provided.

The research behind these docs used practitioner sites, KP study material and the Swiss Ephemeris documentation. No primary text was available online for the Lal Kitab 1952 edition or the KP Readers. Those books are the final authority, and anything marked Conflict or Missing should be checked against them.

## Stack
React (customer-facing UI), Node.js (gateway, auth, profiles, basic services), Python (all computation). See `02-architecture.md`.

## Build status
Code lives in `v2/` (the v1 app in `backend/` and `frontend/` is kept for reference only). Run tests from the repo root: `backend/.venv/bin/python -m unittest discover -s v2/tests -t .`

| Module | Status | Notes |
|---|---|---|
| M0 `core.time` | **Done** | 13 tests. Sunrise and sunset agree with an independent solver to within 5 s for 5 cities (acceptance was 1 min). Uses the Moshier ephemeris until `.se1` files are bundled |
| M1 `core.ephemeris` | **Done** | 8 tests. 9 grahas, Lahiri / KP ayanamshas, mean or true node. Planets within 0.5″ of JPL Horizons on 5 dates, Moon 1.42″ with Moshier (spec 1″, open until `.se1` bundled). D1 and D13 still Open, so defaults are used |
| M2 `core.houses` | **Done** | 8 tests. Whole-sign and Placidus (KP ayanamsha applied to cusps). Cusps within 0.31′ of an independent semi-arc solver on 5 charts (spec 1′). Polar latitudes raise `PlacidusUndefinedError` |
| M3 `parashari.chart` | **Done** | 15 tests. D1 with sign, nakshatra, pada, whole-sign house; 11 vargas from `rules/vargas.yaml`. Tests use hand-derived expectations, boundary checks and agreement with M1. Fixed a float bug that put 120.0° in the wrong nakshatra. Varga rules unverified against the book (D16) |
| M4 `parashari.panchang` | **Done** | 7 tests. Tithi, vara, nakshatra, yoga, karana with end times found by bisection (boundary verified to 2 s). Tithi, yoga and nakshatra agree with JPL Horizons Sun/Moon on 5 dates. **No published-panchang comparison yet** (D2), so the acceptance gate is only partly met |
| M5 `parashari.vimshottari` | **Done** | 13 tests. 5 levels (MD to Prana) with exact boundaries from fractional arithmetic; children tile parents with no gap; `active()` takes an exact instant. Balance checked by hand arithmetic only; **no reference-software comparison yet**, which the acceptance gate asks for. D17 (year length) open |
| M6 `kp.coordinates` | **Done** | 12 tests. Table derived in code with exact fractions: 249 rows, 6 straddling subs, spans sum to exactly 360°. Sub spans checked against hand arithmetic. Cross-checked once against v1's `get_kp_coordinate` on 200,000 random longitudes: 0 differences (the v1 function is correct; the rest of `kp_engine.py` is still unaudited) |
| M7 `kp.significators` | **Done** | 11 tests on a hand-worked chart (star table, 4 planet levels, A–E house levels, node agency, self-strength). Pure function of longitudes and cusps. Sub-lord mode (D7) raises an explicit error. Not yet compared against the astrologer's hand-worked charts (the acceptance gate); D6 stays open |
| M8 `kp.promise` | **Done** | 10 tests. House groups in `rules/kp_house_groups.yaml` (each row with source, support and `approved`); negating houses computed and equal to the hand table for all 9 events; each event has positive, negative, mixed and not-promised tests; mixed policy (D8) is an option. The 6 single-source events raise `NotApprovedError` until the astrologer approves them (D9). Disease is `health_caution`, never a promise |
| M9 `kp.ruling_planets` | **Done** | 8 tests. Three hand-worked moments (ksk5, ext7 with merged roles, retrograde rules), node agency, rejection (`star`, `star_or_sub`, `off`) with nodes excluded; missing place raises. Hand work caught that the Moon's sub lord can reject it. Not compared with the astrologer's hand-worked moments; D4, D5, D6 open |
| M10 `kp.timing` | **Done** | 16 tests. Fruitful significators = event significators ∩ RPs; DBA windows need all three lords fruitful and keep the dasha boundaries; cascade DBA → Sun → Moon → optional Lagna, each boundary bisected to 1 s, stops without guessing and reports `narrowed_to`. Takes the dasha timeline as plain data so `kp` imports nothing from `parashari`; the API layer composes them. Retro deprioritisation (D12) and Jupiter step (D10) are not built and raise or are absent. Not compared with an astrologer's worked timing |
| M11 `parashari.gochar` | **Done** | 14 tests. Chandra gochar from the natal Moon (Lahiri, whole sign): favourable houses, all six vedha pairs, Mercury exempt, nodes can cause vedha, Chandrashtama with exact ingress and egress (1 s). Krishna-paksha softening (D11) raises an explicit error. Built from `04` §4.7 without auditing v1 `gochar_engine.py`; sources are C-rated. Slow-planet transits beyond the Moon-from-Moon table are not built |
| M12 `lal_kitab.teva` | **Done** | 8 tests. House from ascendant (Lahiri, whole sign), Kaal Purush sign and lord, pakka ghar (Paramarsh table, v1's Mercury = 1 rejected), exalted/debilitated houses; Rahu and Ketu have none (L3). Reads `core` only. L1 still needs sign-off; v1 `lalKitabEngine/` not audited |
| M13 `lal_kitab.relations` | **Done** | 15 tests. One-way aspects from Agreed rows only (Conflict rows behind a flag), sleeping planets and houses with a stated reason, masnui pairs pairwise with no chaining. Tests pin the documented consequence that planets in 7, 9–12 sleep unless in a pakka ghar, and that v1's extra aspects are absent. L4, L5, L11 open |
| M14 `lal_kitab.rin` | **Done** | 10 tests. The 9 rins from `rules/lk_rin.yaml`; one positive and one negative test per rin, each firing rin lists its trigger planets and houses and a `rule_id`; marked `remedy_kind: family`. Replaces v1's 6 home-made rins. L6 sign-off pending; 4 rows rest on one source |
| M15 `lal_kitab.varshphal` | **Blocked** | Needs the 120-year table (L10). Not started, no placeholder |
| M16 `lal_kitab.remedies` | **Done (provisional, L12)** | 7 debilitated-planet remedies and 9 rin family acts from `rules/lk_remedies.yaml` (web-sourced, each with its URL, labelled provisional). Daytime window at the current place, 43 days, one at a time. **Per-house, sleeping-planet and Rahu/Ketu remedies still need the book** (`11` G8–G10); order is L9 |
| M17 `api` (Python) | **Done** | FastAPI service `v2/api`. `/chart`, `/kp`, `/lal-kitab`, `/timing`, each in the evidence envelope. 10 contract and policy tests: determinism (all but `computed_at`), sensitivity, no orphan text (AST lint), no sample data, explicit 422 errors. `/ask` built (M17c below) |
| M17b `gateway` (Node) | **Done** | `gateway/`, Node built-ins only. Shape checks, city search (`node:sqlite` on the geonames DB), proxy to Python, static React build, per-IP rate limit. 6 tests with no ports opened. **Auth and saved profiles not built** (need a provider and storage decision) |
| M8b `kp.nadi` | **Done (D18)** | KP-Nadi script (P/NL/SL) and promise from the CSL's star and sub lord, shown beside KSK, no scores. Hit Theory not built |
| M17c `/ask` chat | **Done** | `v2/api/ask.py`, `rules/ask.yaml`, `10` and `11`. Rule-based, no AI. Topics: marriage, job, child birth, health, dasha, today's Moon, rin, remedies, kundli summary, panchang, help. Every answer has a plain `summary` and technical `details`; KSK leads and a line appears when KSK and Nadi differ (D19); follow-ups via `context_topics`; money, property, travel, education, court, business and matching are named as not covered. Not-yet-covered topics need the astrologer (`11` Phase 2) |
| M16b `lal_kitab.house_remedies` | **Done (provisional, L12)** | 108 planet-in-house placements in `rules/lk_house_<Planet>.yaml` (AstroSage, cross-checked on hindupad for 7 placements: 3 agree, 4 partly, none disagree). Each remedy has its own `kind`, `when` and `days`; 5 placements flagged where the source contradicts itself; harmful, bodily and discriminatory items omitted. Planet years of life in `rules/lk_ages.yaml`. 10 tests |
| M17d `/predict` | **Done** | `v2/api/predict.py`: all ten served areas; past, present and future bhukti periods with what each activates or works against (from houses its lords signify, only for matters the chart promises), antara-level stretches, KP timing windows (Sun, Moon cascade) per promised event, Lal Kitab special years, age cautions and the remedies of the planets that work against a coming period (D20). 13 tests. Not built: 35-year cycle (L13), varshphal (L10) |
| M18 `web` (React) | **Done** | `web/`. Birth form with name, city search and current place (saved in this browser only, with a Forget button); a short form that collapses into a summary bar, then two tabs. **Prediction**: a banner for the present period, a grid of ten life areas (marriage, job, money, children, property, foreign travel, higher education, school, court case, health), each with a status chip and likely months; tapping one opens four steps (what the chart says, when with a "narrow down the days" button, whether the past matches, what you can do with Lal Kitab remedies), then the chat. **Full Kundli**: the sub-tabs below: Kundli (D1 chart, planets, panchang, running dasha, Chandra gochar), Divisional, KP (promise with evidence, RPs, cusps), Lal Kitab (teva, sleeping, masnui, rins, blocked sections), Timing. All text from `src/labels.js` keyed by API codes; hi/en. Every tab was server-rendered against real API output with no missing fields |

## Look and feel
One stylesheet (`web/src/index.css`) holds the design system: midnight-indigo and saffron-gold on warm parchment, a spacing scale, per-area accent colours and a dark mode that follows the device. Components use its colour tokens only, so there are no hard-coded colours in the screens. Planet colours for the period tags live in `web/src/ui.jsx`.

## Run locally
Web tests (`cd web && npm test`) render every screen in both languages against real API output saved in `web/test-fixtures`; regenerate them with `backend/.venv/bin/python web/scripts/fixtures.py` after an API change.

```
backend/.venv/bin/python -m uvicorn v2.api.app:app --host 127.0.0.1 --port 8001   # compute, internal
(cd web && npm install && npx vite build)                                          # React build
node gateway/server.js                                                             # http://localhost:3000
```
Tests: `backend/.venv/bin/python -m unittest discover -s v2/tests -t .`, `(cd gateway && node --test)`, `(cd web && node --test)`. Order and v1 sources in `09-v1-audit.md` §5. KP, gochar and Lal Kitab modules need their v1 audit first |
