# 1. Data policy: no static or dummy predictions

## The requirement
Every result a user sees must be derived from **their** planetary positions, birth date, time and place, and the date of the query. Nothing may be shown that would be the same for two people whose charts differ in the relevant factor.

## What counts as static (forbidden)
- Pre-written predictions keyed to a topic instead of to chart facts. For example, the same "job change" answer for everyone.
- Placeholder, sample or "demo" charts or answers returned when computation fails.
- Fixed scores, percentages or verdict thresholds that are not derived from the rules. Examples are a hardcoded `score: 300`, or a "76% favourable" figure that is not a defined calculation.
- Random or time-seeded text that varies without a chart reason.
- Fallback numbers that approximate a calculation. Examples are "KP ayanamsha = Lahiri minus 6 arcmin" and a simplified Placidus used when the real one fails.

## What is allowed (rule data, not predictions)
Classical rules are data. They are allowed when they are stored as **versioned rule files with a source**, never embedded in code:
- Lookup tables: sign lords, Vimshottari years, pakka ghar, house groups, the Lal Kitab aspect table, the varshphal table.
- Significations, such as "7th house = marriage, partnership".
- Remedy texts. These are attached to a **specific rule and planet-house condition**, never to a topic.
- Text templates. These may only be filled with computed values. Example: `"{planet} in house {house} is in its pakka ghar"`.

Each rule file carries: `rule_id`, `system` (kp | lal_kitab | parashari), `version`, `source` (see `sources.md`), `support` (Agreed | Majority | Conflict), and `config_key` if it is a decided option.

## Every output carries its evidence
Each prediction object returned by the API has this shape:
```json
{
  "rule_id": "kp.csl_promise.marriage",
  "result": "promised",
  "evidence": {"csl_7": "Venus", "venus_signifies": [2, 7, 11]},
  "inputs_hash": "sha256 of normalized birth data + ayanamsha + house system",
  "computed_at": "2026-11-28T10:00:00Z"
}
```
A reviewer must be able to recompute any result from `evidence` and the rule file.

## Failure behaviour
If the data required for a rule is missing, the API returns an explicit error for that section, for example "Placidus is undefined at latitude 70°". It never returns a substitute value or sample.

## Testable checks (CI)
1. **Determinism**: the same input gives byte-identical output.
2. **Sensitivity**: for every predictive endpoint, there is a test that changes one relevant chart factor (for example, moving the 7th CSL) and asserts that the output changes.
3. **No orphan text**: a lint fails if any user-facing string in code is not a template key from a rule file.
4. **Golden positions**: planet longitudes, cusps and ayanamsha are checked against an independent reference to a stated tolerance (see `03-astronomy-core.md`).
5. **No sample data in production paths**: `sample`, `dummy` and `demo` may appear only under `tests/`.
