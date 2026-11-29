"""M6 kp.coordinates: sign, star, sub and sub-sub lord for any sidereal longitude (docs/04 section 4.1).

The 249-row sign-star-sub table is derived here from the Vimshottari order and years in rules/vimshottari.yaml
using exact fractions; nothing is typed in. A sub that straddles a sign boundary becomes two rows.
"""
from __future__ import annotations

from bisect import bisect_right
from fractions import Fraction

from v2.rules import load_rule

_V = load_rule("vimshottari")["data"]
_N = load_rule("nakshatras")["data"]
_S = load_rule("signs")["data"]
ORDER, YEARS = _V["order"], _V["years"]
_TOTAL = sum(YEARS.values())
_NAK_SPAN = Fraction(360, 27)


class KPError(ValueError):
    pass


def _subs(start: Fraction, span: Fraction, first_lord: str):
    """Nine sub-intervals of an interval, proportional to Vimshottari years, starting from `first_lord`."""
    i, t = ORDER.index(first_lord), start
    for k in range(9):
        lord = ORDER[(i + k) % 9]
        end = t + span * YEARS[lord] / _TOTAL
        yield lord, t, end
        t = end


def _build() -> list[dict]:
    rows = []
    for n in range(27):
        star_lord = ORDER[n % 9]
        for sub_lord, s, e in _subs(n * _NAK_SPAN, _NAK_SPAN, star_lord):
            cuts = [s] + [b for b in (Fraction(30 * k) for k in range(1, 12)) if s < b < e] + [e]
            for a, b in zip(cuts, cuts[1:]):
                rows.append({"start": a, "end": b, "nak": n, "star_lord": star_lord, "sub_lord": sub_lord,
                             "sub_start": s, "sub_end": e})
    return rows


TABLE = _build()
_STARTS = [r["start"] for r in TABLE]


def kp_coordinate(longitude: float) -> dict:
    """Sign, star and sub chain for a sidereal longitude. The 360-degree wrap is applied."""
    if longitude != longitude or longitude in (float("inf"), float("-inf")):
        raise KPError(f"invalid longitude {longitude!r}")
    lon = Fraction(longitude) % 360  # exact rational of the float; boundaries compare exactly
    row = TABLE[bisect_right(_STARTS, lon) - 1]
    sign = int(lon // 30) + 1
    # sub-sub: split the whole sub (not the sign-clipped row) the same way, starting from the sub lord
    ss = next(lord for lord, s, e in _subs(row["sub_start"], row["sub_end"] - row["sub_start"], row["sub_lord"])
              if s <= lon < e)
    pada = int(lon * 108 // 360) % 4 + 1
    return {"sign": sign, "sign_lord": _S["lords"][sign - 1], "star": _N["names_en"][row["nak"]],
            "star_lord": row["star_lord"], "sub_lord": row["sub_lord"], "sub_sub_lord": ss, "pada": pada}
