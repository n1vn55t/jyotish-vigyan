"""/ask: rule-based chat for non-expert users (docs/10 section 10.2). No AI, no free text of its own.

Topics come from keyword lists and every sentence is a template from rules/ask.yaml filled with computed values.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from v2.api import service as S
from v2.rules import load_rule
from v2.systems.kp import nadi as kp_nadi
from v2.systems.kp import promise as kp_promise
from v2.systems.kp import ruling_planets as kp_rp
from v2.systems.kp import timing as kp_timing
from v2.systems.lal_kitab import remedies as lk_rem
from v2.systems.lal_kitab import rin as lk_rin
from v2.systems.lal_kitab import teva as lk_teva
from v2.systems.parashari import chart as p_chart
from v2.systems.parashari import gochar as p_gochar
from v2.systems.parashari import panchang as p_pan
from v2.systems.parashari import vimshottari as p_dasha

_A = load_rule("ask")["data"]
_SIGNS = load_rule("signs")["data"]
EVENTS = tuple(e for e in S.SERVED_EVENTS if e != "good_health")  # good_health is the health topic
TIMING_DAYS = 730
POSITIVE = ("promised", "mixed")
FOLLOWABLE = [t for t in _A["order"] if t != "help"]


def _has(q: str, keywords) -> bool:
    return any((kw in q) if re.search(r"[^\x00-\x7f]", kw) else re.search(rf"\b{re.escape(kw)}\b", q) for kw in keywords)


def topics(question: str) -> list[str]:
    q = question.lower()
    found = [t for t in _A["order"] if _has(q, _A["keywords"][t])]
    if not found:  # weak words (samay, waqt) only count when nothing else matched
        found = [t for t, kws in _A["weak"].items() if _has(q, kws)]
    if len(found) > 1 and "help" in found:
        found.remove("help")
    return found


def uncovered(question: str) -> list[str]:
    q = question.lower()
    return [t for t, kws in _A["uncovered"].items() if _has(q, kws)]


class _Say:
    def __init__(self, lang: str, tz: str):
        self.lang, self.tz = lang, ZoneInfo(tz)
        self.t, self.w = _A["templates"][lang], _A["words"][lang]

    def __call__(self, key: str, **v) -> str:
        return self.t[key].format(**v)

    def p(self, planet: str) -> str:
        return self.w["planets"].get(planet, planet)

    def word(self, key: str) -> str:
        return self.w.get(key, key)

    def plain(self, verdict: str) -> str:
        return self.w["plain"][verdict]

    def day(self, dt: datetime) -> str:
        return dt.astimezone(self.tz).strftime(_A["date_format"])

    def when(self, dt: datetime) -> str:
        return dt.astimezone(self.tz).strftime(_A["datetime_format"])


def _hs(houses) -> str:
    return ", ".join(str(h) for h in houses) or "–"


def ask(req: dict) -> dict:
    return S._wrap(_ask, req)


def _ask(req: dict) -> dict:
    o = S._opts(req.get("options"))
    lang = req.get("lang", "hi")
    if lang not in ("hi", "en"):
        raise S.ApiError("lang must be 'hi' or 'en'")
    ctx = req.get("context_topics") or []
    if any(t not in FOLLOWABLE for t in ctx):
        raise S.ApiError(f"context_topics must be from {FOLLOWABLE}")
    b, place = req["birth"], req.get("judgment_place")
    dt, q = S.birth_utc(b), S._query(req.get("query_time"))
    say = _Say(lang, (place or b)["tz"])
    question = req.get("question", "")
    found, unc, followup = topics(question), uncovered(question), False
    if "matching" in unc and "kundli" in found:
        found.remove("kundli")  # "kundli milan" is matching, not a chart summary
    if not found and not unc and ctx and _has(question.lower(), _A["followup"]):
        found, followup = [t for t in _A["order"] if t in ctx], True
    answers = []
    if not found and not unc:
        answers.append({"topic": "help", "summary": [say("no_match"), say("help")], "details": [say("not_covered")]})
        return S.envelope("ask", req, {"topics": [], "followup": False, "answers": answers}, ["ask.templates"])

    cache: dict = {}

    def kp_base():
        cache.setdefault("kp", S._kp_base(dt, b, o))
        return cache["kp"]

    def lk():
        if "lk" not in cache:
            tv = lk_teva.teva(dt, b["lat"], b["lon"], o["node"])
            ph = {p: v["house"] for p, v in tv["planets"].items()}
            rn = lk_rin.rins(ph)
            cache["lk"] = (tv, rn, lk_rem.remedies(tv, rn, q, place))
        return cache["lk"]

    def chart():
        cache.setdefault("chart", p_chart.build_chart(dt, b["lat"], b["lon"], o["node"], vargas=("D1",)))
        return cache["chart"]

    def name_of(rec) -> str:
        return rec["name" if lang == "en" else "name_hi"]

    def remedy_parts():
        """(summary lines, detail lines) for the personal and family remedies that fired."""
        _, _, rem = lk()
        if not (rem["personal"] or rem["family"]):
            return [say("remedy_none")], []
        n = len(rem["personal"]) + len(rem["family"])
        summ = [say("headline_remedy_list", n=n)]
        summ += [say("remedy_do", planet=say.p(r["planet"]), days=r["days"], items="; ".join(r[lang])) for r in rem["personal"]]
        summ += [say("rin_remedy", rin=name_of(r), text=r[lang]) for r in rem["family"]]
        summ.append(say("remedy_daytime", **{"from": say.when(rem["daytime"]["from"]), "to": say.when(rem["daytime"]["to"])})
                    if rem["daytime"] else say("need_place"))
        summ += [say("remedy_rules"), say("disclaimer")]
        det = [say("remedy_line", planet=say.p(r["planet"]), house=r["house"], days=r["days"], items="; ".join(r[lang]))
               for r in rem["personal"]]
        return summ, det

    rule_ids = ["ask.templates"]
    for t in found:
        s: list[str] = []   # plain sentences, shown first
        d: list[str] = []   # the technical lines behind them
        extra: dict = {}
        if t in EVENTS:
            base = kp_base()
            ev = say.word(t)
            ksk = kp_promise.promise(t, base["lon"], base["cusps"]["cusps"])
            nadi = kp_nadi.nadi_promise(t, base["lon"], base["cusps"]["cusps"])
            s.append(say("headline_event", event=ev, plain=say.plain(ksk["verdict"])))
            if ksk["provisional"]:
                s.append(say("provisional_event"))
            d.append(say("event_ksk", event=ev, verdict=say.word(ksk["verdict"]), cusp=ksk["deciding_cusp"],
                         csl=say.p(ksk["csl"]), houses=_hs(ksk["csl_houses"])))
            sc = nadi["script"]
            if nadi["reason"]:
                d.append(say("event_nadi_not_indicated", csl=say.p(nadi["csl"]), nl=say.p(sc["star_lord"]),
                             nl_houses=_hs(sc["NL"]), event=ev))
            else:
                d.append(say("event_nadi", verdict=say.word(nadi["verdict"]), csl=say.p(nadi["csl"]),
                             nl=say.p(sc["star_lord"]), nl_houses=_hs(sc["NL"]), sl=say.p(sc["sub_lord"]),
                             sl_houses=_hs(sc["SL"])))
            rule_ids += ksk["rule_ids"] + nadi["rule_ids"]
            extra["agreement"] = "agree" if (ksk["verdict"] in POSITIVE) == (nadi["verdict"] in POSITIVE) else "differ"
            if ksk["verdict"] not in POSITIVE:
                d.append(say("event_no_timing"))
            elif not place:
                s.append(say("need_place"))
            else:
                rp = kp_rp.ruling_planets(q, place, o["rp_profile"], o["node"], None, o["ayanamsha_kp"])
                tl = p_dasha.timeline(dt, base["lon"]["Moon"], 3)["mahadashas"]
                tm = kp_timing.timing(ksk, base["sig"]["houses"], ksk["group"], rp, tl, q,
                                      q + timedelta(days=TIMING_DAYS), o["ayanamsha_kp"], o["node"])
                rule_ids += tm["rule_ids"]
                if not tm["fruitful_significators"] or not tm["windows"]:
                    s.append(say("headline_no_when", days=TIMING_DAYS))
                    d.append(say("event_no_fruitful", event=ev) if not tm["fruitful_significators"]
                             else say("event_no_window", days=TIMING_DAYS))
                else:
                    w = tm["windows"][0]
                    s.append(say("headline_when", **{"from": say.day(w["from"]), "to": say.day(w["to"])}))
                    d.append(say("event_window", dasha=say.p(w["dasha"]), bhukti=say.p(w["bhukti"]),
                                 antara=say.p(w["antara"]), **{"from": say.day(w["from"]), "to": say.day(w["to"])}))
                    if w["moon_transits"]:
                        m = w["moon_transits"][0]
                        d.append(say("event_moon", mfrom=say.when(m["from"]), mto=say.when(m["to"]),
                                     star=say.p(m["star_lord"]), sub=say.p(m["sub_lord"])))
            if extra["agreement"] == "differ":
                s.append(say("methods_differ"))
            _, _, rem = lk()
            n = len(rem["personal"]) + len(rem["family"])
            if n:
                s.append(say("headline_remedy", n=n))
        elif t == "health":
            base = kp_base()
            tv, _, _ = lk()
            hc = kp_promise.health_caution(base["lon"], base["cusps"]["cusps"])
            weak = [(p, v["house"]) for p, v in tv["planets"].items() if v["status"] == "debilitated"]
            s.append(say("headline_health_caution" if hc["caution"] else "headline_health_ok"))
            if weak:
                s.append(say("headline_health_weak", n=len(weak)))
            d += [say("health_caution", cusp=e["cusp"], csl=say.p(e["csl"]), houses=_hs(e["houses"]))
                  for e in hc["evidence"]] or [say("health_ok")]
            d += [say("health_debilitated", planet=say.p(p), house=h) for p, h in weak]
            rule_ids += hc["rule_ids"] + ["lal_kitab.exaltation"]
        elif t == "period":
            moon = chart()["grahas"]["Moon"]["longitude"]
            md, ad, pd = p_dasha.active(dt, moon, q, 3)
            s.append(say("headline_period", md=say.p(md["lord"]), md_end=say.day(md["end"]), ad=say.p(ad["lord"]),
                         ad_end=say.day(ad["end"])))
            d.append(say("period", md=say.p(md["lord"]), md_end=say.day(md["end"]), ad=say.p(ad["lord"]),
                         ad_end=say.day(ad["end"]), pd=say.p(pd["lord"]), pd_end=say.day(pd["end"])))
            rule_ids.append("parashari.vimshottari")
        elif t == "today":
            g = p_gochar.chandra_gochar(chart()["grahas"]["Moon"]["longitude"], q, o["node"])
            s.append(say("headline_today", result=say.word(g["result"]), until=say.when(g["moon_in_sign_to"])))
            d.append(say("today", house=g["moon_house"], result=say.word(g["result"]), until=say.when(g["moon_in_sign_to"])))
            if g["vedha"] and g["vedha"]["cancelled"]:
                d.append(say("today_vedha", planets=", ".join(say.p(x) for x in g["vedha"]["blocked_by"])))
            rule_ids.append("parashari.chandra_gochar")
        elif t == "rin":
            _, rn, rem = lk()
            if not rn["rins"]:
                s.append(say("rin_none"))
            else:
                s.append(say("headline_rin", n=len(rn["rins"]), names=", ".join(name_of(r) for r in rn["rins"])))
                s += [say("rin_remedy", rin=name_of(r), text=r[lang]) for r in rem["family"]]
                s.append(say("disclaimer"))
            d += [say("rin_line", rin=name_of(r), triggers=", ".join(say("in_house", planet=say.p(x["planet"]), house=x["house"])
                                                                for x in r["triggers"])) for r in rn["rins"]]
            rule_ids += [r["rule_id"] for r in rn["rins"]]
        elif t == "remedy":
            s, d = remedy_parts()
            rule_ids.append("lal_kitab.remedies")
        elif t == "kundli":
            c = chart()
            asc, moon = c["ascendant"], c["grahas"]["Moon"]
            names = _SIGNS["names_hi" if lang == "hi" else "names_en"]
            nak = moon["nakshatra"]["name_hi" if lang == "hi" else "name_en"]
            md = p_dasha.active(dt, moon["longitude"], q, 3)[0]
            s += [say("kundli", lagna=names[asc["sign"] - 1], moon=names[moon["sign"] - 1], nak=nak,
                      md=say.p(md["lord"]), md_end=say.day(md["end"])), say("see_advanced")]
            d.append(say("kundli_detail", lagna=names[asc["sign"] - 1], lagna_deg=round(asc["degree_in_sign"], 2),
                         moon=names[moon["sign"] - 1], moon_deg=round(moon["degree_in_sign"], 2), nak=nak,
                         pada=moon["nakshatra"]["pada"], nl=say.p(moon["nakshatra"]["lord"])))
            rule_ids += ["parashari.signs", "parashari.nakshatras", "parashari.vimshottari"]
        elif t == "panchang":
            at = place or b
            pn = p_pan.panchang(q, at["lat"], at["lon"], at["tz"])
            s.append(say("panchang", tithi=pn["tithi"]["name"], paksha=say.word(pn["tithi"]["paksha"]),
                         nak=pn["nakshatra"]["name_hi" if lang == "hi" else "name_en"], yoga=pn["yoga"]["name"],
                         vara=say.p(pn["vara"]["lord"])))
            if not place:
                s.append(say("need_place"))
            d += [say("panchang_detail", tithi_end=say.when(pn["tithi"]["ends"]), nak_end=say.when(pn["nakshatra"]["ends"]),
                      yoga_end=say.when(pn["yoga"]["ends"]), karana=pn["karana"]["name"],
                      sunrise=say.when(pn["vara"]["sunrise"]), sunset=say.when(pn["vara"]["sunset"])),
                  say("panchang_caveat")]
            rule_ids.append("parashari.panchang")
        elif t == "help":
            s.append(say("help"))
            d.append(say("not_covered"))
        answers.append({"topic": t, "summary": s, "details": d, **extra})
    for u in unc:
        answers.append({"topic": "not_covered", "summary": [say("not_covered_topic", topic=say.w["uncovered"][u])],
                        "details": [say("help")]})
    if req.get("name"):
        answers[0]["summary"].insert(0, say("greeting", name=req["name"]))
    return S.envelope("ask", req, {"topics": found, "followup": followup, "answers": answers}, sorted(set(rule_ids)))
