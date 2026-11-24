# Astro Pro Lal Kitab Panel

This React/Vite dashboard calls the FastAPI service in `../backend` for a birth chart and displays Janam Kundali, Panchang-at-birth details, a selectable-age symbolic 12-year Varshphal rotation, planetary states, rule-based Rin indicators, predictions, and optional remedies.

The **Kundali Matching** mode accepts two birth profiles and calls `POST /api/match-kundali`. It reports each partner's chart and Panchang, an Ashtakoota score with its eight component values, Lagna/Moon-based Manglik indicators, and a versioned Lal Kitab relationship profile with cross-chart activations and optional remedies. Both profiles use the same offline city lookup and historical timezone handling as the individual chart form.

The **Dasha & Periods** tab uses the report's exact Lahiri sidereal Moon longitude and birth UTC instant to calculate a Vimshottari Mahadasha/Antardasha timeline, active Pratyantardasha, and the birth balance. The target-date control recalculates the active periods through the chart API. Period readings reuse the versioned Lal Kitab house rules for Janam and the current Varshphal placements; the tab also lists traditional planetary maturity ages. The timeline uses a fixed 365.25-day Vimshottari year and proportional subperiods. Its period interpretations and optional 43-day practices are reflective, not predictive guarantees.

The **Live Gochar** tab requests transit calculations from `POST /api/gochar` without recalculating the natal chart. It includes a date scrubber, Saturn sign interval and Sade Sati/Dhaiya status, a Janam/Varshphal chart overlay, Moon-based benefic/Vedha labels, and Lal Kitab transit triggers and optional remedies. Transit speeds use a ±12-hour longitude comparison; Saturn entry/exit dates use the same pure-Python ephemeris and are bisected to one second. These symbolic results are date-specific, and traditional Vedha/rule interpretations can vary.

The **कार्य सिद्धि व समय / Event & Exact Date** tab submits a selected life-area question to `POST /api/predict-event`. It displays a bilingual, rules-profile score, chart-state evidence, and up to two Vimshottari Antardasha review windows with sampled Jupiter/Saturn sign contacts. Dates are planning checkpoints—not promised event dates. The **इस वर्ष का फल / Current Year Forecast** tab follows the selected Varshphal age and summarizes seven areas with Janam/Varshphal evidence, practical decision prompts, and bilingual do/don't guidance. Neither feature predicts medical outcomes, and neither replaces qualified professional advice.

## Run locally

From the project root, run `run_app.bat` to start the API at `http://127.0.0.1:8000` and the Vite UI at `http://127.0.0.1:5173`.

The birth form searches a bundled GeoNames database locally and fills coordinates, district/state, country, and an IANA time zone when available. Search queries are not sent to an external service. Historical time-zone rules are applied to the entered birth date; a manual UTC offset is only needed when the local dataset has no time zone. Windows installations include Python's `tzdata` package so IANA zones work offline.

The bundled place database combines GeoNames `cities15000` with populated places from GeoNames India. GeoNames data is licensed under CC BY 4.0; attribution is shown in the form. To refresh the database manually, run `.\venv\Scripts\python.exe .\build_city_database.py` from `backend`; runtime city search itself is offline. The ephemeris uses only Python's standard library and includes the leading Meeus lunar periodic terms, nutation, true obliquity, GAST, and an approximate UTC-to-TT ΔT correction. Planetary positions use a compact J2000 orbital-elements model with Jupiter-Saturn great-inequality corrections. This is intended for astrological charting, not precision astronomy. Lal Kitab rules interpret the resulting house numbers.

Use the English / हिन्दी control in the header to change the interface, placement explanations, chart themes, and safe remedy guidance. Explanations describe the app's stated traditional rules as reflective prompts, not scientific or certain predictions; original ruleset text is available where noted.

After calculating a chart or matching report, use **Download PDF** and choose **Save as PDF** in the browser's print dialog. The individual report includes the birth summary and Panchang, active Vimshottari periods and maturity milestones, current Gochar/Sade Sati summary, annual forecast and optional event-analysis summary, both North Indian charts, planet/status table, Rin/Teva indicators, categorized themes, and optional remedy checklists. The matching report includes both North Indian charts, the Ashtakoota table, Manglik analysis, the Lal Kitab relationship audit, and optional Upay/Parhez guidance. This uses the browser's print-to-PDF support, not a native headless-browser binary.

The Varshphal scrubber compares ages from one below through five above the calculated running age. Its chart uses the documented symbolic 12-house rotation and displays the requested 35-year Lal Kitab Chakkar blocks, including the active ruler's Janam and Varshphal status. The Chakkar rule mapping is explicit in the backend; Lal Kitab editions and practitioners may differ.

## Verify the app

From `frontend`, run `npm.cmd run build` and `npm.cmd run lint`.

From `backend`, run `.\venv\Scripts\python.exe -m unittest discover -s tests -v`. The suite also checks complete, distinct bilingual planet-house readings, Hindi-script-only localized rule and event text, and the event API's bounded review windows.

The Python tests cover the ephemeris against reference-date values, IANA timezone and DST handling, Vimshottari boundary balance and subperiod duration invariants, active Dasha periods and target-date API responses, bundled offline city search, the rules engine, Ashtakoota and Manglik cases, Lal Kitab matching interactions, and API responses using real calculations; no Swiss Ephemeris test double or native extension is used. Rin and Teva outputs identify their matched house/planet criteria and use the explicitly versioned Common Lal Kitab House-Combination Profile v1.0; traditions differ, so the profile is not presented as a universal diagnosis.

## Interpretation and safety

`backend/lal_kitab_rules.json` contains 108 complete planet-house records for nine classical planets, including all requested state-specific remedy choices. The report includes the exact product criteria that matched each Rin. Lal Kitab schools vary; these explicit implementation rules are not a canonical transcription or a verified diagnosis. Varshphal is the stated symbolic house-rotation cycle, not a separately calculated solar-return chart.

Ashtakoota and compatibility conventions also vary across texts and lineages. The matching engine identifies its Ashtakoota and Lal Kitab compatibility profiles in the API response; scores and symbolic cross-chart events are comparative prompts, not a relationship verdict or a substitute for personal judgment.

Predictions and remedies are cultural/reflective content, not medical, legal, financial, or relationship advice. Remedies are optional; do not dump objects into waterways, harm animals, spend beyond your means, coerce another person, or delay professional help. The displayed 40–43-day and sunrise-to-sunset guidance is a traditional convention, not a validated requirement.
