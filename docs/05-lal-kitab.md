# 5. Lal Kitab rules (M12–M16)

The reference edition is the 1952 Lal Kitab (Pt. Roop Chand Joshi). Online sources disagree on many details, and no primary text was available during research. Every table below is a rule file with a `support` tag. Conflicts go to `06-open-decisions.md`.

## 5.1 Teva: the Lal Kitab chart (M12) [Majority]
- Start from the Parashari D1: Lahiri, whole-sign houses.
- Keep each planet's **house number counted from the ascendant**. Discard the signs. House 1 is always treated as Aries, house 2 as Taurus, and so on through house 12 as Pisces. This is the Kaal Purush mapping.
- Sources: Paramarsh ("keeps Aries as the first sign … regardless of the rising sign") and Nakshtratak ("the first house always stands as the Aries-place"). One reading treated the house as sign-from-Aries instead. The astrologer must confirm the house-from-ascendant reading (decision L1).
- A house's "lord" in Lal Kitab is the Kaal Purush sign lord of that house: 1 Mars, 2 Venus, 3 Mercury, 4 Moon, 5 Sun, 6 Mercury, 7 Venus, 8 Mars, 9 Jupiter, 10 Saturn, 11 Saturn, 12 Jupiter.

## 5.2 Pakka ghar (permanent houses) [Conflict on some houses]
From the Paramarsh table; its complete guide repeats it.

| Planet | Pakka ghar |
|---|---|
| Sun | 1 |
| Moon | 4 |
| Mars | 3, 8 |
| Mercury | 6, 7 (some lists: 7 only) |
| Jupiter | 2, 5, 9, 12 (some lists: 2, 5, 9, 11) |
| Venus | 7 |
| Saturn | 8, 10, 11 (some lists: 10) |
| Rahu | 12 |
| Ketu | 6 |

A planet in its pakka ghar is treated as awake. v1 used Mercury = 1, which no source supports. Decision L2.

**Corroboration.** The rin table (5.7) independently uses Jupiter's houses as exactly 2, 5, 9, 12 (Pitru rin) and Saturn's as 10, 11 (Nirdayi rin). That supports the Paramarsh rows over the "2, 5, 9, 11" variant for Jupiter. Default: the Paramarsh table.

## 5.3 Exalted and debilitated houses [Majority]
Lal Kitab maps signs onto houses through the Kaal Purush chart: Aries = house 1. Exaltation sign number then equals the house number:

| | Sun | Moon | Mars | Mercury | Jupiter | Venus | Saturn |
|---|---|---|---|---|---|---|---|
| Exalted | 1 | 2 | 10 | 6 | 4 | 12 | 7 |
| Debilitated | 7 | 8 | 4 | 12 | 10 | 6 | 1 |

Rahu and Ketu vary by source (decision L3).

## 5.4 Aspects (drishti) [Conflict on 2, 8, 9, 11, 12]

| From house | To house | Strength | Support |
|---|---|---|---|
| 1 | 7 | 100% | Agreed |
| 4 | 10 | 100% | Agreed |
| 3 | 9, 11 | 50% | Agreed |
| 5 | 9 | 50% | Agreed |
| 6 | 12 | 25% | Agreed |
| 2 | 6 (some sources: 6 and 12) | 25% | Conflict |
| 8 | 2 ("ulti" / reverse aspect) | 100% or 25% | Conflict |

v1 also had 5→11, 9→3,5, 11→3,5 and 12→6,8. These are not in the sources found. Decision L4.

**Direction** [Majority, decision L11]. Aspects are **one-way**, from the house listed on the left. The table lists only houses 1–6 casting forward, plus the single reverse ("ulti") aspect from 8. This matches the common teaching that the first half of the chart aspects the second half. So 7→1 and 10→4 do **not** exist unless the astrologer says otherwise.

**Known consequence, not a bug.** Planets in houses 7, 9, 10, 11 and 12 cast no aspect. Under 5.5 they are therefore sleeping unless they sit in a pakka ghar. Tests must assert this, so nobody "fixes" it by adding aspects.

## 5.5 Sleeping planets and houses [Majority]
Both are fully computed from 5.2 and 5.4.
- **Sleeping planet (soya grah):** a planet that casts its aspect on no other planet, because every house it aspects is empty. It is **not** sleeping if it sits in its pakka ghar.
- **Sleeping house (soya ghar):** a house with no planet in it and no aspect falling on it.
- Awakening triggers (transit, relationship, remedy) are mentioned by sources but not specified. Out of scope until a rule is supplied.

## 5.6 Masnui (artificial) planets [Majority, list incomplete]
These form when two planets share a house in the teva.

| Combination | Acts as |
|---|---|
| Sun + Venus | Jupiter |
| Mercury + Venus | Sun |
| Sun + Jupiter | Moon |
| Jupiter + Rahu | Mercury |
| Venus + Jupiter | Saturn (Ketu-like) |
| Rahu + Ketu | Venus (listed by sources, but Rahu and Ketu are always 180° apart, so this cannot occur in a natal teva; decision L5) |

The sources say more pairings exist. The full list must come from the book (decision L5).

**Three or more planets in one house.** Evaluate every pair and report each masnui formed. The planets are not chained: a masnui planet does not combine again with a third planet. No source covers chaining, so this is provisional.

## 5.7 Rin (karmic debts) (M14) [Majority, resolved by structure]
**Structure of the rule.** Every rin found has the same shape: **enemies of a significator planet, placed in that planet's own houses** (its pakka ghar or Kaal Purush houses). This pattern is used to settle conflicts between sources: the variant that fits the pattern wins.

| Rin | Significator | Trigger | Why it fits | Support |
|---|---|---|---|---|
| Pitru rin | Jupiter | Venus, Mercury or Rahu in house 2, 5, 9 or 12 | Jupiter's houses; its enemies | Majority |
| Matru rin | Moon | Ketu in house 4 | Moon's house | Majority |
| Stri rin | Venus | Sun, Moon or Rahu in house 2 or 7 | Venus's houses (Taurus = 2, Libra/pakka = 7) | Majority (mahadasha, astrologyrays). Astroshastra's "Ketu in 2" variant is dropped: it does not fit the pattern |
| Swa (self) rin | Sun | Venus, Saturn, Rahu or Ketu in house 5 | Sun's Kaal Purush house (Leo) | Majority |
| Bhai / bandhu rin | Mars | Mercury or Ketu in house 1 or 8 | Mars's houses (Aries, pakka 8) | Single source, fits pattern |
| Behen / beti rin | Mercury | Moon in house 3 or 6 | Mercury's houses (Gemini, Virgo) | Single source (rin table PDF), fits pattern |
| Nirdayi / zalimana rin | Saturn | Sun, Moon or Mars in house 10 or 11 | Saturn's houses (Capricorn, Aquarius) | Conflict: one source says 10 or 12. 10/11 fits the pattern and is chosen |
| Ajanma rin | Rahu | Sun, Venus or Mars in house 12 | Rahu's pakka ghar | Single source, fits pattern |
| Kudrati / daivik rin | Ketu | Moon or Mars in house 6 | Ketu's pakka ghar | Single source, fits pattern |

That is all **9 rins**. The pattern explains every row, which raises confidence, but it is an inference and still needs sign-off (decision L6).

- v1 used home-made conditions ("common-house-combination-v1.3"). They are replaced by this table.
- Rins come from the birth teva only; they are not repeated in the varshphal (Paramarsh).
- Rin remedies are family acts. Sources say an equal contribution is collected from blood relatives. The remedy record must say this, because it differs from personal remedies (5.10).

## 5.8 Varshphal (annual chart) (M15) [Missing data: blocked]
- Lal Kitab moves each natal planet to a new house every year using a **fixed 120-year lookup table** from the 1952 edition. The row is the running year of life, and the 12 columns give the destination house for natal houses 1–12.
- The table is **not** a simple rotation. A published sample row (for year 20 or 21; the snippet is ambiguous) is `12 2 8 5 10 3 9 4 1 11 7 6`. No rotation produces it: consecutive differences are not constant. v1 used a rotation, which is wrong.
- **Orientation must be recorded.** A row can be read as "natal house *i* → annual house *row[i]*" or the inverse. The two give different charts. The data-entry file states the orientation from the book's own legend, and a test checks one row against the book's worked example.
- One calculator notes that the printed table contains misprints in years 76 and 96. Those rows must be checked against the book's structure, and every correction logged with a reason.
- **Action:** digitise the 120 rows from the 1952 book (or a scan the astrologer trusts) into `rules/lal_kitab_varshphal.yaml`. Validation:
  - every row is a permutation of 1–12;
  - year 1 is the identity (the annual chart of year 1 equals the birth teva).
- M15 is not built until the table exists. **No placeholder.**
- Running year = completed age + 1, counted from the birthday.

## 5.9 Planet maturity and periods [Resolved by derivation]
**35-year cycle.** The cyclic order is Saturn 6, Rahu 6, Ketu 3, Jupiter 6, Sun 2, Moon 1, Venus 3, Mars 6, Mercury 2 (sum 35), starting from Saturn at age 1. So Saturn 1–6, Rahu 7–12, …, Mercury 34–35, then Saturn again from 36.
- Nakshtratak lists the same sequence starting at Jupiter. That is the same cycle written from a different point, not a conflict.

**Maturity ages are derived, not stored.** Take each planet's span start in the run that begins with Jupiter at 16. This gives Jupiter 16, Sun 22, Moon 24, Venus 25, Mars 28, Mercury 34, Saturn 36, Rahu 42, Ketu 48.
- That is exactly the published list. Verified by computation.
- So Mercury = **34**. The "32" figure comes from general Vedic lists, which are a different tradition. This closes L7 and L8.
- The code generates both the cycle and the maturity ages from the one sequence, so the two can never drift apart.

## 5.10 Remedies (M16) [Majority]
Rules the engine enforces:
- A remedy is offered **only** when a specific condition fires: a weak or debilitated planet, a sleeping planet, a rin, or a varshphal placement. The remedy record references that rule_id.
- Remedies are done in **daytime** (sunrise to sunset), using the computed local times from `core.time`.
- Duration is **40–43 consecutive days**. If a day is missed, the count restarts. Some remedies are one-time (flagged per remedy).
- **One remedy at a time.** When several fire, order them by the severity of the condition (decision L9) and show the first; the rest are queued. Rin remedies are family acts and are listed separately, because they are not personal remedies.
- **Timing comes from the user's current location.** Sunrise and sunset are computed for where the remedy is performed, not the birthplace.
- The source for this whole system is the remedy text in the book. Each remedy text is stored per (planet, house, condition) with its page reference once the book is available.
- Show the disclaimer that remedies are optional and not a substitute for medical, legal or financial advice.
