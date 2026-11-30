"""M8 kp.promise: cuspal sub lord (CSL) verdict per event with evidence (docs/04 section 4.4).

The CSL of the event's deciding cusp is found from the cusp longitude; the houses it signifies (M7) are
compared with the event's house group and its computed negating houses.
"""
from __future__ import annotations

from v2.rules import load_rule
from v2.systems.kp.coordinates import kp_coordinate
from v2.systems.kp.significators import houses_signified, significators

_R = load_rule("kp_house_groups")
EVENTS = tuple(_R["data"])
SERVED = tuple(e for e, r in _R["data"].items() if r["approved"] or r.get("served"))


class PromiseError(ValueError):
    pass


class NotApprovedError(PromiseError):
    pass


def negating_houses(group: list[int]) -> list[int]:
    """12th from each group house, minus the group itself (decision D15)."""
    return sorted({(h - 2) % 12 + 1 for h in group} - set(group))


def judge(event: str, houses: list[int], include_optional: bool = False, mixed_policy: str = "mixed") -> dict:
    """Verdict for houses signified by the CSL. `mixed_policy`: 'mixed' (default) or 'denied' (RVA, decision D8)."""
    row = _row(event, allow_unapproved=True)
    group = sorted(set(row["houses"]) | (set(row.get("optional", [])) if include_optional else set()))
    neg = negating_houses(group)
    got_group, got_neg = sorted(set(houses) & set(group)), sorted(set(houses) & set(neg))
    if got_group and not got_neg:
        verdict = "promised"
    elif got_neg and not got_group:
        verdict = "denied"
    elif got_group and got_neg:
        verdict = "denied" if mixed_policy == "denied" else "mixed"
    else:
        verdict = "not_promised"
    return {"verdict": verdict, "group": group, "negating": neg, "group_matched": got_group,
            "negating_matched": got_neg}


def _row(event: str, allow_unapproved: bool) -> dict:
    if event not in _R["data"]:
        raise PromiseError(f"unknown event {event!r}; available: {sorted(_R['data'])}")
    row = _R["data"][event]
    if not (row["approved"] or row.get("served")) and not allow_unapproved:
        raise NotApprovedError(f"event {event!r} rests on a single source ({row['source']}) and is not served "
                               "until the astrologer approves it (decision D9)")
    return row


def promise(event: str, longitudes: dict[str, float], cusps: list[float], include_optional: bool = False,
            mixed_policy: str = "mixed", allow_unapproved: bool = False) -> dict:
    """CSL promise for an event from sidereal (KP) planet longitudes and the 12 Placidus cusps."""
    if mixed_policy not in ("mixed", "denied"):
        raise PromiseError("mixed_policy must be 'mixed' or 'denied'")
    row = _row(event, allow_unapproved)
    cusp = row["deciding_cusp"]
    coord = kp_coordinate(cusps[cusp - 1])
    csl = coord["sub_lord"]
    sig = significators(longitudes, cusps)
    rec = sig["planets"][csl]
    houses = houses_signified(rec)
    out = judge(event, houses, include_optional, mixed_policy)
    return {"event": event, "deciding_cusp": cusp, "csl": csl,
            "cusp_chain": {k: coord[k] for k in ("sign_lord", "star_lord", "sub_lord")},
            "csl_houses": houses, "csl_levels": rec["levels"],
            "csl_agency": rec.get("agency"), **out,
            "rule_ids": [f"kp.csl_promise.{event}", _R["rule_id"]],
            "support": row["support"], "source": row["source"], "approved": row["approved"],
            "provisional": not row["approved"]}


def health_caution(longitudes: dict[str, float], cusps: list[float]) -> dict:
    """Disease is an adverse indication, not a promise (K4): the 1st or 6th CSL signifying 6, 8 or 12."""
    sig = significators(longitudes, cusps)
    found = []
    for cusp in (1, 6):
        csl = kp_coordinate(cusps[cusp - 1])["sub_lord"]
        hits = sorted(set(houses_signified(sig["planets"][csl])) & {6, 8, 12})
        if hits:
            found.append({"cusp": cusp, "csl": csl, "houses": hits})
    return {"caution": bool(found), "evidence": found, "rule_ids": ["kp.health_caution.v1"]}
