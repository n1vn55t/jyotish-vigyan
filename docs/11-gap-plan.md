# 11. Gap plan: what to build next and how

Written 2026-11-30, after the first demo build (`10`). Each gap has an ID, the change, the files touched, and the test that proves it. The `01` data policy applies to everything here: every sentence is a template filled with computed values; nothing is invented.

**Status (2026-11-30):** Phase 1 (G1–G7) and G24 (browser-saved details) are built and tested. Phases 2–4 are not built: each waits on an input listed in its table (astrologer, 1952 book, KP printouts or a printed panchang, hosting and licence decisions). No placeholder or invented content was added for them.

Phases:
- **Phase 1:** can be built now, with no outside input. It should be done before the demo is sent.
- **Phase 2:** needs the astrologer or the 1952 book.
- **Phase 3:** accuracy checks against outside references.
- **Phase 4:** hosting and owner decisions.

---

## Phase 1: before the demo (no outside input)

### G1. Plain-language answers in Simple mode
**Problem.** Chat answers read "The sub lord of cusp 7 is Venus, which signifies houses 10, 11, 6, 3, 8". A user who does not know astrology cannot use this.

**Change.**
1. Each answer becomes `{topic, summary: [...], details: [...]}`, replacing `lines`.
   - `summary` holds 1–2 plain sentences.
   - `details` holds the current technical lines, unchanged.
2. New templates in `rules/ask.yaml`, in both hi and en:

| Key | Example (en) |
|---|---|
| `headline_event` | "Marriage: {plain}." |
| `headline_when` | "Most likely between {from} and {to}." |
| `headline_no_when` | "No clear period in the next two years." |
| `headline_remedy` | "{n} remedies apply. Ask 'upay' to see them." |

3. Plain verdict words go in `words.<lang>.plain`:

| Verdict | Plain words (en) |
|---|---|
| `promised` | the chart supports it |
| `denied` | the chart does not support it |
| `mixed` | mixed signs: some support, some obstacles |
| `not_promised` | not clearly shown in the chart |

4. **UI** (`web/src/App.jsx`, `Chat`): show `summary`. Put `details` behind a "Details" toggle, using a native `<details>` element.

**Files:**
- `v2/api/ask.py`
- `v2/rules/ask.yaml`
- `web/src/App.jsx`
- `web/src/labels.js` (one new key: `details`)

**Test.** `test_ask`:
- every answer has a non-empty `summary`;
- no summary line contains the words "cusp", "sub lord" or "भाव";
- the en and hi template key sets are still identical.

### G2. When KSK and KP-Nadi disagree
**Problem.** For the same event, KSK can say "mixed" while Nadi says "not promised". The non-expert user gets no guidance on which to follow.

**Change.**
1. **Headline verdict.** The headline uses the KSK verdict, because KSK is the main KP method in `04`. Nadi stays in `details` as a second reading. This is new decision **D19**, to be confirmed by the astrologer. Until then, KSK leads.
2. **Agreement field.** Add `agreement` to the event answer. Both verdicts are never merged into one score.

| Value | When |
|---|---|
| `agree` | Both verdicts are positive, or both are negative |
| `differ` | Otherwise |

   Here positive means `promised` or `mixed`, and negative means `denied` or `not_promised`.
3. **Extra summary line.** When the methods differ, the summary adds the template `methods_differ`: "The two KP methods give different readings; confirm with an astrologer before relying on this."

**Files:**
- `v2/api/ask.py`
- `v2/rules/ask.yaml`
- `docs/06` (add D19)

**Test.** Two charts from the existing KP fixtures:
- one where the methods agree, giving no `methods_differ` line;
- one where they differ, giving the line.

### G3. Common questions that find no topic
**Problem.** Questions such as "paisa kab aayega", "meri kundli batao", or questions about property, travel, education, court cases or matching all get "I could not find a topic".

**Change.**
1. **New topic `kundli`.** It is computed, so it can be answered. Keywords: kundli, kundali, chart, horoscope, janam patri, कुंडली, जन्मपत्री. The answer gives:
   - lagna sign;
   - Moon sign and nakshatra;
   - running MD and AD;
   - a pointer: "See Advanced mode for the full chart."

   All values come from `/chart` (`parashari.chart`, `vimshottari`).
2. **New topic `panchang`** (today's panchang). Keywords: panchang, tithi, nakshatra today, पंचांग, तिथि. It calls `parashari.panchang` at `query_time` and the current place. The answer carries the D2 caveat ("not yet checked against a printed panchang").
3. **Not-covered topics are recognised by name.** A new `uncovered` block in `ask.yaml` maps each topic to its keywords:

| Topic | Keywords |
|---|---|
| `money` | paisa, dhan, wealth, money, पैसा, धन |
| `property` | ghar, makaan, property, ज़मीन, मकान |
| `travel` | videsh, abroad, foreign, travel, विदेश, यात्रा |
| `education` | padhai, exam, education, शिक्षा, पढ़ाई |
| `litigation` | court, case, mukadma, मुकदमा |
| `matching` | milan, matching, gun, मिलान, गुण |

   A match on one of these returns `not_covered_topic`: "{topic} is not covered yet: no approved rule exists. I can answer about: …". It does **not** return `no_match`.

**Files:**
- `v2/api/ask.py`
- `v2/rules/ask.yaml`

**Test.** Each listed phrase maps to the expected topic or uncovered topic, and none of them returns `no_match`.

### G4. Follow-up questions
**Problem.** Each message is read on its own, so a follow-up like "aur kab?" finds nothing.

**Change.** The server stays stateless.
1. **Request.** `POST /ask` accepts `context_topics: [topic, ...]`, the topics of the previous answer.
2. **Gateway.** It checks that every entry is a known topic name, with at most 8 entries.
3. **Rule.** If the question matches no topic and contains a word from the new `followup` keyword list (kab, when, aur, phir, kaise, upay, कब, और, कैसे), the previous topics are reused.
   - "upay" still maps to `remedy` as before; the reuse applies only when nothing matched.
4. **UI.** `Chat` keeps the last answer's `topics` in component state and sends them with the next question.

**Files:**
- `v2/api/ask.py`
- `v2/api/app.py` (`AskRequest`)
- `gateway/routes.js` and `routes.test.js`
- `web/src/App.jsx`

**Test.** In `test_ask`: "kab?" with context `[marriage]` gives a marriage answer, and without context it gives the help answer. The gateway test rejects an unknown topic name in `context_topics`.

### G5. Health answer includes debilitated planets (spec `10` §10.2)
**Change.**
- In the `health` branch, add one line per planet in its Lal Kitab debilitated house, using the `lk()` teva already cached.
- Template `health_debilitated`: "{planet} is in its weak house {house} (Lal Kitab)."
- The summary says either "Some caution indicated" or "No caution indicated".

**Files:**
- `v2/api/ask.py`
- `v2/rules/ask.yaml`

**Test.** A teva fixture with Saturn in house 1 produces the line; a fixture with no debilitated planets does not.

### G6. Keyword fixes
1. **"business".** Remove it from `job`, because KP reads business from different houses than service. Add it to the `uncovered` block as `business` until the astrologer approves a house group (D9).
2. **Time words.** Move "samay", "waqt", "time" and "समय" from `period` to a new `weak` list.
   - A weak keyword only counts when no other topic matched.
   - So "shaadi ka samay" gives only `marriage`, and "mera samay kaisa hai" gives `period`.
3. **New `help` topic.** Keywords: help, madad, kya puch, मदद. It returns the help lines without the "I could not find a topic" sentence.

**Files:**
- `v2/rules/ask.yaml`
- `v2/api/ask.py` (`topics()`: strong pass, then weak pass)

**Test.**
- "business" maps to `uncovered`.
- "shaadi ka samay" gives `[marriage]`.
- "mera samay kaisa hai" gives `[period]`.
- "help" gives `[help]`.

### G7. Bring the docs up to date
1. **`README.md` build status:**
   - Mark M16 *Done (provisional, L12)*.
   - Note under M17 that `/ask` is built.
   - Add a row for M8b `kp.nadi` (*Done*, D18).
   - Add a row for the chat, pointing to `10` and `11`.
2. **`09` §5:** set M2–M14 and M16–M18 to *Done*, and keep M15 *Blocked*.
3. **`09` §6.3:** keep the v1 audits that were never done. Mark `ask_engine.py` as *superseded by `10`*.

**Phase 1 acceptance.** All Python, gateway and web tests pass. In both languages, a manual run of 20 typical questions produces no technical words in any summary.

---

## Phase 2: needs the astrologer or the book

| ID | What | How it will be built | Blocked on |
|---|---|---|---|
| G8 | **Remedies for each planet in each house** (the core of Lal Kitab remedies; today only 7 debilitated cases) | Add `by_house: {planet: {house: {en, hi, days, one_time, source}}}` to `rules/lk_remedies.yaml`. In `remedies.py`, fire a remedy for each teva placement that has an entry, with rule_id `lal_kitab.remedy.house.<P>.<H>`. Leave the existing schema as it is | Book text (replaces web text, L12) |
| G9 | Remedies for sleeping planets; remedies for Rahu and Ketu | Same file, new condition keys `sleeping` and `node` | Book; L3, L5 |
| G10 | Order when several remedies fire | Add `priority` to each YAML row and sort by it in `remedies()`; the UI then lists them as "Step 1, 2, …" | L9 |
| G11 | Varshphal (M15) | Store the 120-year table as YAML. Each year must be a permutation of 1–12, checked by a test | L10 (table from the book) |
| G12 | The 6 remaining KP events | Set `approved: true` in `kp_house_groups.yaml`, and add the keywords to `ask.yaml`. No code change | D9 sign-off |
| G13 | Business as an event | A new house-group row, then it moves from `uncovered` to its own topic | D9 (business house group) |
| G14 | Which KP verdict leads the headline | Confirm or change the D19 default | Astrologer |
| G15 | Matching, doshas (Manglik, Sade Sati), muhurta | A spec section for each in a new `12-*.md`, following the `04`/`05` style (rules, sources, support), before any code. v1 code is not ported (`09` §3.7–3.8) | Spec and sources |
| G16 | KP Hit Theory | Only if a source gives a rule without a score; otherwise it stays out (D18) | Source |

## Phase 3: accuracy checks
| ID | Check | How | Needs |
|---|---|---|---|
| G17 | Panchang (D2) | Add 3 dates from a printed panchang as golden tests in `test_panchang`, plus one case before sunrise | Printed or reference panchang |
| G18 | Dasha balance, cusps, significators, RPs | Take 3 printouts from KP software (e.g. KP Astro), store them as JSON in `v2/tests/golden/`, and compare in tests: dasha within 1 min, cusps within 1′, significators exactly | Printouts (D1, D4–D8, D13) |
| G19 | Timing | Use the astrologer's worked timing for 2 known events as golden tests for `kp.timing` | Astrologer |
| G20 | Moon within 1″ | Bundle the Swiss `.se1` files and switch from Moshier (`03`) | Licence decision (G22) |

## Phase 4: hosting and owner decisions
| ID | What | How |
|---|---|---|
| G21 | **A link clients can open** | **Quick demo:** a temporary tunnel (`cloudflared tunnel --url http://localhost:3000`). The laptop must stay on while clients use it. **Proper:** one Render web service. Build `web/dist`, start uvicorn on 8001 and `node gateway/server.js` on `$PORT` (with `COMPUTE_URL` set to the local Python service). Add a health check on `/api/health`. Nothing is pushed or deployed without the owner's go-ahead |
| G22 | Swiss Ephemeris licence | Serving it publicly falls under AGPL: either publish the source, or buy the professional licence. This must be decided before G21 "proper" |
| G23 | Is v1 live? | If it is, hotfix B1–B3 (`09` §4) or take it down. v1 currently reads every chart as an Aries ascendant and an Aries Moon |
| G24 | Saved birth details | **Now:** keep the last birth details in the browser's `localStorage`, on the user's own device, with no server storage. **Later:** logins and saved profiles, once a provider and a storage decision are made |
| G25 | Unaudited v1 code | Audit `kp_engine.py` (beyond the coordinate table), `gochar_engine.py` and `lalKitabEngine/` before anything from them is reused. v2 does not depend on them today |

## Order
1. G6, G5 and G7: small.
2. G1 and G2: the answer shape changes once.
3. G3, then G4.
4. G21 quick tunnel, if the owner wants a demo link before Phase 4 is decided.
5. Phases 2 and 3 as each input arrives. Every input slots into a YAML file or a golden test, with no redesign.
