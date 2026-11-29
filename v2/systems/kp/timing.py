"""M10 kp.timing: DBA windows for an event, then the Sun -> Moon -> Lagna narrowing cascade (docs/04 4.6, 4.8).

The dasha timeline is passed in as plain nested dicts ({lord, start, end, sub}); the API layer builds it from
parashari.vimshottari. This keeps `kp` free of imports from another system. Nothing is looked up or guessed:
if a step finds no match the cascade stops and says where (`narrowed_to`).
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Callable

from v2.core import ephemeris, houses
from v2.systems.kp.coordinates import kp_coordinate

_STEP = {"Sun": timedelta(hours=6), "Moon": timedelta(minutes=10), "Lagna": timedelta(minutes=2)}
_ONE_SECOND = timedelta(seconds=1)


class TimingError(ValueError):
    pass


def fruitful_significators(event_houses: list[int], house_sig: dict, rp: list[dict]) -> dict:
    """Event significators (levels A-D of each group house) that are also Ruling Planets, in RP order."""
    event = {}
    for h in event_houses:
        for lvl in "ABCD":
            for p in house_sig[h][lvl]:
                event.setdefault(p, []).append(f"{lvl}{h}")
    ranked = [(r["planet"], r["rank"]) for r in rp if r["planet"] in event]
    return {"planets": [p for p, _ in ranked], "evidence": {p: event[p] for p, _ in ranked},
            "event_significators": sorted(event)}


def _segments(t0: datetime, t1: datetime, point: Callable, step: timedelta) -> list[tuple]:
    """Maximal intervals of [t0, t1] with constant (sign, star, sub) lords; boundaries bisected to 1 second."""
    def key(t):
        c = kp_coordinate(point(t))
        return (c["sign_lord"], c["star_lord"], c["sub_lord"])

    segs, start, k, t = [], t0, key(t0), t0
    while t < t1:
        nt = min(t + step, t1)
        nk = key(nt)
        if nk != k:
            lo, hi = t, nt
            while hi - lo > _ONE_SECOND:
                mid = lo + (hi - lo) / 2
                lo, hi = (mid, hi) if key(mid) == k else (lo, mid)
            segs.append((start, hi, k))
            start, k = hi, key(hi)
        t = nt
    segs.append((start, t1, k))
    return [s for s in segs if s[1] > s[0]]


def _merge(windows: list[tuple]) -> list[tuple]:
    out = []
    for a, b in windows:
        if out and out[-1][1] == a:
            out[-1] = (out[-1][0], b)
        else:
            out.append((a, b))
    return out


def dba_windows(timeline: list[dict], fruitful: set[str], start: datetime, end: datetime) -> list[dict]:
    """Antara (third-level) periods whose dasha, bhukti and antara lords are all fruitful, clipped to [start, end]."""
    if timeline and not (timeline[0].get("sub") and timeline[0]["sub"][0].get("sub")):
        raise TimingError("dasha timeline must have at least 3 levels (dasha, bhukti, antara)")
    out = []
    for md in timeline:
        for ad in md.get("sub") or []:
            for pd in ad.get("sub") or []:
                if {md["lord"], ad["lord"], pd["lord"]} <= fruitful and pd["end"] > start and pd["start"] < end:
                    out.append({"dasha": md["lord"], "bhukti": ad["lord"], "antara": pd["lord"],
                                "from": max(pd["start"], start), "to": min(pd["end"], end)})
    return out


def moon_transits(t0: datetime, t1: datetime, fruitful: list[str], rp: list[dict], ayanamsha: str,
                  node: str = "mean") -> dict:
    """Qualifying Moon intervals in [t0, t1] (star lord in S, sub lord in S + R), ranked; and `weak` ones."""
    S, R = set(fruitful), {r["planet"]: r["rank"] for r in rp}
    SR = S | set(R)
    qual, weak = [], []
    for a, b, (sign, star, sub) in _segments(t0, t1, lambda t: ephemeris.longitude(t, "Moon", ayanamsha, node),
                                             _STEP["Moon"]):
        item = {"from": a, "to": b, "sign_lord": sign, "star_lord": star, "sub_lord": sub,
                "matches": sum(x in SR for x in (sign, star, sub))}
        if star in S and sub in SR:
            item["sub_lord_is_rp"] = sub in R
            item["sub_lord_rp_rank"] = R.get(sub)
            qual.append(item)
        elif sign in SR and star not in S:
            weak.append(item)
    qual.sort(key=lambda i: (not i["sub_lord_is_rp"], -i["matches"], i["sub_lord_rp_rank"] or 99, i["from"]))
    return {"ranked": qual, "weak": weak}


def timing(promise: dict, house_sig: dict, event_houses: list[int], rp_result: dict, timeline: list[dict],
           start: datetime, end: datetime, ayanamsha: str = "KRISHNAMURTI", node: str = "mean",
           lagna_place: dict | None = None, deprioritise_retro: bool = False) -> dict:
    """DBA windows then the Sun -> Moon (-> Lagna) cascade for an event the CSL has promised."""
    if deprioritise_retro:
        raise TimingError("retrograde deprioritisation (decision D12) is not implemented; default is off")
    if promise["verdict"] not in ("promised", "mixed"):
        raise TimingError(f"no timing for an event the CSL does not promise (verdict: {promise['verdict']})")
    if start.tzinfo is None or end.tzinfo is None or end <= start:
        raise TimingError("start and end must be aware datetimes with end after start")
    rp = rp_result["ruling_planets"]
    fruit = fruitful_significators(event_houses, house_sig, rp)
    F = fruit["planets"]
    out = {"event": promise["event"], "promise": promise["verdict"], "fruitful_significators": F,
           "fruitful_evidence": fruit["evidence"], "windows": [],
           "rule_ids": [f"kp.csl_promise.{promise['event']}", f"kp.rp.{rp_result['profile']}", "kp.moon_transit.v1"]}
    if not F:
        out["narrowed_to"] = None
        out["note"] = "no event significator is a Ruling Planet; nothing to time"
        return out
    out["narrowed_to"] = None
    for w in dba_windows(timeline, set(F), start, end):
        w["narrowed_to"] = "dba"
        sun = _merge([(a, b) for a, b, (sg, st, _) in _segments(
            w["from"], w["to"], lambda t: ephemeris.longitude(t, "Sun", ayanamsha, node), _STEP["Sun"])
            if sg in F or st in F])
        w["sun_windows"] = [{"from": a, "to": b} for a, b in sun]
        w["moon_transits"], w["weak_moon_transits"] = [], []
        if sun:
            w["narrowed_to"] = "sun"
        for a, b in sun:
            m = moon_transits(a, b, F, rp, ayanamsha, node)
            w["moon_transits"] += m["ranked"]
            w["weak_moon_transits"] += m["weak"]
        w["moon_transits"].sort(key=lambda i: (not i["sub_lord_is_rp"], -i["matches"], i["sub_lord_rp_rank"] or 99,
                                               i["from"]))
        if w["moon_transits"]:
            w["narrowed_to"] = "moon"
            if lagna_place:
                for m in w["moon_transits"]:
                    m["lagna_windows"] = [
                        {"from": a, "to": b, "sign_lord": sg, "star_lord": st}
                        for a, b, (sg, st, _) in _segments(
                            m["from"], m["to"], lambda t: houses.ascendant(t, lagna_place["lat"], lagna_place["lon"],
                                                                           ayanamsha), _STEP["Lagna"])
                        if sg in F or st in F]
                if any(m["lagna_windows"] for m in w["moon_transits"]):
                    w["narrowed_to"] = "lagna"
        out["windows"].append(w)
    order = {"dba": 0, "sun": 1, "moon": 2, "lagna": 3}
    out["narrowed_to"] = max((w["narrowed_to"] for w in out["windows"]), key=order.get, default=None)
    return out
