"""M14 lal_kitab.rin: the nine karmic debts from the birth teva (docs/05 section 5.7, rules/lk_rin.yaml).

A rin is present when any listed planet stands in any listed house. Evidence names each trigger. Rins come from the
birth teva only. Remedies for a rin are family acts and are marked so (M16 reads `remedy_kind`).
"""
from __future__ import annotations

from v2.rules import load_rule
from v2.systems.lal_kitab.teva import GRAHAS

_R = load_rule("lk_rin")


class RinError(ValueError):
    pass


def rins(planet_houses: dict[str, int]) -> dict:
    """Rins present in the birth teva, each with the planets and houses that triggered it."""
    if set(planet_houses) != set(GRAHAS) or any(not 1 <= h <= 12 for h in planet_houses.values()):
        raise RinError("need all 9 grahas with houses 1-12 (the birth teva)")
    found = []
    for key, row in _R["data"].items():
        triggers = [{"planet": p, "house": planet_houses[p]} for p in row["planets"]
                    if planet_houses[p] in row["houses"]]
        if triggers:
            found.append({"rin": key, "name": row["name"], "name_hi": row["name_hi"], "significator": row["significator"],
                          "triggers": triggers, "rule_id": f"lal_kitab.rin.{key}", "support": row["support"],
                          "remedy_kind": "family"})
    return {"rins": found, "rules": [_R["rule_id"], _R["version"], _R["support"]]}
