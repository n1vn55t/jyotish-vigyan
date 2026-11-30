# 12. Research: prediction (past, present, future), KP exact dates, Lal Kitab remedies for coming periods

Researched 2026-11-30 for the owner's request:
1. Two views: a **full kundli**, and a **prediction tab** covering past, present and future.
2. KP **exact date** of events.
3. **Lal Kitab remedies** for the good and bad things that are coming: what to do and how.

**Update (2026-11-30, later):** the owner asked for all areas, so the six single-source KP events and **wealth** (2nd cusp; houses 2-6-10-11 from KP learner notes and Jagannath Hora's wealth page) are now served, labelled provisional (D9). `/predict` returns period-level windows for every area at once and the Sun and Moon refinement is asked per area through `/timing` (about 1 s each), because refining all ten took 11 s. The UI was redesigned around a grid of life areas (see `README.md` row M18).

**Status (2026-11-30): P0–P4 are built** (`11` Phase 1 plus this plan; see `README.md` rows M16b and M17d). The 35-year cycle (L13), varshphal (L10), the other 6 events (D9) and Jupiter/Saturn transits (D10) are not built.

Every claim below names its source. Reliability uses the `sources.md` scale: A = original text, B = established teacher or tutorial, C = practitioner site. Nothing here is built yet. §12.6 is the build plan.

---

## 12.1 What is wrong in the current build (verified)
- **Timing tab fails for about 1 chart in 4.** I ran 40 random births through every endpoint. `/chart`, `/kp`, `/lal-kitab` and `/ask` returned 200 for all 40. `/timing` returned **422 for 10 of 40**: "TimingError: no timing for an event the CSL does not promise". The UI shows this as an error. It should be a normal answer: "not promised, so no date".
  - Fix: `/timing` returns `{promise: "not_promised" | "denied", windows: [], reason: "not_promised"}`.
- **The demo has no "prediction" view.** Advanced mode shows the chart. Simple mode answers one question at a time. Nothing shows a life timeline (past, present, future), which is what the owner asked for.
- **Remedies cover only 7 cases** (debilitated planets) plus rins. They are not linked to *when* something good or bad is coming.

---

## 12.2 KP: how a period is read, and how a date is fixed

### 12.2.1 What a dasha, bhukti or antara gives [B: AstroSage KP tutorial ch.2; Four Step Theory page]
- "The matter will fructify in the dasa, bhukti and antara of the significators of houses group." Results come from a **group** of houses, never one house.
- A period lord gives the results of the houses it signifies. The levels, strongest first:
  1. houses occupied by its star lord;
  2. the house it occupies;
  3. houses owned by its star lord;
  4. houses it owns.

  This is already built in M7 (`kp.significators`).
- **12th from a house works against that house.** Marriage is 2, 7, 11 and its detriment is 1, 6, 10. Job is 2, 6, 10, 11 and its detriment is 1, 5, 9. This is already built in M8 as "negating houses".
- **Promise first.** A period can only give what the cuspal sub lord promises. If the CSL signifies both groups, "the native will get both the results in different dasa period".
- **The sources disagree on the sub lord's role in significators.** AstroSage says "Sub doesn't play any role in the process of finding significators". Four Step Theory adds the sub lord as step 3. This is already D7 (default: no).
- **Good vs bad periods:** no source read gives a general "6, 8, 12 bad; 1, 11 good" rule. The only stated rule is the 12th-from rule above, which AstroSage says "requires some modifications". A KP-notes source (C) links 1, 6, 8, 12 to disease-proneness; this is already `health_caution`.
  - **So a period is not labelled "good" or "bad" in general.** It is labelled per matter: "activates marriage (2, 7, 11)", "works against job (1, 5, 9)", "health caution (6, 8, 12 with 1)".

### 12.2.2 Fixing the date [B: AstroSage ch.2; C: Paramarsh, Jagannath Hora]
| Step | Rule | Precision |
|---|---|---|
| 1 | Dasha, bhukti and antara lords all signify the house group (and the CSL promises it) | Months to years |
| 2 | Of those, keep the **fruitful** significators: those that are also Ruling Planets at judgment time. Order: Asc star lord, Asc sign lord, Moon star lord, Moon sign lord, day lord (Hindu day, sunrise to sunrise) | Narrows which period |
| 3 | **Sun transit** through the significators' sign, star or sub: "considered when the event is likely within a year" | About a month |
| 4 | **Moon transit**: "for pin-pointing an events up to a month" | About a day (Moon crosses a sub in 1–2 h, a star in about a day) |
| 5 | **Lagna transit**: "for predicting the event upto hour and minutes" | Hour |

Steps 1–5 are **already built** in M10 (`kp.timing`), which reports `narrowed_to` (`dba`, `sun`, `moon`, `lagna`).

**Retrograde planets** [B]:
- "The ruling planets in a star or sub of retrograde planets should be discarded". This is built as the RP rejection rule in M9.
- In a worked example, an antara of a retrograde Saturn was skipped and the next one used. This is D12, currently off.

**Not verifiable:**
- Jupiter and Saturn transits for the year (D10). No readable source gives a fixed rule; Paramarsh calls them "interpretive". They stay off.
- The KP Reader V (transits) on archive.org refused connections twice, so it could not be read.

**How exact is "exact".** In the one dated worked example (Four Step Theory page):
- The predicted window was 19-04-2001 to 18-05-2001.
- The marriage happened on 18-04-2001, **one day before** the window.
- The page also corrected its ayanamsha, which shifts dasha ends by about 13 days.

**Conclusion:** KP gives a **window** that narrows to days, sometimes hours. It does not guarantee a single date. The UI must show the window, the step it reached ("narrowed to Moon transit"), and the evidence. It must never show a bare date.

### 12.2.3 Past, present, future [C: Jagannath Hora BTR pages, kpastroapp]
- **Past = check of the birth time.** KP practitioners check birth time by testing past events: "the correct birth time produces dasha-bhukti-antara periods that match Ruling Planets across all events". In product terms, the past part of the timeline lists the periods that activated marriage, job or child. The user can see whether they match their life. If they don't, the birth time is likely off. This builds trust, and it is the KP way to verify.
- **Present** = the running dasha, bhukti and antara: which matters they activate now, and which they work against.
- **Future** = the next periods and, for each promised event, the timing window (§12.2.2).
- **House groups (consistent across sources):**

| Event | Houses |
|---|---|
| Marriage | 2, 7, 11 |
| Job | 2, 6, 10, 11 |
| Child | 2, 5, 11 |
| Health caution | 1 with 6, 8, 12 |

  The other events stay behind D9.

---

## 12.3 Lal Kitab: per-house results and remedies

### 12.3.1 Source and how far it is verified
- **AstroSage Lal Kitab planet pages** (`LKSun.asp` to `LKKetu.asp`) have a result text and a remedy list for **all 9 planets × 12 houses = 108 placements**. All 108 were read. This is the most complete public English source found.
- **Cross-check against an independent site (hindupad.com):**

| Placement | Result |
|---|---|
| Sun 7, Sun 10, Venus 7 | **Agree** |
| Mars 4, Moon 8, Mercury 12 | **Partly agree**: core items match, each site adds some |
| Saturn 1 | Surma burial and sweet milk to the banyan are confirmed by a second site in search results; that page was not read |
| Any | **No placement disagreed** |

  Other pages could not be read: vedicbirth.com is paywalled (402), and several hindupad pages are missing (404).
- **Verdict.** The AstroSage set is the common English rendering. Its core remedies recur on other sites. Support is **Majority (C)**, and it stays **provisional until checked against the 1952 book** (L12).
- **Internal conflicts on AstroSage.** Five placements have a summary line that contradicts the house text: Sun 1, Moon 6, Mercury 10, Jupiter 8, Saturn 8. The **house text** is used, and these five are listed for the astrologer.
- **Items left out:**
  - medical items ("red medicine" for Venus 6);
  - items that could harm a person or animal, or break the law: liquor poured on the ground (Saturn 11) and rum in water (Saturn 4). These are shown as "consult astrologer" rather than as instructions.

### 12.3.2 How to do a remedy
**General rules** (astromitra, C, plus the existing `05` §5.10):
- in daylight;
- 40–43 days without a break, and "if a day is missed, start the count again";
- one remedy at a time.

**Correction to the current build: "daytime only" is not universal.** Many house remedies carry their own timing, so each remedy must store its own timing:

| Remedy | Its own timing |
|---|---|
| Mars 5 | water by the bed at night, poured out in the morning |
| Mars 12 | honey first thing in the morning |
| Venus 12 | blue flowers buried at sunset |
| Moon 6 | milk by day only |
| Rahu 8, Rahu 12, Ketu 12, Jupiter 12 | at the bedside, at night |
| Sun 7, Sun 8, Mercury 12, Saturn 11 | before starting work |
| Venus 8 | **10** days, not 43 |
| Venus 11 | Saturday |

Each remedy is stored with:
- `when`: daytime / night / morning / sunset / before work / weekday;
- `days`: 43, 10 or none (ongoing conduct);
- `kind`: act / donation / conduct / avoid.

**Conduct and "avoid" items are ongoing, not 43-day acts.** Examples: "abstain from liquor", "avoid green colour".

### 12.3.3 When Lal Kitab says a planet's results arrive
**A. Planet ages** [C, two independent pages on astrobix agree]:

| Planet | Jupiter | Sun | Moon | Venus | Mars | Mercury | Saturn | Rahu | Ketu |
|---|---|---|---|---|---|---|---|---|---|
| Year of age | 16 | 22 | 24 | 25 | 28 | 34 | 36 | 42 | 48 |

In that year the planet gives the result of the house it sits in. Example: "Sun in the seventh house of 22 year old native … obstacles in the government related works". **Usable now.**

**B. The 35-year cycle** [C, one source: astromitra]:
- Periods: Saturn 6, Rahu 6, Ketu 3, Jupiter 6, Sun 2, Moon 1, Venus 3, Mars 6, Mercury 2.
- It starts at birth with Saturn and repeats at ages 35 and 70.
- It agrees with A: each special year falls inside that planet's period.
- The quality comes from the teva placement: an exalted planet makes its years good; a debilitated one makes them "a struggle that calls for remedies".
- **Single source → needs astrologer approval** (new L13).

**C. Age warnings written into the house texts** (AstroSage, per placement). Examples:
- Moon 1: do not marry or build a house between ages 24 and 27.
- Rahu 7: do not marry before 21.
- Saturn 5: no house before 48.
- Ketu 10: keep a dog after 48.

These are **dated cautions** that can be placed on the user's own timeline from the birth date.

**D. Varshphal (yearly chart).**
- **Still blocked.** The 120-year table was not found in any readable source.
- One site gives a formula (natal house + age, mod 12). Another says the table "moves whole houses" by a fixed arrangement. Those conflict, so neither is used (L10).

### 12.3.4 Linking remedies to "what is coming"
The owner asked: for the good and bad that is coming, which Lal Kitab remedy applies and how to do it. Two ways are supported by the sources:
1. **Lal Kitab's own timing** (§12.3.3 A–C). When the user is in or approaching a planet's age year or cycle period, and that planet sits in a house the source marks bad, show that planet's house remedies.
2. **Bridge from KP periods** (no source joins the two systems, so this is a product decision, new **D20**). When a coming KP period works against a matter (e.g. the bhukti lord signifies 1, 6, 10 for marriage), show the Lal Kitab remedies of that **period lord in its teva house**.
   - Default: on, labelled "Lal Kitab remedy for the planet running this period".
   - Rahu and Ketu use their own house remedies, which AstroSage provides.

---

## 12.4 What still needs the astrologer or the book
| Item | Why |
|---|---|
| L12 | Replace the 108 web remedies with the 1952 text, and settle the 5 AstroSage conflicts |
| L13 (new) | Approve the 35-year cycle (single source) |
| D20 (new) | Approve linking Lal Kitab remedies to KP period lords |
| D10, D12 | Jupiter step and the retrograde antara skip |
| L10 | Varshphal table |
| L9 | Order of remedies when several apply |

## 12.5 Sources
- AstroSage KP tutorial ch.2: https://kpastrology.astrosage.com/kp-learning-home/tutorial/chapter-2-fundamental-principles
- AstroSage Four Step Theory: https://kpastrology.astrosage.com/kp-learning-home/related-systems/four-step-theory
- Paramarsh, KP marriage timing: https://paramarsh.app/patrika/kp-astrology/kp-marriage-timing
- Jagannath Hora, KP BTR: https://jagannathhora.com/kp-birth-time-rectification-in-jagannatha-hora-the-complete-diy-guide-ruling-planets-life-events-method/
- AstroSage Lal Kitab, one page per planet: https://astrosage.com/lalkitab/LKSun.asp (also LKMoon, LKMars, LKMercury, LKJupiter, LKVenus, LKSaturn, LKRahu, LKKetu)
- hindupad (cross-check):
  - https://hindupad.com/remedies-for-sun-in-7th-house/
  - https://hindupad.com/remedies-for-sun-in-10th-house/
  - https://hindupad.com/remedies-for-venus-in-7th-house/
  - https://hindupad.com/remedies-for-mars-in-4th-house/
  - https://hindupad.com/remedies-for-moon-in-8th-house/
  - https://hindupad.com/remedies-for-mercury-in-12th-house/
- astrobix, planet special years:
  - https://astrobix.com/articles/Lal-Kitab-And-Special-Years-of-Planets.aspx
  - https://astrobix.com/lalkitabblog/11-time-of-speed-and-effects-of-planets-in-lal-kitab.html
- astromitra, Lal Kitab dasha and remedy rules:
  - https://www.astromitra.com/lal-kitab/lal-kitab-dasha.php
  - https://www.astromitra.com/lal-kitab/lal-kitab-remedies.php
- **Unreadable:**
  - KP Reader V on archive.org (connection refused);
  - vedicbirth.com (402);
  - hindupad pages for Saturn 1, Jupiter 10, Rahu 8 and Ketu 8 (404).

---

## 12.6 Build plan (after owner approval)
| # | Module | What | Tests |
|---|---|---|---|
| P0 | fix `/timing` | Unpromised events return a normal result, not 422 | The 10 failing births from §12.1 return 200 with `reason` |
| P1 | `rules/lk_house_remedies.yaml` | 108 entries: `{planet, house, nature: good/bad/mixed, result_en/hi, remedies: [{en, hi, kind, when, days}], age_cautions: [{age_from, age_to, en, hi}], source, support: Majority, provisional: true}`. The 5 conflicts are flagged | 108 keys present; each remedy has a `kind` and `when`; en and hi keys identical; no medical or harmful items |
| P2 | `lal_kitab/timing.py` | Planet age years (A), 35-year cycle (B, behind L13), age cautions (C) as dated periods from the birth date | Age years hand-checked; cycle tiles 0–105 without gaps; Saturn starts at 0 |
| P3 | `api/predict` | `POST /predict` → a timeline from birth to +5 years at bhukti and antara level. Each period gives its DBA lords, the matters it activates or works against (approved events only, and only if promised), the Lal Kitab period and age events, and the remedies (P1, via D20 and §12.3.4). Each promised event also gets its KP timing window (M10). Past, present and future are split at `query_time` | Determinism; sensitivity; the present period contains `query_time`; the past period list matches `vimshottari`; no remedy without a firing condition |
| P4 | UI | **Two tabs.** *Full Kundli*: today's Kundli, Divisional, KP and Lal Kitab sections on one page. *Prediction*: three sections (Past: "check these against your life"; Now; Coming), each period with plain sentences, the KP evidence under Details, the date window with its precision, and the Lal Kitab remedies with how and when. The chat stays inside Prediction for questions | Every component renders against real API output; no technical words in the plain lines |

**Not in this plan:**
- varshphal (L10);
- the other 6 events (D9);
- Jupiter and Saturn transit timing (D10).

---

## 12.7 Practices for good and bad outcomes, and why they are tied to KP planets, not Lal Kitab houses
Reported on 2026-11-30: a promised, a mixed and an unsupported matter all ended in the same short line, with nothing to do or avoid.

**What changed.** Every area now shows a verdict-specific heading and practices split into "What to do" and "What to avoid and keep in mind": *keep it strong* (promised), *tilt it your way* (mixed), *ease it* (denied) or *keep things steady* (not clear). The Timing tab gives a different message for each case: no support (no date given), supported but no matching period in range (with the reason: ruling planets change daily), or no fruitful planet.

**Which planets the practices are for** (`/predict` `events[ev].guide`):
- the **decider**: the cuspal sub lord, which decides the matter in KP;
- the **supporting** planets: lords of coming periods where every lord signifies the matter;
- the **obstructing** planets: lords of coming periods that signify a negating house.
Their Lal Kitab remedies come from `rules/lk_house_<Planet>.yaml` by the planet's teva house (L12 provisional). An unsupported matter shows only the decider.

**Why not "the Lal Kitab house for marriage, job, …".** Three sources were compared (AstroSage twelve-houses page, astroavastha, astrobix):

| Area | AstroSage | astroavastha | Verdict |
|---|---|---|---|
| Children | 5th | 5th | agree |
| Money | 2nd, 11th | 2nd, 11th (also 6th, 8th, 12th) | agree on 2nd and 11th |
| Marriage | not stated for any house (7th is "family affairs") | 7th | conflict |
| Job | not stated (10th is "foundation of luck") | 10th, 6th | partly |
| Home and property | not stated | 4th | conflict |
| Foreign travel | not covered | 9th, 12th | one source |
| Education | 1st, 2nd | 5th, 9th | conflict |
| Court cases | 8th ("death and justice") | 6th | conflict |
| Health | 3rd | 6th, 1st | partly |

The AstroSage text reads differently from textbook house meanings, so no area-to-house mapping was built. It would be invented. If the astrologer supplies one from the 1952 book it becomes a rules file and `guide` can add the planets in that house (new decision L15). astrobix gave only planet associations, not life areas.

**Decision D20 (extended).** Linking KP planets to Lal Kitab practices is a product decision with no source behind it; it is labelled provisional in the page and needs the astrologer's confirmation.
