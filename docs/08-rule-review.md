# 8. Rule review log

This is a review of docs `03`–`06` for rule errors and internal contradictions. Each problem lists what was wrong and the resolution now written into the docs. Where something was "verified", that means it was computed by a script, not reasoned out.

## KP

| # | Problem | Impact | Resolution | Where |
|---|---|---|---|---|
| K1 | "Negating houses = 12th from each group house" makes the job group (2, 6, 10, 11) negate its own house 10, which is the 12th from 11 | A job could never be promised when the CSL signifies 10 | Exclude group houses from the negating set. This reproduces Chapter 2's stated 1, 5, 9. All 9 negating sets were recomputed (verified) | `04` §4.4, D15 |
| K2 | "Deciding cusp = first house listed" contradicted the table. Foreign travel listed 3, 9, 12 but used cusp 12 | Wrong cusp tested | Deciding cusp is an explicit column; never inferred | `04` §4.4 |
| K3 | The CSL rule had no outcome when the CSL signifies neither group nor negating houses | Undefined result | Added **not promised** (Chapter 2 requires the CSL to signify the group) | `04` §4.4 |
| K4 | "Disease" was modelled as a promise event | It would show "disease promised" | Disease becomes an adverse indication with evidence, not a promise | `04` §4.4 |
| K5 | Litigation mixed "court case 3 6 11" with "success 1 6 11" | Two events conflated | Kept as separate events | `04` §4.4 |
| K6 | Retrograde rejection with mean nodes: Rahu and Ketu are always retrograde | Every RP in a node's star rejected permanently | Nodes excluded from "retrograde planet" in RP rejection and in DBA deprioritising | `04` §4.5, §4.8, D14 |
| K7 | Retrograde rule had no default | Behaviour unspecified | Default `star_or_sub` (Chapter 2) | D14 |
| K8 | Node "aspected by an RP" used no defined aspect system | Ambiguous | Uses the same aspect set as significator level E (D6) | `04` §4.5 |
| K9 | Node RP rank "directly above" its RP was presented as a rule | Unsourced claim | Marked as an engineering choice; placed after the RP; open in D5 | `04` §4.5 |
| K10 | Moon-transit scan ran over the whole DBA window | Antara windows span months, so thousands of Moon sub-intervals and meaningless ranking | Narrowing cascade: DBA → Sun → Moon → Lagna; stops without guessing if a step fails | `04` §4.6 |
| K11 | Moon transit: "sign-lord-only matches not ranked" contradicted "output ranked intervals"; the scoring and required rule overlapped | Inconsistent ranking | One qualifying rule, then an explicit 3-key ranking; sign-only intervals listed as `weak` | `04` §4.6 |
| K12 | Movable/fixed preference had no case for dual signs | Undefined | Dual → no preference, and the gap is stated | `04` §4.6 |
| K13 | The RP place could silently fall back to the birthplace | Violates `01` | Judgment place is a required input | `04` §4.5, `02`, D3 |
| K14 | Chandra gochar did not name its ayanamsha | It could use KP's by mistake | Lahiri, whole-sign from the natal Moon | `04` §4.7 |

## Astronomy

| # | Problem | Resolution | Where |
|---|---|---|---|
| A1 | Golden test compared Swiss Ephemeris with Swiss Ephemeris (circular) | Reference is JPL Horizons | `03`, `02` M1 |
| A2 | "Placidus from sidereal RAMC" is wrong: the ayanamsha is not applied to the RAMC | Tropical Placidus, then subtract the ayanamsha (`FLG_SIDEREAL`) | `03` |
| A3 | Geocentric vs topocentric not stated (the Moon differs by up to about 1°) | Geocentric | `03` |
| A4 | Example request used `node: true` while the default is mean | Example fixed to `mean` | `02` |

## Lal Kitab

| # | Problem | Resolution | Where |
|---|---|---|---|
| LK1 | Two of the 9 rins were missing; Stri rin and Nirdayi rin conflicted between sources | All rins follow one pattern: enemies of a significator in its own houses. The pattern supplied Behen rin (Moon in 3/6) and Nirdayi rin (Sun/Moon/Mars in 10/11), both confirmed by a second search, and chose between the conflicting variants | `05` §5.7, L6 |
| LK2 | Pakka ghar conflict for Jupiter (12 vs 11) | The rin pattern uses Jupiter = 2, 5, 9, 12 and Saturn = 10, 11, which corroborates the Paramarsh table | `05` §5.2, L2 |
| LK3 | Mercury maturity 32 vs 34; cycle start Saturn vs Jupiter | Maturity ages are exactly the span starts of the Saturn-first 35-year cycle, counted from Jupiter at 16 (verified). Mercury = 34. Nakshtratak's list is the same cycle written from Jupiter | `05` §5.9, L7, L8 |
| LK4 | Aspect direction unspecified | One-way as listed (L11). Documented consequence: planets in 7, 9–12 cast no aspect, so they sleep unless in a pakka ghar. Tests pin this | `05` §5.4 |
| LK5 | The varshphal sample row was attributed to year 21 with certainty | Marked as ambiguous (year 20 or 21); the argument that it is not a rotation still holds | `05` §5.8 |
| LK6 | Varshphal row orientation (natal→annual or inverse) unspecified | Must be recorded from the book's legend and tested against its worked example | `05` §5.8 |
| LK7 | Masnui with 3+ planets in a house undefined | Pairwise, no chaining (provisional) | `05` §5.6, L5 |
| LK8 | Rin remedies treated like personal remedies | Listed separately as family acts | `05` §5.7, §5.10 |
| LK9 | Remedy sunrise and sunset place unspecified | The user's current location | `05` §5.10 |

## Still open after review
D1, D2, D4–D13, L1, L3–L5, L9, L11 need the astrologer. **L10 (the 120-year table) blocks M15.**
