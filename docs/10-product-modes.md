# 10. Product: two user types, chat, KP-Nadi, remedies (demo scope)

Decided with the owner on 2026-11-30. This extends `02` (modules) and `05` §5.10 (remedies).

## 10.1 Users
| Type | Who | What they see |
|---|---|---|
| **Simple** | Does not know astrology | A chat. They type a question in Hindi or English and get a short answer built from their chart |
| **Advanced** | Knows Jyotish, KP, Lal Kitab | The full tabs: Kundli, Divisional, KP (KSK and Nadi), Lal Kitab, Timing |

Both use the same form: **name**, birth date, birth time, birthplace, and the **current place** (needed for Ruling Planets, timing and remedy times). The name is shown in the page and the chat. It is not used in any calculation.

## 10.2 Chat (Simple mode): rule-based, no AI
Decision: no LLM. The chat is deterministic, free and runs entirely on the compute service.

1. **Topic detection.** The question is matched against keyword lists (Hindi in Devanagari, Hinglish and English) stored in `rules/ask.yaml`. Topics:

| Topic | Answers with |
|---|---|
| `marriage`, `job`, `child_birth` | KP (KSK) promise and KP-Nadi promise for the event, the next timing window (DBA and best Moon transit) when promised, and the Lal Kitab remedies that fired |
| `health` | KP health caution with its evidence; debilitated planets |
| `period` | The running dasha (MD, AD, PD) with end dates |
| `today` | Today's Chandra gochar from the natal Moon, with until-when |
| `rin` | The rins present and their family remedies |
| `remedy` | Every remedy that fired, with daytime window and 43-day rule |
| `help` | The list of topics it can answer (also used when nothing matched) |

2. **Answer text.** Every sentence is a template from `rules/ask.yaml`, filled only with computed values (`01`: "text templates may only be filled with computed values"). Nothing is written that is not derived from the chart.
3. **More than one topic** in a question: answer each, in the order above.
4. **No match:** say so and list the topics. Never guess.
5. Each answer carries the same evidence envelope as the other endpoints, so an advanced reader can check it.

Not covered by any rule set yet, so the chat says so rather than inventing: money/wealth, property, foreign travel, education, litigation (single-source KP rows not approved, D9), compatibility (matching is after M18).

## 10.3 KP-Nadi (new, M8b) [Majority, provisional]
The owner asked for "KP Nadi". v1's `kp_nadi_engine.py` used the Nadi 3-step script but scored it with invented weights (0.15/0.50/0.35, a 65% threshold). Those are forbidden by `01` and are **not** carried over.

**What the sources agree on** (Paramarsh, Jagannath Hora, AjmerAstro; C-rated): a planet gives the results of its **star lord**; the **sub lord** decides whether those results happen.

**Script of a planet P:** three house sets, each = houses the planet occupies (Placidus) plus houses it owns (cusp-sign lordship):
- `P`: the planet itself,
- `NL`: its star lord,
- `SL`: its sub lord.

**Nadi promise for an event** (same house groups and negating houses as `04` §4.4):
1. Take the CSL of the deciding cusp and build its script.
2. The matter is **indicated** if `NL` houses (star lord of the CSL) contain a group house.
3. The verdict comes from the `SL` houses (sub lord of the CSL), with the same four outcomes as KSK: promised / denied / mixed / not promised.
4. If the matter is not indicated by `NL`, the verdict is `not_promised` whatever `SL` shows, and the evidence says why.

Shown **next to** the KSK verdict, never merged into one number. Where they disagree, both are shown. Hit Theory (angular aspects with orbs) is not built: no source gives a rule without a score. Decision D18 records this.

## 10.4 Remedies (M16, demo version) [provisional, web-sourced]
Decision: for the demo, remedies come from web sources, each stored with its URL and tagged **provisional: to be verified against the 1952 book** (decision L12). They are replaced by book text when it arrives.

**When a remedy is offered** (only when its condition fires, `05` §5.10):

| Condition | Remedy set | Source |
|---|---|---|
| Planet in its Lal Kitab debilitated house (`05` §5.3) | per planet: Sun 7, Moon 8, Mars 4, Mercury 12, Jupiter 10, Venus 6, Saturn 1 | AstroSage Lal Kitab planet pages |
| Rin present (`05` §5.7) | per rin, a **family act** | instaastro, astrologyrays (agree on the act) |

- Sleeping planets get **no** remedy: no source gives an awakening rule (`05` §5.5).
- Items that are medical or unclear (e.g. AstroSage's "red medicine" for Venus in 6) are left out.
- **Timing:** daytime only. The window is today's sunrise to sunset at the **current place** (`core.time`). Duration 43 days without a break, unless the remedy is one-time.
- **One at a time.** The order between several remedies is decision L9 (open). Until decided, personal remedies are listed in teva order and the UI says to do one at a time; rin remedies are listed separately as family acts.
- Every remedy shows the disclaimer from `05` §5.10.

## 10.5 API additions
- `POST /ask` `{birth, query_time, judgment_place, name?, lang: "hi"|"en", question}` → `{topics, answers: [{topic, lines: [...]}], evidence}`.
- `/kp` gains `nadi_promise` per served event and the Nadi script per planet.
- `/lal-kitab` `remedies` becomes `{status: "provisional", personal: [...], family: [...], daytime: {...}}` when `judgment_place` is given; without it the daytime window is omitted and the reason given.
- `name` is accepted on every endpoint and ignored by the calculations.
