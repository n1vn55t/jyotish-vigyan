# Graph Report - jyotish-vigyan  (2026-11-28)

## Corpus Check
- 58 files · ~261,656 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 3, .sqlite3 1, .css 1)

## Summary
- 728 nodes · 1730 edges · 30 communities (24 shown, 6 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 12 edges (avg confidence: 0.87)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Community 0
- Community 1
- Community 2
- Community 3
- Community 4
- Community 5
- Community 6
- Community 7
- Community 8
- Community 9
- Community 10
- Community 11
- Community 12
- Community 13
- Community 14
- Community 15
- Community 16
- Community 17
- Community 18
- Community 19
- Community 20
- Community 21
- Community 22
- Community 23
- Community 24
- Community 25
- Community 26
- Community 27
- Community 28
- Community 29

## God Nodes (most connected - your core abstractions)
1. `build_lal_kitab_report()` - 45 edges
2. `_calculate_birth_report()` - 36 edges
3. `planetary_longitudes()` - 29 edges
4. `compute_kp_ephemeris()` - 25 edges
5. `calculate_chart()` - 24 edges
6. `julian_day()` - 21 edges
7. `build_nadi_significator_matrix()` - 20 edges
8. `scan_dba_and_transit_windows()` - 20 edges
9. `_normalize()` - 20 edges
10. `LalKitabEngineTests` - 20 edges

## Surprising Connections (you probably didn't know these)
- `GeminiInterpreterGroundingTests` --uses--> `BirthDetails`  [INFERRED]
  backend/tests/test_gemini_interpreter.py → backend/main.py
- `UpgradesRegressionTests` --uses--> `BirthDetails`  [INFERRED]
  backend/tests/test_upgrades.py → backend/main.py
- `_calculate_birth_report()` --calls--> `calculate_ashtakavarga()`  [EXTRACTED]
  backend/main.py → backend/ashtakavarga_engine.py
- `_enrich_decisions()` --calls--> `goal_windows()`  [EXTRACTED]
  backend/main.py → backend/ask_engine.py
- `ask()` --calls--> `answer_question()`  [EXTRACTED]
  backend/main.py → backend/ask_engine.py

## Import Cycles
- None detected.

## Communities (30 total, 6 thin omitted)

### Community 0 - "Community 0"
Cohesion: 0.06
Nodes (31): _angular_diff(), build_kp_nadi_report(), build_nadi_significator_matrix(), calculate_hit_theory_aspects(), _collective_union_houses(), compute_dba_window_metrics(), compute_kp_ephemeris(), compute_slow_transit_positions() (+23 more)

### Community 1 - "Community 1"
Cohesion: 0.07
Nodes (30): calculate_placidus_cusps(), _pure_python_placidus(), _year_rulership(), solar_delta(), _angles(), calculate_chart(), compute_local_sunrise_sunset(), _datetime_utc_from_jd() (+22 more)

### Community 2 - "Community 2"
Cohesion: 0.08
Nodes (24): _adharmi_reason(), _analyze_planets(), _aspects(), _aspects_and_clashes(), build_lal_kitab_report(), build_planetary_period_report(), _conjunctions_and_clashes(), _dharmi_reason() (+16 more)

### Community 3 - "Community 3"
Cohesion: 0.07
Nodes (14): build_balabal_and_yoga_report(), calculate_awastha_bala(), calculate_cheshta_bala(), calculate_combustion_and_kartari(), calculate_composite_balabal(), calculate_dig_bala(), calculate_drishti_modifier_on_planet(), calculate_graha_drishti_details() (+6 more)

### Community 4 - "Community 4"
Cohesion: 0.08
Nodes (38): react@^19.3.1, App(), DASHA_UPAY, DecisionMatrix(), formatPanchang(), GuruReadingPanel(), initialForm, KundaliChart() (+30 more)

### Community 5 - "Community 5"
Cohesion: 0.09
Nodes (14): build_kp_analysis(), build_professional_karya_poorti_prescription(), calculate_kp_ayanamsha(), calculate_kp_significators(), calculate_ruling_planets(), evaluate_csl_promise(), find_placidus_bhava(), get_5_level_dasha_chain() (+6 more)

### Community 6 - "Community 6"
Cohesion: 0.12
Nodes (21): _active_life_phase(), ask(), AskRequest, BirthDetails, _calculate_birth_report(), create_chart(), create_gochar(), _decision_matrix() (+13 more)

### Community 7 - "Community 7"
Cohesion: 0.18
Nodes (19): _anniversary(), _annual_intervals(), build_annual_forecast(), build_event_analysis(), _career_suitability(), _event_remedy(), _event_window_reason(), _peak_transit_window() (+11 more)

### Community 8 - "Community 8"
Cohesion: 0.17
Nodes (17): answer_question(), classify(), _dasha_point(), _fmt_date(), goal_windows(), _house_info(), _house_point(), _match() (+9 more)

### Community 9 - "Community 9"
Cohesion: 0.18
Nodes (13): build_matching_report(), _friendship(), _graha_maitri_score(), _koota(), _lal_kitab_compatibility(), _manglik_analysis(), _moon_factors(), _overlay_events() (+5 more)

### Community 10 - "Community 10"
Cohesion: 0.10
Nodes (23): dependencies, react-dom@^19.3.1, devDependencies, oxlint@^1.90.0, @types/react@^19.3.0, @types/react-dom@^19.3.0, vite@^8.3.6, @vitejs/plugin-react@^6.1.2 (+15 more)

### Community 11 - "Community 11"
Cohesion: 0.12
Nodes (6): _build_choghadiya_slots(), calculate_choghadiya_window(), evaluate_kaalsarp_dosha(), evaluate_manglik_dosha(), evaluate_shani_phases_and_paya(), TestProfessionalEngines

### Community 12 - "Community 12"
Cohesion: 0.22
Nodes (13): _boundary_between(), build_gochar_analysis(), _house(), _longitudes(), _moon_gochar_status(), _next_saturn_phase_recurrence(), _sade_sati_dhaiya(), _saturn_sign_interval() (+5 more)

### Community 13 - "Community 13"
Cohesion: 0.22
Nodes (10): _active_period_view(), build_cycle_lifecycle(), build_vimshottari_timeline(), _clipped(), _find_active(), _iso(), _period(), _subperiods() (+2 more)

### Community 14 - "Community 14"
Cohesion: 0.20
Nodes (10): build_database(), _code_names(), _country_names(), _download(), _geoname_rows(), _normalize(), _place_values(), _text_lines() (+2 more)

### Community 15 - "Community 15"
Cohesion: 0.18
Nodes (6): build_deterministic_facts_payload(), _build_gemini_prompt(), _extract_remedy_text(), _extract_yoga_highlights(), _resolve_model_name(), _stream_interpretation()

### Community 17 - "Community 17"
Cohesion: 0.23
Nodes (3): FastResponse, FastTestClient, _run()

### Community 18 - "Community 18"
Cohesion: 0.27
Nodes (4): analyze_masnooi_planets(), calculate_35_year_cycle(), calculate_lal_kitab_advanced(), evaluate_special_teva()

### Community 19 - "Community 19"
Cohesion: 0.18
Nodes (3): get_lal_kitab_farman(), _analyze_child_house(), build_progeny_analysis()

### Community 20 - "Community 20"
Cohesion: 0.27
Nodes (3): _generate_vedic_reading(), GeminiInterpreterGroundingTests, collect()

### Community 21 - "Community 21"
Cohesion: 0.27
Nodes (3): calculate_navamsha_chart(), calculate_navamsha_sign(), is_pushkar_navamsha()

### Community 22 - "Community 22"
Cohesion: 0.31
Nodes (3): calculate_all_divisional_charts(), calculate_divisional_chart(), get_varga_sign()

### Community 23 - "Community 23"
Cohesion: 0.22
Nodes (8): key, value, services, envVars, name, plan, runtime, type

### Community 25 - "Community 25"
Cohesion: 0.33
Nodes (5): plugins, rules, react/only-export-components, react/rules-of-hooks, $schema

## Knowledge Gaps
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `build_lal_kitab_report()` connect `Community 2` to `Community 1`, `Community 3`, `Community 6`, `Community 7`?**
  _High betweenness centrality (0.069) - this node is a cross-community bridge._
- **Should `Community 0` be split into smaller, more focused modules?**
  _Cohesion score 0.05854341736694678 - nodes in this community are weakly interconnected._
- **Why does `_calculate_birth_report()` connect `Community 6` to `Community 1`, `Community 2`, `Community 3`, `Community 5`, `Community 7`, `Community 11`, `Community 13`, `Community 18`, `Community 19`, `Community 20`, `Community 21`, `Community 22`, `Community 24`, `Community 27`?**
  _High betweenness centrality (0.035) - this node is a cross-community bridge._
- **Should `Community 1` be split into smaller, more focused modules?**
  _Cohesion score 0.07117255504352278 - nodes in this community are weakly interconnected._
- **Why does `ChartApiTests` connect `Community 16` to `Community 17`, `Community 28`?**
  _High betweenness centrality (0.034) - this node is a cross-community bridge._
- **Should `Community 2` be split into smaller, more focused modules?**
  _Cohesion score 0.0822746521476104 - nodes in this community are weakly interconnected._
- **Should `Community 3` be split into smaller, more focused modules?**
  _Cohesion score 0.06676342525399129 - nodes in this community are weakly interconnected._