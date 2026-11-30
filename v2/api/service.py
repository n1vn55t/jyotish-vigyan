"""M17 api.service: composes the systems (docs/02). The only layer allowed to combine KP, Lal Kitab and Parashari.

Every result goes in an evidence envelope: rule ids, support, inputs hash, computed-at. Module errors propagate
as ApiError with a clear message; nothing falls back to a default.
"""
from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, time, timedelta, timezone
from fractions import Fraction

from v2.core import ephemeris, houses
from v2.core.time import AmbiguousTimeError, NonexistentTimeError, PolarError, TimeError, to_utc
from v2.systems.kp import coordinates as kpc
from v2.systems.kp import nadi as kp_nadi
from v2.systems.kp import promise as kp_promise
from v2.systems.kp import ruling_planets as kp_rp
from v2.systems.kp import significators as kp_sig
from v2.systems.kp import timing as kp_timing
from v2.systems.lal_kitab import relations as lk_rel
from v2.systems.lal_kitab import remedies as lk_rem
from v2.systems.lal_kitab import rin as lk_rin
from v2.systems.lal_kitab import teva as lk_teva
from v2.systems.parashari import chart as p_chart
from v2.systems.parashari import gochar as p_gochar
from v2.systems.parashari import panchang as p_pan
from v2.systems.parashari import vimshottari as p_dasha

DEFAULTS = {"ayanamsha_kp": "KRISHNAMURTI", "node": "mean", "rp_profile": "ksk5"}
SERVED_EVENTS = list(kp_promise.SERVED)  # approved ones plus the single-source ones the owner chose to show (D9)


class ApiError(ValueError):
    pass


def jsonable(x):
    if isinstance(x, datetime):
        return x.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    if isinstance(x, (date, time)):
        return x.isoformat()
    if isinstance(x, Fraction):
        return float(x)
    if isinstance(x, dict):
        return {str(k): jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, set)):
        return [jsonable(v) for v in x]
    return x


def envelope(kind: str, inputs: dict, result: dict, rule_ids: list[str]) -> dict:
    h = hashlib.sha256(json.dumps(inputs, sort_keys=True, default=str).encode()).hexdigest()
    return {"kind": kind, "result": jsonable(result), "rule_ids": rule_ids, "inputs_hash": h,
            "computed_at": jsonable(datetime.now(timezone.utc)), "inputs": inputs}


def _opts(options: dict | None) -> dict:
    o = {**DEFAULTS, **(options or {})}
    if o["ayanamsha_kp"] not in ephemeris.AYANAMSHAS or o["ayanamsha_kp"] == "LAHIRI":
        raise ApiError("ayanamsha_kp must be KRISHNAMURTI or KRISHNAMURTI_VP291")
    return o


def birth_utc(birth: dict) -> datetime:
    try:
        return to_utc(date.fromisoformat(birth["date"]), time.fromisoformat(birth["time"]), birth["tz"],
                      None if birth.get("fold") is None else int(birth["fold"]))
    except (AmbiguousTimeError, NonexistentTimeError, TimeError, ValueError, KeyError) as e:
        raise ApiError(f"birth time: {e}") from e


def _query(query_time: str | None) -> datetime:
    if not query_time:
        raise ApiError("query_time is required (ISO 8601 with offset); there is no default of 'now'")
    q = datetime.fromisoformat(query_time.replace("Z", "+00:00"))
    if q.tzinfo is None:
        raise ApiError("query_time must carry a UTC offset")
    return q.astimezone(timezone.utc)


def _wrap(fn, *a, **k):
    try:
        return fn(*a, **k)
    except (ApiError,):
        raise
    except (ephemeris.EphemerisError, houses.HouseError, PolarError, p_chart.ChartError, p_dasha.DashaError,
            kpc.KPError, kp_sig.SignificatorError, kp_promise.PromiseError, kp_rp.RulingPlanetError,
            kp_timing.TimingError, p_gochar.GocharError) as e:
        raise ApiError(f"{type(e).__name__}: {e}") from e


def chart(req: dict) -> dict:
    return _wrap(_chart, req)


def _chart(req: dict) -> dict:
    o = _opts(req.get("options"))
    b = req["birth"]
    dt = birth_utc(b)
    c = p_chart.build_chart(dt, b["lat"], b["lon"], o["node"])
    moon = c["grahas"]["Moon"]["longitude"]
    out = {"birth_utc": dt, "chart": c,
           "panchang": p_pan.panchang(dt, b["lat"], b["lon"], b["tz"]),
           "dasha": p_dasha.timeline(dt, moon, 3)}
    if req.get("query_time"):
        q = _query(req["query_time"])
        out["dasha_at_query"] = p_dasha.active(dt, moon, q, 5)
        out["chandra_gochar"] = p_gochar.chandra_gochar(moon, q, o["node"])
    return envelope("chart", req, out, ["parashari.vargas", "parashari.panchang", "parashari.vimshottari",
                                        "parashari.chandra_gochar"])


def _kp_base(dt: datetime, b: dict, o: dict) -> dict:
    eph = ephemeris.positions(dt, o["ayanamsha_kp"], o["node"])
    cusps = houses.placidus(dt, b["lat"], b["lon"], o["ayanamsha_kp"])
    lon = {n: g["lon_sidereal"] for n, g in eph["grahas"].items()}
    sig = kp_sig.significators(lon, cusps["cusps"])
    planets = {}
    for n, g in eph["grahas"].items():
        planets[n] = {"longitude": g["lon_sidereal"], "retrograde": g["retrograde"],
                      "house": houses.cusp_house(g["lon_sidereal"], cusps["cusps"]), **kpc.kp_coordinate(g["lon_sidereal"]),
                      "houses_signified": kp_sig.houses_signified(sig["planets"][n]),
                      "self_strong": sig["planets"][n]["self_strong"]}
    cusp_rows = [{"cusp": i + 1, "longitude": c, **kpc.kp_coordinate(c)} for i, c in enumerate(cusps["cusps"])]
    return {"eph": eph, "cusps": cusps, "lon": lon, "sig": sig, "planets": planets, "cusp_rows": cusp_rows}


def kp(req: dict) -> dict:
    return _wrap(_kp, req)


def _kp(req: dict) -> dict:
    o = _opts(req.get("options"))
    b = req["birth"]
    dt = birth_utc(b)
    base = _kp_base(dt, b, o)
    promises = {e: kp_promise.promise(e, base["lon"], base["cusps"]["cusps"]) for e in SERVED_EVENTS}
    out = {"birth_utc": dt, "ayanamsha": base["eph"]["ayanamsha"], "ephemeris": base["eph"]["ephemeris"],
           "cusps": base["cusp_rows"], "planets": base["planets"],
           "significators": {"houses": base["sig"]["houses"], "planets": base["sig"]["planets"]},
           "promise": promises,
           "nadi_promise": {e: kp_nadi.nadi_promise(e, base["lon"], base["cusps"]["cusps"]) for e in SERVED_EVENTS},
           "nadi_scripts": kp_nadi.scripts(base["lon"], base["cusps"]["cusps"]), "health_caution": kp_promise.health_caution(base["lon"], base["cusps"]["cusps"]),
           "events_not_served": [e for e in kp_promise.EVENTS if e not in SERVED_EVENTS],
           "events_provisional": [e for e in SERVED_EVENTS if not kp_promise._R["data"][e]["approved"]]}
    rule_ids = ["kp.coordinates", "kp.significators", "kp.house_groups", "kp.nadi_promise"]
    if req.get("query_time") and req.get("judgment_place"):
        q = _query(req["query_time"])
        out["ruling_planets"] = kp_rp.ruling_planets(q, req["judgment_place"], o["rp_profile"], o["node"],
                                                    None, o["ayanamsha_kp"])
        rule_ids.append(f"kp.rp.{o['rp_profile']}")
    elif req.get("query_time") or req.get("judgment_place"):
        raise ApiError("ruling planets need both query_time and judgment_place (lat, lon, tz)")
    return envelope("kp", req, out, rule_ids)


def lal_kitab(req: dict) -> dict:
    return _wrap(_lk, req)


def _lk(req: dict) -> dict:
    o = _opts(req.get("options"))
    b = req["birth"]
    dt = birth_utc(b)
    tv = lk_teva.teva(dt, b["lat"], b["lon"], o["node"])
    ph = {p: v["house"] for p, v in tv["planets"].items()}
    rn = lk_rin.rins(ph)
    q = _query(req["query_time"]) if req.get("query_time") else None
    out = {"birth_utc": dt, "teva": tv, "relations": lk_rel.analyse(ph), "rin": rn,
           "varshphal": {"status": "blocked", "reason": "source_table_missing", "decision": "L10"},
           "remedies": lk_rem.remedies(tv, rn, q, req.get("judgment_place"))}
    return envelope("lal_kitab", req, out, ["lal_kitab.kaal_purush", "lal_kitab.pakka_ghar", "lal_kitab.exaltation",
                                           "lal_kitab.aspects", "lal_kitab.masnui", "lal_kitab.rin",
                                           "lal_kitab.remedies"])


def timing(req: dict) -> dict:
    return _wrap(_timing, req)


def _timing(req: dict) -> dict:
    o = _opts(req.get("options"))
    b, event = req["birth"], req["event"]
    if not req.get("judgment_place"):
        raise ApiError("judgment_place (lat, lon, tz) is required for timing; there is no birthplace fallback")
    dt = birth_utc(b)
    q = _query(req.get("query_time"))
    base = _kp_base(dt, b, o)
    prom = kp_promise.promise(event, base["lon"], base["cusps"]["cusps"])
    if prom["verdict"] not in ("promised", "mixed"):  # a normal answer: KP gives no date for an unpromised event
        return envelope("timing", req, {"event": event, "promise": prom["verdict"], "fruitful_significators": [],
                                        "windows": [], "narrowed_to": None, "reason": "not_promised",
                                        "promise_detail": prom}, prom["rule_ids"])
    rp = kp_rp.ruling_planets(q, req["judgment_place"], o["rp_profile"], o["node"], None, o["ayanamsha_kp"])
    start = q
    end = q + timedelta(days=min(int(req.get("window_days", 365)), 1095))
    tl = p_dasha.timeline(dt, base["lon"]["Moon"], 3)["mahadashas"]
    event_houses = prom["group"]
    out = kp_timing.timing(prom, base["sig"]["houses"], event_houses, rp, tl, start, end, o["ayanamsha_kp"], o["node"],
                           lagna_place=req.get("lagna_place"))
    out["promise_detail"] = prom
    out["ruling_planets"] = rp
    return envelope("timing", req, out, out["rule_ids"])
