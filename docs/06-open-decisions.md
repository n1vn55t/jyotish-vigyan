# 6. Open decisions

Sources disagree on each point below. Each is built as a config option with the listed default. **Status:**
- **Open:** waiting for the astrologer.
- **Resolved:** settled by derivation or by consistency between sources (see `08-rule-review.md`). The astrologer may still override it.
- **Blocking:** the module cannot be built without it.

A module may not ship to clients while one of its decisions is Open or Blocking.

| ID | Module | Question | Default | Status | Basis |
|---|---|---|---|---|---|
| D1 | M1, M6 | KP ayanamsha: `KRISHNAMURTI` or `KRISHNAMURTI_VP291` | `KRISHNAMURTI` | Open | Swiss Ephemeris docs: closer to KSK's table; VP291 is about 1′ higher |
| D2 | M0 | Sunrise: upper limb + refraction, or disc centre | upper limb + refraction | Open | Match the astrologer's panchang |
| D3 | M9 | RP place | judgment place, required input | Resolved | KP: RPs of the judgment moment; `01` forbids a silent fallback |
| D4 | M9 | RP set and order: `ksk5` / `ext7` | `ksk5` | Open | Chapter 2 and the blog vs KP Astro |
| D5 | M9 | Node inclusion rule and rank in RPs | any of sign / conjunction / aspect; ranked after the represented RP | Open | Rank is an engineering choice, unsourced |
| D6 | M7, M9 | Aspect set and conjunction orb (level E; node rule) | Vedic full-sign aspects (nodes 7th only); same-sign conjunction; opposite node never a node's agent | Open | Only Four-Step gives an orb (3°20′). Node aspects differ between sources. Set in `rules/kp_aspects.yaml` (tagged Conflict) |
| D7 | M7 | Sub lord used in finding significators | no (KSK) | Open | Standard text |
| D8 | M8 | CSL signifies both the group and negating houses | mixed, both shown | Open | Chapter 2 vs RVA |
| D9 | M8 | Single-source house groups (property, foreign travel, higher and basic education, litigation, good health, wealth) | **served, labelled single-source and provisional** (owner decision 2026-11-30); astrologer sign-off still pending | Open | RVA only; wealth from KP learner notes and Jagannath Hora |
| D10 | M10 | Jupiter transit for multi-year timing | off | Open | Blog only |
| D11 | M11 | Chandrashtama softening in Krishna paksha | off | Open | Weakly sourced |
| D12 | M10 | Deprioritise DBA periods of retrograde lords (nodes excluded) | off | Open | Single worked example |
| D13 | M1 | Rahu: true or mean node | mean | Open | Confirm with reference software |
| D14 | M9 | Retrograde rejection scope | `star_or_sub`, nodes excluded | Resolved | Chapter 2 (B source); node exclusion follows from nodes always being retrograde |
| D15 | M8 | Negating houses | 12th from each group house, minus group houses | Resolved | Reproduces Chapter 2's job negation 1, 5, 9 |
| D16 | M3 | Divisional charts in scope: D1, D2, D3, D4, D7, D9, D10, D12, D16, D20, D24 (the v1 set); formulas checked against BPHS ch.6 itself; D30, D40, D45, D60 left out | v1 set | Open | No source text read; formulas match standard BPHS from memory only (`rules/vargas.yaml` is tagged Majority) |
| D17 | M5 | Dasha year length: 365.25 days (default), 360, or 365.2422 | 365.25 | Open | A convention; software differs by days over a life. Set in `rules/vimshottari.yaml` |
| D18 | M8b | KP-Nadi promise: matter indicated by the CSL's star lord, verdict from its sub lord; scripts use occupation + ownership; Hit Theory not built | as stated in `10` §10.3 | Open | C-rated sources agree only on star lord = matter, sub lord = decides |
| D19 | M17c | Which KP method leads the plain headline when KSK and KP-Nadi differ | KSK leads; Nadi stays in details; a line says the methods differ | Open | KSK is the main method in `04`; astrologer to confirm (`11` G14) |
| D20 | M17d | Link a coming KP period that works against a matter to the Lal Kitab remedy of its lords in their teva houses (no source joins the two systems) | on, labelled "Lal Kitab remedy for the planet running this period" | Open | Product decision; astrologer to confirm (`12` section 12.3.4) |
| L1 | M12 | Teva house = house from ascendant | house from ascendant | Open (confirm) | Standard practice |
| L2 | M12 | Pakka ghar of Mercury, Jupiter, Saturn | Paramarsh table | Resolved | Corroborated by the rin pattern |
| L3 | M12 | Rahu and Ketu exalted and debilitated houses | none until sourced | Open | Sources vary |
| L4 | M13 | Aspects from houses 2 and 8; v1's extra aspects | Agreed rows only | Open | Avoid unsourced aspects |
| L5 | M13 | Full masnui list; 3+ planets in a house | 5 possible pairs; pairwise, no chaining | Open | Book needed |
| L6 | M14 | Rin triggers | 9-row table in `05` §5.7 | Resolved (sign-off) | All 9 fit one structural pattern |
| L7 | M14 | Mercury maturity age | 34 | Resolved | Derived from the 35-year cycle |
| L8 | M14 | 35-year cycle start | Saturn at age 1 | Resolved | Same cycle as Nakshtratak's; maturity ages match |
| L9 | M16 | Order of remedies when several fire | astrologer to decide | Open | No source |
| L10 | M15 | 120-year varshphal table and its orientation | digitise from the book | **Blocking** | No reliable online copy |
| L12 | M16 | Remedy text for the demo comes from web sources (AstroSage; instaastro and astrologyrays), tagged provisional | web-sourced, provisional | Open | Owner decision 2026-11-30; replace with 1952 book text |
| L13 | M15b | Lal Kitab 35-year planet cycle (Saturn 6, Rahu 6, Ketu 3, Jupiter 6, Sun 2, Moon 1, Venus 3, Mars 6, Mercury 2) | not built | Open | One source (astromitra); needs the book |
| L14 | M15b | Convention for "Nth year of life": the year from age N-1 to age N | N-1 to N | Open | Sources say "22nd year" without defining it |
| L15 | M16c | Lal Kitab house for each area of life (marriage, job, property, travel, education, court, health) | none; practices follow the KP deciding and period planets | Open | Three sources conflict (`12` section 12.7); needs the 1952 book |
| L11 | M13 | Aspect direction | one-way, as listed | Open | Majority teaching; affects sleeping planets |

## Inputs needed from the client or astrologer
1. Access to the 1952 Lal Kitab, or a trusted scan, for L3–L5, L10 and L11.
2. Printouts from KP software for 3 test charts, to fix D1, D4–D8 and D13.
3. The panchang they follow, for D2.
4. A Swiss Ephemeris licensing decision (see `02`).
5. Whether v1 is live for clients. If it is, the three bugs in `09` §4 need a hotfix or v1 should be taken offline. This does not affect v2.
