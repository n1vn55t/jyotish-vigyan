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

Reusable from v1, after review: Swiss Ephemeris wrapper, Vimshottari engine, city geocoder and SQLite database, `NorthChart.jsx`, bilingual `i18n.jsx`, chat UI shell.
