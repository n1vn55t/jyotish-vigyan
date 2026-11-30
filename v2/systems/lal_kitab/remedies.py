"""M16 lal_kitab.remedies (provisional, web-sourced): remedies only for conditions that fired (docs/10 section 10.4).

Debilitated planets get personal remedies (43 days, daytime); rins get family acts (one time). Daytime is sunrise to
sunset at the CURRENT place from core.time, never the birthplace. Remedy text comes from rules/lk_remedies.yaml.
"""
from __future__ import annotations

from datetime import datetime

from v2.core.time import sunrise_sunset
from v2.rules import load_rule

_R = load_rule("lk_remedies")
_D = _R["data"]


def remedies(teva: dict, rins: dict, now: datetime | None = None, place: dict | None = None) -> dict:
    """`teva` from lal_kitab.teva, `rins` from lal_kitab.rin; `place` {lat, lon, tz} is where the remedy is done."""
    personal = []
    for p, rec in teva["planets"].items():
        if rec["status"] == "debilitated" and p in _D["debilitated"]:
            r = _D["debilitated"][p]
            personal.append({"rule_id": f"lal_kitab.remedy.debilitated.{p}", "condition": "debilitated",
                             "planet": p, "house": rec["house"], "en": r["en"], "hi": r["hi"],
                             "days": _D["rules"]["days"], "source": r["source"], "provisional": True})
    family = []
    for rin in rins["rins"]:
        r = _D["rin"][rin["rin"]]
        family.append({"rule_id": f"lal_kitab.remedy.rin.{rin['rin']}", "condition": "rin", "rin": rin["rin"],
                       "name": rin["name"], "name_hi": rin["name_hi"], "triggers": rin["triggers"], "en": r["en"], "hi": r["hi"],
                       "one_time": r["one_time"], "source": r["source"], "provisional": True})
    out = {"status": "provisional", "decision": "L12", "personal": personal, "family": family,
           "one_at_a_time": True, "order_decision": "L9", "daytime_only": True}
    if now and place:
        s = sunrise_sunset(now, place["lat"], place["lon"])
        out["daytime"] = {"from": s["sunrise"], "to": s["sunset"], "place": place}
    else:
        out["daytime"] = None
        out["daytime_reason"] = "current_place_required"
    return out
