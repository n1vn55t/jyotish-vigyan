"""/predict: past, present and future periods with what each activates or works against (docs/12 section 12.2, 12.3).

Composes KP (periods, promise, timing) and Lal Kitab (placements, special years, remedies); the two systems never import
each other. Output is data and codes; the UI turns it into sentences. Nothing here is a static prediction: a period is only
labelled for a matter the chart promises, and only from the houses its lords signify.
"""
from __future__ import annotations

from datetime import date, timedelta

from v2.api import service as S
from v2.systems.kp import nadi as kp_nadi
from v2.systems.kp import promise as kp_promise
from v2.systems.kp import ruling_planets as kp_rp
from v2.systems.kp import timing as kp_timing
from v2.systems.lal_kitab import house_remedies as lk_house
from v2.systems.lal_kitab import teva as lk_teva
from v2.systems.parashari import vimshottari as p_dasha

EVENTS = ("marriage", "job", "child_birth")
YEAR = 365.25
TIMING_CAP_DAYS = 1095
POSITIVE = ("promised", "mixed")


def predict(req: dict) -> dict:
    return S._wrap(_predict, req)


def _lords(rec: dict) -> dict:
    return {"lord": rec["lord"], "from": rec["start"], "to": rec["end"]}


def _matters(lords: list[str], proms: dict, houses: dict) -> list[dict]:
    """What a period activates (every lord signifies a group house) or works against (a lord signifies a negating house)."""
    out = []
    for ev, pr in proms.items():
        group, neg = set(pr["group"]), set(pr["negating"])
        sig = {l: set(houses[l]) for l in lords}
        activates = all(sig[l] & group for l in lords)
        against = sorted({l for l in lords if sig[l] & neg}, key=lords.index)
        if activates or against:
            out.append({"event": ev, "activates": activates, "negated_by": against,
                        "houses": {l: sorted(sig[l] & (group | neg)) for l in dict.fromkeys(lords)}})
    return out


def _period(md: dict, ad: dict, proms: dict, houses: dict) -> dict:
    ms = _matters([md["lord"], ad["lord"]], proms, houses)
    windows = []
    for pd in ad["sub"]:
        pm = [m for m in _matters([md["lord"], ad["lord"], pd["lord"]], proms, houses) if m["activates"]]
        if pm:
            windows.append({"lord": pd["lord"], "from": pd["start"], "to": pd["end"], "events": [m["event"] for m in pm]})
    return {"mahadasha": _lords(md), "antardasha": _lords(ad), "matters": ms, "antara_windows": windows,
            "remedy_planets": sorted({l for m in ms for l in m["negated_by"]})}


def _trim_timing(tm: dict) -> dict:
    return {"fruitful_significators": tm["fruitful_significators"], "narrowed_to": tm["narrowed_to"], "reason": tm.get("reason"),
            "windows": [{"dasha": w["dasha"], "bhukti": w["bhukti"], "antara": w["antara"], "from": w["from"], "to": w["to"],
                         "narrowed_to": w["narrowed_to"],
                         "moon_transits": [{k: m[k] for k in ("from", "to", "star_lord", "sub_lord", "sub_lord_is_rp")}
                                           for m in w["moon_transits"][:3]]} for w in tm["windows"]]}


def _predict(req: dict) -> dict:
    o = S._opts(req.get("options"))
    b, place = req["birth"], req.get("judgment_place")
    dt, q = S.birth_utc(b), S._query(req.get("query_time"))
    ahead, back = min(int(req.get("years_ahead", 5)), 10), min(int(req.get("past_years", 15)), 40)
    horizon, since = q + timedelta(days=ahead * YEAR), q - timedelta(days=back * YEAR)
    birth_date = date.fromisoformat(b["date"])

    base = S._kp_base(dt, b, o)
    cusps = base["cusps"]["cusps"]
    houses = {p: v["houses_signified"] for p, v in base["planets"].items()}
    events, proms = {}, {}
    for ev in EVENTS:
        ksk = kp_promise.promise(ev, base["lon"], cusps)
        nadi = kp_nadi.nadi_promise(ev, base["lon"], cusps)
        events[ev] = {"promise": ksk["verdict"], "nadi": nadi["verdict"], "csl": ksk["csl"], "group": ksk["group"],
                      "negating": ksk["negating"],
                      "agreement": "agree" if (ksk["verdict"] in POSITIVE) == (nadi["verdict"] in POSITIVE) else "differ",
                      "timing": None, "timing_reason": None}
        if ksk["verdict"] in POSITIVE:
            proms[ev] = ksk

    tl = p_dasha.timeline(dt, base["lon"]["Moon"], 3)["mahadashas"]
    past, future, present = [], [], None
    for md in tl:
        if md["end"] <= since or md["start"] >= horizon:
            continue
        for ad in md["sub"]:
            if ad["end"] <= since or ad["start"] >= horizon:
                continue
            per = _period(md, ad, proms, houses)
            if ad["end"] <= q:
                if per["matters"]:
                    past.append(per)
            elif ad["start"] > q:
                if per["matters"]:
                    future.append(per)
            else:
                pd = next(x for x in ad["sub"] if x["start"] <= q < x["end"])
                present = {**per, "pratyantar": _lords(pd)}
    rule_ids = ["parashari.vimshottari", "kp.significators", "kp.house_groups", "kp.nadi_promise"]

    timing_note = None
    if place is None:
        timing_note = "current_place_required"
    else:
        rp = kp_rp.ruling_planets(q, place, o["rp_profile"], o["node"], None, o["ayanamsha_kp"])
        end = q + timedelta(days=min(ahead * YEAR, TIMING_CAP_DAYS))
        rule_ids.append(f"kp.rp.{o['rp_profile']}")
        for ev, pr in proms.items():
            tm = kp_timing.timing(pr, base["sig"]["houses"], pr["group"], rp, tl, q, end, o["ayanamsha_kp"], o["node"])
            events[ev]["timing"] = _trim_timing(tm)
            rule_ids += tm["rule_ids"]
    for ev, e in events.items():
        if ev not in proms:
            e["timing_reason"] = "not_promised"
        elif place is None:
            e["timing_reason"] = timing_note

    tv = lk_teva.teva(dt, b["lat"], b["lon"], o["node"])
    sy = [x for x in lk_house.special_years(birth_date, tv) if x["to"] >= since.date() and x["from"] <= horizon.date()]
    ac = [x for x in lk_house.age_cautions(birth_date, tv) if x["to"] >= since.date() and x["from"] <= horizon.date()]
    rule_ids += ["lal_kitab.planet_ages"] + sorted({x["rule_id"] for x in ac})
    placements = {p: pl for p, pl in lk_house.for_chart(tv).items()}
    needed = {p for per in ([present] if present else []) + future for p in per["remedy_planets"]}
    rule_ids += [placements[p]["rule_id"] for p in sorted(needed)]

    out = {"now": q, "age_years": round((q.date() - birth_date).days / YEAR, 2), "years_ahead": ahead, "past_years": back,
           "present": present, "past": past, "future": future, "events": events,
           "lal_kitab": {"placements": placements, "special_years": sy, "age_cautions": ac, "status": "provisional",
                         "decision_source": "L12", "decision_link": "D20", "decision_order": "L9", "one_at_a_time": True},
           "health_caution": kp_promise.health_caution(base["lon"], cusps)}
    return S.envelope("predict", req, out, sorted(set(rule_ids)))
