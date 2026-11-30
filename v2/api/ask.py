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
from v2.systems.parashari import vimshottari as p_dasha

_A = load_rule("ask")["data"]
EVENTS = ("marriage", "job", "child_birth")
TIMING_DAYS = 730


def topics(question: str) -> list[str]:
    q = question.lower()
    found = []
    for t in _A["order"]:
        for kw in _A["keywords"][t]:
            hit = (kw in q) if re.search(r"[^\x00-\x7f]", kw) else re.search(rf"\b{re.escape(kw)}\b", q)
            if hit:
                found.append(t)
                break
    return found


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
    b, place = req["birth"], req.get("judgment_place")
    dt, q = S.birth_utc(b), S._query(req.get("query_time"))
    say = _Say(lang, (place or b)["tz"])
    found = topics(req.get("question", ""))
    answers = []
    if not found:
        answers.append({"topic": "help", "lines": [say("no_match"), say("help"), say("not_covered")]})
        return S.envelope("ask", req, {"topics": [], "answers": answers}, ["ask.templates"])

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

    def remedy_lines() -> list[str]:
        _, _, rem = lk()
        lines = [say("remedy_line", planet=say.p(r["planet"]), house=r["house"], days=r["days"],
                     items="; ".join(r[lang])) for r in rem["personal"]]
        lines += [say("rin_remedy", rin=r["name" if lang == "en" else "name_hi"], text=r[lang]) for r in rem["family"]]
        if not lines:
            return [say("remedy_none")]
        if rem["daytime"]:
            lines.append(say("remedy_daytime", **{"from": say.when(rem["daytime"]["from"]), "to": say.when(rem["daytime"]["to"])}))
        else:
            lines.append(say("need_place"))
        return lines + [say("remedy_rules"), say("disclaimer")]

    rule_ids = ["ask.templates"]
    for t in found:
        lines: list[str] = []
        if t in EVENTS:
            base = kp_base()
            ev = say.word(t)
            ksk = kp_promise.promise(t, base["lon"], base["cusps"]["cusps"])
            nadi = kp_nadi.nadi_promise(t, base["lon"], base["cusps"]["cusps"])
            lines.append(say("event_ksk", event=ev, verdict=say.word(ksk["verdict"]), cusp=ksk["deciding_cusp"],
                             csl=say.p(ksk["csl"]), houses=_hs(ksk["csl_houses"])))
            sc = nadi["script"]
            if nadi["reason"]:
                lines.append(say("event_nadi_not_indicated", csl=say.p(nadi["csl"]), nl=say.p(sc["star_lord"]),
                                 nl_houses=_hs(sc["NL"]), event=ev))
            else:
                lines.append(say("event_nadi", verdict=say.word(nadi["verdict"]), csl=say.p(nadi["csl"]),
                                 nl=say.p(sc["star_lord"]), nl_houses=_hs(sc["NL"]), sl=say.p(sc["sub_lord"]),
                                 sl_houses=_hs(sc["SL"])))
            rule_ids += ksk["rule_ids"] + nadi["rule_ids"]
            if ksk["verdict"] not in ("promised", "mixed"):
                lines.append(say("event_no_timing"))
            elif not place:
                lines.append(say("need_place"))
            else:
                rp = kp_rp.ruling_planets(q, place, o["rp_profile"], o["node"], None, o["ayanamsha_kp"])
                tl = p_dasha.timeline(dt, base["lon"]["Moon"], 3)["mahadashas"]
                tm = kp_timing.timing(ksk, base["sig"]["houses"], ksk["group"], rp, tl, q,
                                      q + timedelta(days=TIMING_DAYS), o["ayanamsha_kp"], o["node"])
                rule_ids += tm["rule_ids"]
                if not tm["fruitful_significators"]:
                    lines.append(say("event_no_fruitful", event=ev))
                elif not tm["windows"]:
                    lines.append(say("event_no_window", days=TIMING_DAYS))
                else:
                    w = tm["windows"][0]
                    lines.append(say("event_window", dasha=say.p(w["dasha"]), bhukti=say.p(w["bhukti"]),
                                     antara=say.p(w["antara"]), **{"from": say.day(w["from"]), "to": say.day(w["to"])}))
                    if w["moon_transits"]:
                        m = w["moon_transits"][0]
                        lines.append(say("event_moon", mfrom=say.when(m["from"]), mto=say.when(m["to"]),
                                         star=say.p(m["star_lord"]), sub=say.p(m["sub_lord"])))
            _, _, rem = lk()
            n = len(rem["personal"]) + len(rem["family"])
            if n:
                lines.append(say("remedy_hint", n=n))
        elif t == "health":
            base = kp_base()
            hc = kp_promise.health_caution(base["lon"], base["cusps"]["cusps"])
            lines += [say("health_caution", cusp=e["cusp"], csl=say.p(e["csl"]), houses=_hs(e["houses"]))
                      for e in hc["evidence"]] or [say("health_ok")]
            rule_ids += hc["rule_ids"]
        elif t == "period":
            moon = chart()["grahas"]["Moon"]["longitude"]
            md, ad, pd = p_dasha.active(dt, moon, q, 3)
            lines.append(say("period", md=say.p(md["lord"]), md_end=say.day(md["end"]), ad=say.p(ad["lord"]),
                             ad_end=say.day(ad["end"]), pd=say.p(pd["lord"]), pd_end=say.day(pd["end"])))
            rule_ids.append("parashari.vimshottari")
        elif t == "today":
            g = p_gochar.chandra_gochar(chart()["grahas"]["Moon"]["longitude"], q, o["node"])
            lines.append(say("today", house=g["moon_house"], result=say.word(g["result"]), until=say.when(g["moon_in_sign_to"])))
            if g["vedha"] and g["vedha"]["cancelled"]:
                lines.append(say("today_vedha", planets=", ".join(say.p(x) for x in g["vedha"]["blocked_by"])))
            rule_ids.append("parashari.chandra_gochar")
        elif t == "rin":
            _, rn, rem = lk()
            if not rn["rins"]:
                lines.append(say("rin_none"))
            for r in rn["rins"]:
                lines.append(say("rin_line", rin=r["name" if lang == "en" else "name_hi"],
                                 triggers=", ".join(say("in_house", planet=say.p(x["planet"]), house=x["house"]) for x in r["triggers"])))
            lines += [say("rin_remedy", rin=r["name" if lang == "en" else "name_hi"], text=r[lang]) for r in rem["family"]]
            rule_ids += [r["rule_id"] for r in rn["rins"]]
        elif t == "remedy":
            lines += remedy_lines()
            rule_ids.append("lal_kitab.remedies")
        answers.append({"topic": t, "lines": lines})
    if req.get("name"):
        answers[0]["lines"].insert(0, say("greeting", name=req["name"]))
    return S.envelope("ask", req, {"topics": found, "answers": answers}, sorted(set(rule_ids)))
