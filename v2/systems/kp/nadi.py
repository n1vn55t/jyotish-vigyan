"""M8b kp.nadi: KP-Nadi 3-step script and Nadi promise (docs/10 section 10.3, decision D18).

A planet gives the results of its star lord (NL); its sub lord (SL) decides whether they happen. Each step's houses
are occupation (Placidus) plus ownership (cusp-sign lord). No scores or weights: v1's were invented (docs/01).
"""
from __future__ import annotations

from v2.systems.kp.coordinates import kp_coordinate
from v2.systems.kp.promise import _row, judge
from v2.systems.kp.significators import significators


def _houses(rec: dict) -> list[int]:
    return sorted({rec["occupies"], *rec["owns"]})


def scripts(longitudes: dict[str, float], cusps: list[float]) -> dict:
    """Planet -> {P, NL, SL} house sets, with the star and sub lords named."""
    sig = significators(longitudes, cusps)["planets"]
    out = {}
    for p, lon in longitudes.items():
        c = kp_coordinate(lon)
        out[p] = {"star_lord": c["star_lord"], "sub_lord": c["sub_lord"], "P": _houses(sig[p]),
                  "NL": _houses(sig[c["star_lord"]]), "SL": _houses(sig[c["sub_lord"]])}
    return out


def nadi_promise(event: str, longitudes: dict[str, float], cusps: list[float], allow_unapproved: bool = False) -> dict:
    """Nadi verdict: matter indicated by the CSL's star lord, decided by the CSL's sub lord."""
    row = _row(event, allow_unapproved)
    cusp = row["deciding_cusp"]
    csl = kp_coordinate(cusps[cusp - 1])["sub_lord"]
    sc = scripts(longitudes, cusps)[csl]
    group = set(row["houses"])
    indicated = sorted(set(sc["NL"]) & group)
    decided = judge(event, sc["SL"])
    verdict = decided["verdict"] if indicated else "not_promised"
    return {"event": event, "deciding_cusp": cusp, "csl": csl, "script": sc, "nl_indicates": indicated,
            "verdict": verdict, "group": decided["group"], "negating": decided["negating"],
            "sl_group_matched": decided["group_matched"], "sl_negating_matched": decided["negating_matched"],
            "reason": None if indicated else "star_lord_does_not_indicate",
            "rule_ids": [f"kp.nadi_promise.{event}", "kp.house_groups"], "support": "Majority", "decision": "D18"}
