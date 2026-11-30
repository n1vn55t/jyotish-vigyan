# 9. v1 code audit against the v2 specification

This is the requirement supplied on 2026-11-29: an audit of the v1 backend against docs `01`–`08`. It decides what happens to each v1 file and lists bugs in v1 that are live today. It extends `07-v1-gaps.md`, which lists the v1 patterns that must not be copied.

**Verification.** The claims below were checked against the v1 code on `main`. The three runtime bugs in §4 were reproduced by running `_calculate_birth_report` on three Delhi charts. Where the original report was out of date or overstated, the text was corrected; see §7.

**Scope.** Audited: `main.py`, `pure_ephemeris.py`, `dasha_engine.py`, `varga_engine.py`, `navamsha_engine.py`, `event_predictor.py`, `santana_engine.py`, `matching_engine.py`, `dosha_muhurta_engine.py`, `requirements.txt`.
**Not yet audited:** `kp_engine.py`, `kp_nadi_engine.py`, `lalKitabEngine/`, `lal_kitab_rules.json`, `lal_kitab_advanced_engine.py`, `gochar_engine.py`, `ask_engine.py`, `balabal_yoga_engine.py`, `life_domain_predictor.py`, `ashtakavarga_engine.py`, `gemini_interpreter.py`. Each must be audited before the v2 module that replaces it is built (§5).

## 1. Disposition of v1 files

| v1 file | Role in v1 | v2 disposition | Target |
|---|---|---|---|
| `pure_ephemeris.py` | Swiss Ephemeris with a hand-written Meeus fallback | **Replace** | M1 `core/ephemeris.py` (done), M2 `core/houses.py` |
| `main.py` | Monolithic FastAPI app with inline heuristics | **Rebuild** | M17 `api/` |
| `dasha_engine.py` | 4-level Vimshottari plus a Lal Kitab lifecycle | **Refactor** | M5 `systems/parashari/vimshottari.py` |
| `varga_engine.py` | BPHS D1–D24 | **Merge and refactor** | M3 `systems/parashari/chart.py` |
| `navamsha_engine.py` | Standalone D9, Pushkar navamsha, prose | **Merge and refactor** | M3 `systems/parashari/chart.py` |
| `event_predictor.py` | Weighted scorecards blending Lal Kitab, dasha and transit | **Retire** | Replaced by M8, M10 and the Lal Kitab rule modules |
| `santana_engine.py` | Progeny count, gender percentages, fixed remedies | **Retire** | Forbidden by `01`; nothing to port |
| `matching_engine.py` | Ashtakoota plus Lal Kitab compatibility | **Defer** | After M18, split by system |
| `dosha_muhurta_engine.py` | Kaalsarp, Manglik, Sade Sati, Choghadiya | **Defer** | After M18; fallbacks removed, tables moved to YAML |
| `requirements.txt` | v1 dependency list | **Leave** | v2 has its own `v2/requirements.txt` (`pyswisseph`, `PyYAML`) |

## 2. Compliance by spec document

| Spec | v2 requirement | v1 status | Main discrepancies |
|---|---|---|---|
| `01` data policy | No static predictions or arbitrary scores; rules in versioned YAML; evidence envelope; explicit errors; 5 CI checks | Non-compliant | `HOUSE_PREDICTIONS` text; `_decision_matrix` returns `score: round(ratio * 100)` (up to 300); `_STATUS_SCORE` weights; gender percentages; identical remedies for everyone; tables and prose in Python; silent fallbacks; no evidence envelope; no policy CI |
| `02` architecture | `api → systems → core → rules`; no cross-system imports; IANA tz, `query_time`, required `judgment_place`, `options`; endpoints `/chart`, `/kp`, `/lal-kitab`, `/ask`, `/timing`; LLM after M18 | Non-compliant | Flat `backend/` imports; system coupling in `dasha_engine`, `matching_engine`, `event_predictor`, `main`; `BirthDetails` takes `utc_offset`, has no `judgment_place` or `options`; v1 routes `/api/...`; `ai_router` mounted now |
| `03` astronomy | Swiss Ephemeris only, mode reported; no hand-written ephemeris; node option; Lahiri and KP ayanamshas from Swiss; Placidus via `houses_ex`, error at polar latitudes; JPL golden test | Non-compliant | Meeus fallback behind `except Exception: pass`; `FLG_MOSEPH` hardcoded and not reported; linear Lahiri formula; no KP ayanamsha modes; linear mean-node formula, no true node; no latitude; speed from finite differences; no Placidus; pure-Python sunrise fallback |
| `04` KP | Derived 249-row table; 4-level significators; explicit deciding cusp; RPs need `judgment_place`; DBA → Sun → Moon → Lagna cascade; Lahiri Chandra gochar | Non-compliant in `main.py` (`kp_engine.py` not audited) | `predict_event` passes the **birthplace** to `predict_kp_event` as the judgment place (K13); the query time defaults to **12:00 UTC** on the target date; KP is blended with Nadi and Karya Siddhi yogas in `harmonize_kp_and_event_prediction` |
| `05` Lal Kitab | Teva, Paramarsh pakka ghar, one-way aspects, 9 rins, varshphal blocked, derived maturity ages, remedies at the user's current location | Non-compliant | 6 home-made rins (`Pitru`, `Matru`, `Stri`, `Bhratri`, `Kanya`, `Agyat`) instead of the 9 in `05` §5.7; varshphal by rotation; Choghadiya computed at the birthplace; remedies keyed by topic, no `rule_id` |
| `06` decisions | Every open decision is an option with a default; nothing ships while a decision is Open or Blocking | Non-compliant | No decision exposed as an option; varshphal runs live although L10 is Blocking |
| `07` v1 gaps | Do not copy listed v1 flaws | All present | Confirmed in the audited files |
| `08` rule review | K1–K14, A1–A4, LK1–LK9 | Not implemented | None of the resolutions appear in v1 |

## 3. Findings by file

### 3.1 `pure_ephemeris.py` → M1, M2
- Full hand-written ephemeris (orbital elements, Kepler solver, Moon terms, polynomial ΔT, nutation). In `planetary_longitudes()` Swiss Ephemeris is wrapped in `try … except Exception: pass`, so a failure silently degrades to Meeus (up to 81′ off for Jupiter and Saturn, `03`).
- `FLG_MOSEPH` hardcoded; the mode is never reported.
- Lahiri from a linear formula; no Krishnamurti modes (D1).
- Rahu from a linear mean-node formula; no true node (D13). No ecliptic latitude. Speed by finite difference over ±0.5 day instead of `FLG_SPEED`.
- Whole-sign houses only, by hand-written spherical trigonometry; no Placidus and no polar error.
- `_solar_rise_set_for_local_date()` falls back to a pure-Python hour-angle method instead of raising.
- Takes a numeric `utc_offset_hours`.

### 3.2 `main.py` → M17
- Input contract: `utc_offset` or `timezone_name`; no `query_time`, `judgment_place` or `options`.
- Judgment place and remedy place silently become the birthplace (`predict_event`, `calculate_choghadiya_window`).
- Static output: `HOUSE_PREDICTIONS` and `get_prediction()`; `_decision_matrix()` scores from `_STATE_SUPPORT = {"SHUBH": 3, "DHARMI": 3, "SLEEPING": 1, "MANDA": 0}`; `_active_life_phase()` holds bilingual prose.
- 6 legacy rins (see §2).
- Blends KP, Nadi, Lal Kitab and Karya Siddhi yogas in `_calculate_birth_report()` and `_enrich_decisions()`. Mounts `ai_router`, `/api/match-kundali` and dosha/Choghadiya, all of which belong after M18.
- No payload uses the `01` evidence envelope.

### 3.3 `dasha_engine.py` → M5
- 4 levels (MD, AD, PD, SD). M5 requires 5: add **Prana dasha (PrD)**.
- The target date is converted to 00:00 UTC (`time.min`), so SD and PrD lookups ignore the time of day. v2 takes an aware `query_time` instant.
- `build_cycle_lifecycle()` reads Lal Kitab statuses (`MANDA`, `SLEEPING`) inside the Parashari module: a cross-system import.
- `MAHADASHA_YEARS`, nakshatra lords and names, and bilingual prose are in Python. In v2 they go to `rules/parashari_vimshottari.yaml` with provenance.
- **Reusable:** the balance-at-birth and subperiod arithmetic.

### 3.4 `varga_engine.py` and `navamsha_engine.py` → M3
- **Reusable:** BPHS formulas for D1, D2, D3, D4, D7, D9, D10, D12, D16, D20, D24 and the Pushkar navamsha logic.
- D9 is computed twice, once in each file. v2 has one implementation.
- Neither outputs nakshatra and pada, which M3 requires.
- Sign names, lords and Hindi names are hardcoded; `navamsha_engine.py` writes prose (`significance_hi`, `significance_en`, `summary`) that no rule produced, which breaks the no-orphan-text check in `01`.

### 3.5 `event_predictor.py` → retire
- Unsourced scoring: `_STATUS_SCORE = {"SHUBH": 74, "DHARMI": 86, "SLEEPING": 35, "MANDA": 22}`, weights 1.6, 1.35, 1.25, 0.8, penalties −5 to −11, an `ease_score` formula.
- Uses the rotation varshphal through `build_lal_kitab_report()`.
- Imports `lalKitabEngine`, `dasha_engine` and `pure_ephemeris` together.
- `_GOALS`, `_EXTENDED_GOALS`, `_REMEDIES`, `_PLANET_PARHEZ` and the 6 legacy rins are in Python.

### 3.6 `santana_engine.py` → retire
- The same 4 remedies for every user.
- `fertility_score` starts at 65 with fixed adjustments; boy/girl percentages clamped to 30–80%.
- Guesses how many children the user already has from age thresholds, and silently uses age 32 if the date cannot be parsed.
- Prose in Python.

### 3.7 `matching_engine.py` → after M18
- Out of scope until after M18 (`02`).
- Imports `PLANETS`, `UCHCH_GHAR` and `_make_rins` from `lalKitabEngine.engine`, mixing Ashtakoota with Lal Kitab.
- Ashtakoota tables in Python; emits a generic `maintenance` remedy even when no adverse condition fired (`05` §5.10).

### 3.8 `dosha_muhurta_engine.py` → after M18
- `calculate_choghadiya_window()` falls back to 06:00–18:00 (`approximate_06_18_fallback`) when sunrise is unavailable: forbidden by `01`.
- `KAALSARP_TYPES`, `CHOGHADIYA_ORDER`, `RAHU_KAAL_APPROX` and Hindi remedy text in Python.

### 3.9 `requirements.txt`
- v1 only; v2 uses `v2/requirements.txt`, which already has `PyYAML`.
- `google-genai` is not needed until the LLM narrator, after M18.
- `httpx2` is listed; `httpx` (used by FastAPI's `TestClient`) was probably intended. Check before v1 is reinstalled anywhere.

### 3.10 `kp_engine.get_kp_coordinate` (partial audit of `kp_engine.py`)
Checked during M6: sign lord, star lord, sub lord and sub-sub lord agree with the v2 derived table on 200,000 random longitudes (0 differences). The rest of `kp_engine.py` (significators, Ruling Planets, CSL, timing, `calculate_kp_ayanamsha` = Lahiri − 6′) is still to be audited before M7–M10.

## 4. Live bugs in v1 (verified)

Three root causes, four wrong outputs. They matter only if v1 is serving users; v2 does not inherit them because none of this code is ported.

| # | Root cause | Wrong output | Verified by |
|---|---|---|---|
| B1 | `_calculate_birth_report` builds `planetary_positions` with `longitude`, `house`, `is_retrograde`, `speed_degrees_per_day` only: **no `sign` key** | (a) `evaluate_manglik_dosha` reads `Mars.get("sign", 1)` = Aries, so the own-sign cancellation (Aries/Scorpio) is applied to **every Manglik chart**, whatever Mars's real sign. (b) `main.py` reads `Moon.get("sign", 1)`, so **Sade Sati and Dhaiya are computed against an Aries Moon for everyone** | Run on 3 charts: Mars keys lack `sign`; 1990-01-15 chart shows "Mars in own sign" as a cancellation reason |
| B2 | `main.py` stores `ascendant_sign` as an integer 1–12; `santana_engine._analyze_child_house` calls `ZODIAC_SIGNS.index(asc_sign)` expecting a name | `ValueError` is caught and `asc_idx = 0`: **every chart is read as Aries ascendant** for the 5th, 7th and 9th houses | 1990-01-15 chart: ascendant 12 (Pisces), first-child house reported as Leo (5th from Aries) instead of Cancer |
| B3 | Planets: Swiss tropical minus `true_lahiri_ayanamsha` (includes nutation). Rahu: linear mean node minus mean `lahiri_ayanamsha` (no nutation) | Rahu and Ketu are offset from the other planets by the nutation in longitude (up to about 17″) plus the formula drift | Code read: `pure_ephemeris.py` lines 397, 433–434 |

**Action, outside the v2 build:** if v1 is live for clients, hotfix B1 (add `sign` to each planet), B2 (accept the integer) and B3 (Rahu from Swiss with the same ayanamsha), or take v1 offline. This is the owner's decision; see `06`.

## 5. Migration roadmap

| Module | v2 file | Status | v1 source | Decisions | Acceptance |
|---|---|---|---|---|---|
| M0 | `core/time.py` | **Done** | none | D2 | Sunrise within 1 min for 5 cities |
| M1 | `core/ephemeris.py` | **Done** | replaces `pure_ephemeris.py` | D1, D13 | Within 1″ of JPL Horizons (Moon 1.42″ on Moshier, see `03`) |
| M2 | `core/houses.py` | **Done** | replaces `_angles()` | none | Placidus within 1′; error at polar latitudes |
| M3 | `systems/parashari/chart.py` | **Done** | merge `varga_engine` + `navamsha_engine` | none | D1 agrees with M1; every varga boundary unit-tested; nakshatra and pada |
| M4 | `systems/parashari/panchang.py` | **Done** | extract from `pure_ephemeris.py` | D2 | 3 reference dates, plus a pre-sunrise vara case |
| M5 | `systems/parashari/vimshottari.py` | **Done** | refactor `dasha_engine` (add PrD, exact instant) | none | Birth balance within 1 min; 5 contiguous levels |
| M6–M10 | `systems/kp/*` | **Done** (v1 not ported) | `kp_engine.py` | D1, D4–D10, D12 | Derived 249-row table; hand-worked charts; Moon ingress within 1 min |
| M11 | `systems/parashari/gochar.py` | **Done** (v1 not ported) | `gochar_engine.py` | D11 | Lahiri Moon-sign gochar, vedha, Chandrashtama |
| M12–M14 | `systems/lal_kitab/*` | **Done** (v1 not ported) | `lalKitabEngine/` | L1, L3–L6, L11 | Teva mapping; one-way aspect and sleeping tests; 9 rins |
| M15 | `systems/lal_kitab/varshphal.py` | **Blocked** | do not port the rotation | **L10** | Each year a permutation of 1–12; worked example from the book |
| M16 | `systems/lal_kitab/remedies.py` | **Done (provisional, L12)** | condition-bound remedies only, to YAML | L9 | Every remedy has a `rule_id`; daytime at the user's current location |
| M17 | `api/*` (Python, internal) | **Done** | rebuild; retire `main.py` heuristics | all of the above | Contract tests and the 5 CI checks in `01` |
| M17b | `gateway/` (Node.js) | **Done** | new; v1 has no Node tier | none | Proxy contract test; no computed astrology field |
| M18 | `frontend/` | **Done** | reuse `NorthChart.jsx`, `i18n.jsx`, chat shell | none | No astrology logic; renders API evidence only |
| After M18 | matching, doshas and muhurta, horary, LLM | Deferred | `matching_engine`, `dosha_muhurta_engine`, `gemini_interpreter` | to be specified | LLM only rephrases API evidence |

## 6. Next steps
1. **Owner decision:** is v1 live? If so, apply the §4 hotfixes or take it down.
2. **Build v2 in order:** M2, then M3–M5 with their YAML rule files, verifying tests after each module.
3. **Audit before building:** `kp_engine.py` before M6, `gochar_engine.py` before M11, `lalKitabEngine/` before M12, `ask_engine.py` is superseded by the rule-based `/ask` (`10`, `11`); the other audits were not done because v2 does not use that code (`11` G25).
4. **External inputs** (`06`): the 1952 Lal Kitab for L10 and L3–L5, L11; three KP software printouts for D1, D4–D8, D13; the reference panchang for D2; the Swiss Ephemeris licence decision.

## 7. Corrections made to the supplied report
- M0 and M1 were listed as "verify" and "to build"; both are done (see `README.md`).
- "Manglik falsely cancelled for virtually every chart" narrowed to: the own-sign cancellation is applied to every chart that is Manglik by house. Non-Manglik charts are unaffected.
- "Three silent bugs" listed four effects; §4 groups them as three root causes.
- "Add `pyyaml` to `requirements.txt`" does not apply: v2 has its own requirements file, which already includes it.
- M2's polar limit is stated in `03` as "error when `houses_ex` fails or the latitude limit is exceeded" rather than a fixed 66.5°, because the Placidus failure latitude depends on the obliquity and the RAMC.
