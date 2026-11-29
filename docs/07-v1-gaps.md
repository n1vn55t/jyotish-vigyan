# 7. v1 gaps: do not copy these

Found by reading the v1 code on `main` (graphify map: `graphify-out/GRAPH_REPORT.md`).

| Area | v1 behaviour | Problem | v2 rule |
|---|---|---|---|
| KP ayanamsha fallback | `kp_engine.calculate_kp_ayanamsha` = Lahiri − 6′ | Approximation; forbidden by `01` | Swiss Ephemeris mode only (D1) |
| Placidus fallback | Hand-written Placidus when Swiss Ephemeris is unavailable | Two implementations can disagree | One implementation; error if unavailable |
| Ephemeris fallback | Meeus without precession, later patched | Was off by up to 81′ | No hand-written ephemeris |
| Timezone | Fixed UTC offset accepted | Wrong for historical Indian dates | IANA tz required |
| Ruling Planets | Fixed 7-item order; no node agency; no retrograde rejection | Ignores two Chapter 2 rules | `04` §4.5 |
| Moon-transit timing (KP) | Not implemented; only slow-planet gochar | Missing a requested feature | `04` §4.6 |
| Lal Kitab varshphal | `(house − 1 + age − 1) % 12` rotation | Not the 1952 table; published row 21 disproves it | Digitised table (L10) |
| Lal Kitab rin | Home-made "common-house-combination-v1.3" rules | Not from any source found | `05` §5.7 |
| Pakka ghar | Mercury = 1 | No source | `05` §5.2 |
| Lal Kitab aspects | 5→11, 9→3/5, 11→3/5, 12→6/8 present | Not in the sources found | `05` §5.4 |
| Decision cards | Fixed per-goal questions and verdict scores (for example `score: 300`) | Scores not a defined calculation | Verdicts must be `kp.promise` or Lal Kitab rule results with evidence |
| Q&A "favourability %" | Heuristic percentage | Looks like a probability; it is not | Show matched rules and periods, not a percentage, unless a formula is documented |
| Remedy text | Some English remedies contain Hindi words; some remedies keyed to topic | Not tied to a firing rule | Remedy per (planet, house, condition) |
| Mixed systems | KP, Nadi and Lal Kitab blended in single engines | Hard to verify | One package per system (`02`) |
| Judgment place | `predict_event` passes the birthplace as the KP judgment place; query time defaults to 12:00 UTC | Silent fallback (K13) | `judgment_place` and `query_time` required |
| Remedy place | Choghadiya and sunrise for remedies computed at the birthplace | Wrong place (LK9) | User's current location (`05` §5.10) |
| Sunrise fallback | Pure-Python hour angle, or a fixed 06:00–18:00 day, when sunrise fails | Silent fallback | Raise (`core.time`) |
| Planet record shape | No `sign` key; consumers default to Aries | Manglik and Sade Sati wrong for everyone (`09` §4 B1) | One typed record per graha from M1/M3; missing fields raise |
| Ascendant type | Integer in one module, sign name in another; mismatch caught and replaced by Aries | Progeny houses wrong for everyone (`09` §4 B2) | One representation; no `except ValueError` default |
| Rahu ayanamsha | Planets use true Lahiri, Rahu uses mean Lahiri and a linear node | Rahu offset up to about 17″ (`09` §4 B3) | All 9 grahas from one Swiss call path (M1) |
| Dasha depth and instant | 4 levels; target date truncated to 00:00 UTC | No PrD; sub-day lookups wrong | 5 levels at an aware instant (M5) |
| Dasha coupling | Vimshottari module reads Lal Kitab statuses | Cross-system import | No imports between systems |
| Progeny engine | Fertility score, gender percentages, guessed child count, same remedies for all | Static and heuristic output (`01`) | Retired; not ported |
| Duplicate D9 | Two separate navamsha implementations plus generated prose | Can disagree; orphan text | One varga implementation (M3) |
| Generic remedy | Matching emits a `maintenance` remedy when nothing fired | Remedy without a condition | Remedies only from a fired rule |
| LLM router | `ai_router` mounted in the main app | LLM before M18 | LLM after M18, rephrasing evidence only |

The file-by-file audit, with what to retire, refactor or defer, is in `09-v1-audit.md`.

Reusable from v1, after review: Vimshottari balance and subperiod arithmetic, BPHS varga formulas and Pushkar navamsha logic, city geocoder and SQLite database, `NorthChart.jsx`, bilingual `i18n.jsx`, chat UI shell.
