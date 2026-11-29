# 4. KP (Krishnamurti Paddhati) rules (M6–M10)

Ayanamsha: Krishnamurti (decision D1). Houses: Placidus (`03`). Dasha: Vimshottari only.

## 4.1 Sign, star, sub (M6) [Agreed]
- 12 signs of 30°. 27 nakshatras of 13°20′ (800′). Each nakshatra starts with its star lord in the order **Ke Ve Su Mo Ma Ra Ju Sa Me**, repeating three times from Ashwini.
- Each nakshatra splits into 9 subs. A sub's span is `800′ × years / 120`. The first sub belongs to the star lord, and the subs follow in Vimshottari order from there.
- Vimshottari years: Ke 7, Ve 20, Su 6, Mo 10, Ma 7, Ra 18, Ju 16, Sa 19, Me 17 (total 120).
- 27 × 9 = 243 subs. Six of them straddle a sign boundary and are split, giving **249 rows**. This was verified by computing the table with exact fractions: 249 rows, 6 splits, and the spans sum to exactly 360°.
- The table is **generated in code** from the rules above and never typed in. Sub-sub lords use the same split applied to the sub.
- API: `kp_coordinate(longitude) → {sign, sign_lord, star, star_lord, sub_lord, sub_sub_lord, pada}`.

## 4.2 Planet in bhava
A planet belongs to house *n* when its longitude lies between Placidus cusp *n* and cusp *n+1*. This is used for every "occupant" below.

## 4.3 Significators (M7) [Majority]
Source: the standard KSK order (AstroSage KP Chapter 2; RVA agrees).

**Houses signified by a planet P**, strongest first:
1. The house occupied by P's star lord.
2. The house occupied by P.
3. The houses owned by P's star lord.
4. The houses owned by P.

**Significators of a house H**, strongest first:
- **A:** planets in the star of occupants of H.
- **B:** occupants of H.
- **C:** planets in the star of the owner of H.
- **D:** the owner of H.
- **E (weaker):** planets conjoined with or aspecting the above. The conjunction orb and aspect set are decision D6.

Additional rules:
- **Self-strength:** if no planet is in P's star, P gives the results of its own occupation and ownership strongly (Chapter 2; RVA tip).
- **Nodes:** Rahu and Ketu act as agents. They signify, in addition to their own placement, the planets that conjoin them, the planets that aspect them, and the lord of the sign they occupy (Chapter 2; RVA). [Majority] The Four-Step text instead says nodes represent the lord of the house where they reside.
- **Node agents exclude the opposite node.** Rahu and Ketu are always 7th from each other, so each would otherwise be the other's aspecting agent in every chart. This is an engineering choice, not a sourced rule (part of D6).
- **Sub lords** are not used to *find* significators (Chapter 2). The Four-Step method uses them, so this is decision D7. The default follows KSK.

## 4.4 Cuspal sub lord promise (M8) [Majority]
For an event with house group G, the **deciding cusp** is stored explicitly per event in the table below. It is not inferred from the order of the houses.
- Compute the houses signified by the **CSL** of the deciding cusp, using the planet levels in 4.3. If the CSL is Rahu or Ketu, include the node-agency houses.
- The houses include any house of G and no negating house → **promised**.
- The houses include only negating houses → **denied**.
- The houses include both → **mixed**. The result arrives in the dasha of whichever significators are active (Chapter 2). RVA treats any negation as denial, so the handling is decision D8.
- The houses include neither → **not promised**. Chapter 2 requires the CSL to signify the group.
- **Negating houses** = the 12th from each house of G, **minus any house that is itself in G**. Without the exclusion, the job group (2, 6, 10, 11) would negate its own house 10, because 10 is the 12th from 11. With it, the rule reproduces Chapter 2's stated negation of 1, 5, 9. The negating column is computed by code, not typed in.

**House groups.** These live in `rules/kp_house_groups.yaml`, each row carrying its source.

| Event | Deciding cusp | Houses | Negating (computed) | Support |
|---|---|---|---|---|
| Marriage | 7 | 2, 7, 11 | 1, 6, 10 | Agreed |
| Job / service | 10 | 2, 6, 10, 11 | 1, 5, 9 | Majority (Chapter 2). RVA "2 6 10" is a subset; its "10 6 7" is for business, not service |
| Child birth | 5 | 2, 5, 11 | 1, 4, 10 | Majority |
| Property purchase | 4 | 4, 11, 12 | 3, 10 | Single source (RVA) |
| Foreign travel | 12 | 3, 9, 12 | 2, 8, 11 | Single source (RVA) |
| Higher education | 9 | 9, 11 (+4 optional) | 8, 10 (+3) | Single source (RVA) |
| Basic education | 4 | 4, 11 | 3, 10 | Single source (RVA) |
| Litigation success | 6 | 1, 6, 11 | 5, 10, 12 | Single source (RVA). "Court case 3 6 11" means a case *happening*, not winning it, and is a separate event |
| Good health | 1 | 1, 11 | 10, 12 | Single source (RVA) |

**Disease is not a promise event.** It is an adverse indication with no negation. Model it as: the 1st or 6th CSL signifies 6, 8 or 12 → health caution, shown with evidence. It must not be shown as "promised".

Rows marked "single source" must be signed off by the astrologer (decision D9) before M8 serves them.

## 4.5 Ruling Planets (M9)
Ruling Planets (RP) are computed for **a moment and a place**: the judgment time (KP Astro, blog), at the place where the judgment is made (decision D3). The place is a **required input** with `lat`, `lon` and an IANA `tz` (the day lord needs the civil date at that place). If it is missing, the endpoint returns an error and never silently uses the birthplace (`01`). They come from the ascendant and the Moon at that moment, plus the day lord.

**Components:**

| Key | Component | KSK 5 (Chapter 2, blog) | Extended 7 (KP Astro, RVA) |
|---|---|---|---|
| `asc_star` | Ascendant star lord | ✓ | ✓ |
| `asc_sign` | Ascendant sign lord | ✓ | ✓ |
| `moon_star` | Moon star lord | ✓ | ✓ |
| `moon_sign` | Moon sign lord | ✓ | ✓ |
| `day` | Day lord (sunrise to sunrise, at the place) | ✓ | ✓ |
| `asc_sub` | Ascendant sub lord | – | ✓ (described as a "later addition" by the blog) |
| `moon_sub` | Moon sub lord | – | ✓ |

**Strength order.** This is a [Conflict], decision D4. Both orders are config profiles:
- `ksk5`: Asc star > Asc sign > Moon star > Moon sign > Day lord (Chapter 2, blog).
- `ext7`: Asc sub > Asc star > Moon star > Asc sign > Moon sign > Moon sub > Day lord (KP Astro).

A planet holding several roles is listed once and keeps every role, so its roles count is exposed as evidence.

**Rahu and Ketu.** These are [Majority] in Chapter 2 ("Rahu and Ketu act as agents"); the exact sub-rule is decision D5. A node is added to the RP list when it:
- occupies a sign owned by an RP, or
- conjoins an RP (same sign), or
- is aspected by an RP, using the same aspect set as significator level E (D6).

When added, the node is ranked directly after the RP it represents. That placement is a provisional engineering choice, not a sourced rule (D5). The node's evidence lists which rule added it.

**Retrograde rejection** [Majority]. Discard an RP that is posited in the star (or the star or sub) of a planet that is retrograde at the judgment moment (Chapter 2). The blog limits this to the star and says retrograde RPs themselves "pose no problem". The rule is never applied for birth-time rectification. Config: `rp_retro_rule = star | star_or_sub | off`, default `star_or_sub` (Chapter 2, the B-rated source; decision D14).
- **Nodes are excluded** from "retrograde planet" in this rule. Mean Rahu and Ketu are *always* retrograde. Applied literally, every RP in a Rahu or Ketu star would be rejected permanently, and the sources clearly do not intend that.

**Additions** [single source, blog]. A strong planet conjoined with or aspecting an RP, especially one sitting in the ruling lagna, may be added. Off by default.

**Output:**
```json
{"moment": "...", "place": {...}, "profile": "ksk5",
 "lagna": {"lon": 123.45, "sign_lord": "Moon", "star_lord": "Mercury", "sub_lord": "Venus"},
 "moon":  {...}, "day_lord": "Saturn", "sunrise": "...",
 "ruling_planets": [{"planet": "Mercury", "roles": ["asc_star"], "rank": 1}, ...],
 "rejected": [{"planet": "Jupiter", "reason": "in star of retrograde Saturn"}]}
```

**How RPs are used:**
1. **Significator filter (timing):** fruitful significators = event significators ∩ RPs. Chapter 2 method 3 says "give maximum importance to the top 3" (KP Astro).
2. **DBA selection:** choose dasha, bhukti and antara whose lords are fruitful significators.
3. **Transit fine-tuning:** see 4.6.
4. **Birth-time rectification:** match the RPs at judgment to the natal lagna's sign, star and sub. This comes later, after M18.

## 4.6 Moon transit (Chandra gochar) timing in KP (M10)
After the DBA window is found, the event date is narrowed by transits of fast points over the zodiac points "owned" by the fruitful significators and RPs.

**Horizon ladder** [Majority]:

| Expected within | Transiting point | Source |
|---|---|---|
| Hours (same day) | Ascendant (Lagna) | Chapter 2, blog |
| Days, up to about a month | **Moon** | Chapter 2, blog |
| Within a year | Sun | Chapter 2, blog |
| Years | Jupiter | Blog only (decision D10) |

**Cascade.** The ladder is applied as a narrowing cascade, never by scanning the Moon across a multi-year dasha window:
1. DBA window (antara level, from 4.8).
2. The Sun inside that window, through the sign or star of a fruitful significator. This gives a window of about a month.
3. The Moon inside the Sun window. This gives a window of hours to about a day.
4. Optionally, the Lagna inside the Moon window. This gives a window of minutes.

If a step finds no match, the cascade stops and returns the last window with `narrowed_to: "sun"` (or `"dba"`). It never widens or guesses.

**Moon-transit algorithm.** This is fully computed and has no static output.
1. Inputs: the window [t0, t1] from the Sun step, the fruitful significator set S (ranked), and the RP set R for the judgment moment.
2. Step the Moon through [t0, t1]. It moves about 13°20′ a day, so one sub lasts from minutes to a few hours. At each change of the Moon's **sign lord, star lord or sub lord**, solve for the exact crossing instant (bisection on longitude to within 1 second).
3. **Qualifying interval:** star lord ∈ S **and** sub lord ∈ S ∪ R. Intervals that fail this test are dropped. Intervals matching only the sign lord are listed separately as `weak`, without a rank.
4. **Rank** qualifying intervals by:
   - first, whether the sub lord is in R (the blog: "when the Moon transits in any one of sub lord's duration who is a strong R.P., the event matter takes place");
   - then, the number of lords in S ∪ R;
   - then, the RP rank of the sub lord.
5. Optional confirmation, the "coincidence" rule from the blog: the ascendant at that instant in a sign or star of a fruitful significator. Judgment ascendant movable → prefer the earliest window; fixed → the latest; dual → no preference (the source does not cover dual signs).
6. Output the ranked intervals with exact start and end times and the evidence of which lords matched.

## 4.7 Classical Chandra gochar (M11, Parashari) [Majority]
This is reported alongside KP, not mixed into it. The Moon's transit house is counted from the **natal Moon sign**, whole-sign, **Lahiri**. KP ayanamsha is not used here, because this is a Parashari rule.
- **Favourable houses:** 1, 3, 6, 7, 10, 11.
- **Vedha pairs** (favourable ↔ obstructing): 1↔5, 3↔9, 6↔12, 7↔2, 10↔4, 11↔8. A favourable result is cancelled if another planet transits the paired vedha house at the same time. Mercury does not cause vedha to the Moon.
- **Chandrashtama:** Moon in the 8th from the natal Moon. Flag the interval with exact start and end times. Some sources call it milder in Krishna paksha; that softening is not applied unless decided (D11).
- Chandra bala (a muhurta table) uses a different house set and is not the same thing. Do not merge the two.

## 4.8 Timing output (M10)
Layering: `kp.timing` takes the dasha timeline (nested `{lord, start, end, sub}` to at least 3 levels) as an argument. The API layer builds it from `parashari.vimshottari` and passes it in, because systems must not import each other (`02`).

```json
{"event": "marriage", "promise": "promised",
 "fruitful_significators": ["Venus", "Moon", "Mercury"],
 "windows": [{"dasha": "Venus", "bhukti": "Moon", "antara": "Mercury",
              "from": "...", "to": "...",
              "moon_transits": [{"from": "...", "to": "...", "sign_lord": "...", "star_lord": "...", "sub_lord": "...", "matches": 3}]}],
 "rule_ids": ["kp.csl_promise.marriage", "kp.rp.ksk5", "kp.moon_transit.v1"]}
```
Retrograde significators: a DBA period whose lord is retrograde at the start of that period is deprioritised, as in the Four-Step example. Nodes are excluded, for the same reason as in 4.5. Off unless decision D12 enables it.
