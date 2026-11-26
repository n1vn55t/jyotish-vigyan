"""
KP-Nadi Backtesting & Threshold Sensitivity Runner.

Evaluates historical or sample chart cases against `kp_nadi_engine.py` across a
+/-2 year scan around each case's `actual_event_date`:
  a) Promise Match (PROMISED vs DENIED against expected_promise)
  b) DBA Hit (actual_event_date falls inside a passed_dba_threshold=True window)
  c) Transit Hit (matched DBA window also has transit_confirmed=True)
  d) Miss Diagnosis (exact active MD/AD/PD scores, SL gatekeeper state, root cause)

Also sweeps dba_threshold in (55, 60, 65, 70) and orb_deg in (3.5, 4.0, 5.0)
to measure Hit Rate vs False Positive windows.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from kp_nadi_engine import (  # noqa: E402
    NADI_EVENT_KNOWLEDGE_BASE,
    _enumerate_pd_windows,
    build_nadi_significator_matrix,
    compute_dba_window_metrics,
    compute_kp_ephemeris,
    evaluate_nadi_promise_and_scores,
    scan_dba_and_transit_windows,
)

DEFAULT_DATA_PATH = BACKEND_DIR / "data" / "backtest_cases.json"
DEFAULT_THRESHOLDS = (55.0, 60.0, 65.0, 70.0)
DEFAULT_ORBS = (3.5, 4.0, 5.0)
REQUIRED_CASE_FIELDS = (
    "case_id",
    "label",
    "birth_date",
    "birth_time",
    "latitude",
    "longitude",
    "timezone_name",
    "event_type",
    "actual_event_date",
    "expected_promise",
)


def _shift_years(target: date, delta_years: int) -> date:
    """Shift a calendar date by `delta_years`, clamping Feb 29 to Feb 28 safely."""
    new_year = target.year + delta_years
    try:
        return target.replace(year=new_year)
    except ValueError:
        return date(new_year, 2, 28)


def load_backtest_cases(json_path: Path) -> list[dict[str, Any]]:
    """Load and validate backtest case records from JSON."""
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    raw_cases = payload["cases"] if isinstance(payload, dict) and "cases" in payload else payload
    if not isinstance(raw_cases, list) or not raw_cases:
        raise ValueError(f"Expected a non-empty list of cases in {json_path}")

    validated: list[dict[str, Any]] = []
    for idx, case in enumerate(raw_cases, start=1):
        missing = [field for field in REQUIRED_CASE_FIELDS if field not in case]
        if missing:
            raise ValueError(f"Case #{idx} missing required fields: {missing}")
        event_type = case["event_type"]
        if event_type not in NADI_EVENT_KNOWLEDGE_BASE:
            raise ValueError(f"Case {case['case_id']} has unknown event_type '{event_type}'")
        exp_promise = str(case["expected_promise"]).strip().upper()
        if exp_promise not in ("PROMISED", "DENIED"):
            raise ValueError(f"Case {case['case_id']} expected_promise must be PROMISED or DENIED")
        validated.append({**case, "expected_promise": exp_promise})
    return validated


def _prepare_case_context(case: dict[str, Any]) -> dict[str, Any]:
    """Parse timestamps and precompute natal ephemeris + 3-step Nadi matrix once per case."""
    birth_tz = ZoneInfo(case["timezone_name"])
    b_date = date.fromisoformat(case["birth_date"])
    b_time = time.fromisoformat(case["birth_time"])
    birth_local = datetime.combine(b_date, b_time, tzinfo=birth_tz)
    birth_utc = birth_local.astimezone(timezone.utc)

    actual_d = date.fromisoformat(case["actual_event_date"])
    actual_noon_utc = datetime.combine(actual_d, time(12, 0), tzinfo=birth_tz).astimezone(timezone.utc)

    ephem = compute_kp_ephemeris(birth_utc, float(case["latitude"]), float(case["longitude"]))
    matrix = build_nadi_significator_matrix(
        ephem["planet_longitudes"],
        ephem["cusps"],
        cuspal_shift=True,
    )
    return {
        "case": case,
        "birth_utc": birth_utc,
        "actual_date": actual_d,
        "actual_date_iso": actual_d.isoformat(),
        "actual_noon_utc": actual_noon_utc,
        "ephem": ephem,
        "matrix": matrix,
    }


def _diagnose_active_date(
    ctx: dict[str, Any],
    evaluation: dict[str, Any],
    timing: dict[str, Any],
    *,
    dba_threshold: float,
    dba_hit: bool,
    transit_hit: bool,
    promise_match: bool,
) -> dict[str, Any]:
    """Diagnose exact (MD, AD, PD) scores, SL gatekeeper state, and miss reasons at actual_event_date."""
    actual_utc = ctx["actual_noon_utc"]
    # Use a +/-400-day query span so _enumerate_pd_windows does not clip true PD start/end dates
    pds = _enumerate_pd_windows(
        ctx["birth_utc"],
        ctx["ephem"]["planet_longitudes"]["Moon"],
        actual_utc - timedelta(days=400),
        actual_utc + timedelta(days=400),
    )
    active_pd = next(
        (w for w in pds if w["start_utc"] <= actual_utc <= w["end_utc"]),
        pds[0] if pds else None,
    )
    if active_pd is None:
        return {"reasons": ["NO_ACTIVE_PD_FOUND"], "active_dba": None}

    p_scores = evaluation["planet_scores"]
    good_houses = set(evaluation["rule"]["good_houses"])
    core_houses = set(evaluation["rule"].get("core_houses") or evaluation["rule"]["primary_cusps"])
    md, ad, pd = active_pd["md"], active_pd["ad"], active_pd["pd"]
    dba_metrics = compute_dba_window_metrics(
        p_scores,
        ctx["matrix"]["scripts"],
        good_houses,
        md,
        ad,
        pd,
        core_houses=core_houses,
    )
    s_md = dba_metrics["md_score"]
    s_ad = dba_metrics["ad_score"]
    s_pd = dba_metrics["pd_score"]
    combined_dba = dba_metrics["dba_score"]

    blocked_lords = [
        lord for lord in (md, ad, pd)
        if p_scores[lord]["sl_gatekeeper_blocked"]
    ]
    sl_blocked_map = {
        "MD": p_scores[md]["sl_gatekeeper_blocked"],
        "AD": p_scores[ad]["sl_gatekeeper_blocked"],
        "PD": p_scores[pd]["sl_gatekeeper_blocked"],
    }
    low_score_lords = [
        lord for lord in (md, ad, pd)
        if p_scores[lord]["final_score"] < 25.0
    ]

    reasons: list[str] = []
    promise_status = evaluation["promise"]["status"]
    expected = ctx["case"]["expected_promise"]

    if not promise_match and promise_status == "DENIED":
        reasons.append("CHART_PROMISE_DENIED (CSL SL gave pure negation)")
    elif expected == "DENIED" and not dba_hit:
        reasons.append("EXPECTED_DENIED_CONTROL (No passing DBA window)")

    if blocked_lords:
        reasons.append(f"SL_GATEKEEPER_BLOCKED ({', '.join(dict.fromkeys(blocked_lords))})")
    if low_score_lords and not blocked_lords:
        reasons.append(f"LOW_PLANET_SCORE_<25 ({', '.join(dict.fromkeys(low_score_lords))})")
    if combined_dba < dba_threshold:
        reasons.append(f"DBA_BELOW_THRESHOLD ({combined_dba}% < {dba_threshold}%)")
    if dba_hit and not transit_hit:
        reasons.append("TRANSIT_NOT_CONFIRMED (0 slow-planet 3-point checkpoints matched)")
    if not reasons and not dba_hit:
        reasons.append("OUTSIDE_SHORTLISTED_OR_NEGATION_BLOCKED")
    if evaluation["promise"].get("retrograde_delay_alert"):
        retro_csls = evaluation["promise"].get("retrograde_csl_planets") or []
        reasons.append(f"RETROGRADE_CSL_DELAY_ALERT ({', '.join(retro_csls)})")

    return {
        "active_dba": f"{md} / {ad} / {pd}",
        "active_span": f"{active_pd['start_utc'].date().isoformat()} -> {active_pd['end_utc'].date().isoformat()}",
        "md_score": s_md,
        "ad_score": s_ad,
        "pd_score": s_pd,
        "combined_dba_score": combined_dba,
        "sl_gatekeeper_blocked": bool(blocked_lords),
        "sl_gatekeeper_by_lord": sl_blocked_map,
        "blocked_lords": list(dict.fromkeys(blocked_lords)),
        "reasons": reasons,
    }


def evaluate_case(
    ctx: dict[str, Any],
    *,
    dba_threshold: float,
    orb_deg: float,
    padding_years: int = 2,
    cached_eval: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run all 4 backtesting metrics for a single chart case."""
    case = ctx["case"]
    actual_iso = ctx["actual_date_iso"]
    ephem = ctx["ephem"]
    matrix = ctx["matrix"]
    birth_tz = ZoneInfo(case["timezone_name"])

    scan_start_d = _shift_years(ctx["actual_date"], -padding_years)
    scan_end_d = _shift_years(ctx["actual_date"], padding_years)
    scan_start_utc = datetime.combine(scan_start_d, time(0, 0), tzinfo=birth_tz).astimezone(timezone.utc)
    scan_end_utc = datetime.combine(scan_end_d, time(23, 59), tzinfo=birth_tz).astimezone(timezone.utc)

    eval_res = cached_eval or evaluate_nadi_promise_and_scores(
        matrix,
        ephem["planet_longitudes"],
        ephem["cusps"],
        case["event_type"],
        orb_deg=orb_deg,
        retrograde_map=ephem["retrograde"],
    )
    timing = scan_dba_and_transit_windows(
        ctx["birth_utc"],
        ephem["planet_longitudes"]["Moon"],
        scan_start_utc,
        ephem["cusps"],
        matrix,
        eval_res,
        dba_threshold=dba_threshold,
        orb_deg=orb_deg,
        max_windows=None,
        retrograde_map=ephem["retrograde"],
        end_utc_override=scan_end_utc,
        confirm_all_shortlisted=True,
    )

    promise_status = eval_res["promise"]["status"]
    binary_promise = "DENIED" if promise_status == "DENIED" else "PROMISED"
    promise_match = binary_promise == case["expected_promise"]

    passing_windows = [w for w in timing["windows"] if w["passed_dba_threshold"]]
    matching_passing = [
        w for w in passing_windows
        if w["start_date"] <= actual_iso <= w["end_date"]
    ]

    dba_hit = len(matching_passing) > 0
    transit_hit = any(w["transit_confirmed"] for w in matching_passing)

    # False positive windows: passing DBA windows inside +-2yr that do NOT cover actual_event_date
    # (For DENIED cases, every passing predicted window is counted as a false positive.)
    if case["expected_promise"] == "DENIED":
        fp_passing = len(passing_windows)
        fp_transit = sum(1 for w in passing_windows if w["transit_confirmed"])
    else:
        non_matching = [w for w in passing_windows if not (w["start_date"] <= actual_iso <= w["end_date"])]
        fp_passing = len(non_matching)
        fp_transit = sum(1 for w in non_matching if w["transit_confirmed"])

    miss_diagnosis: dict[str, Any] | None = None
    if not dba_hit or not transit_hit:
        miss_diagnosis = _diagnose_active_date(
            ctx,
            eval_res,
            timing,
            dba_threshold=dba_threshold,
            dba_hit=dba_hit,
            transit_hit=transit_hit,
            promise_match=promise_match,
        )

    return {
        "case_id": case["case_id"],
        "label": case["label"],
        "event_type": case["event_type"],
        "actual_event_date": actual_iso,
        "scan_range": f"{scan_start_d.isoformat()} .. {scan_end_d.isoformat()}",
        "expected_promise": case["expected_promise"],
        "engine_promise_status": promise_status,
        "engine_binary_promise": binary_promise,
        "promise_match": promise_match,
        "total_pd_windows_scanned": timing["total_pd_windows_scanned"],
        "passing_dba_windows": len(passing_windows),
        "dba_hit": dba_hit,
        "transit_hit": transit_hit,
        "matched_windows": matching_passing,
        "fp_passing_windows": fp_passing,
        "fp_transit_confirmed_windows": fp_transit,
        "miss_diagnosis": miss_diagnosis,
        "_eval_res": eval_res,
    }


def run_sensitivity_analysis(
    contexts: list[dict[str, Any]],
    *,
    thresholds: tuple[float, ...] = DEFAULT_THRESHOLDS,
    orbs: tuple[float, ...] = DEFAULT_ORBS,
    padding_years: int = 2,
) -> list[dict[str, Any]]:
    """Evaluate Hit Rate and False Positive windows across (dba_threshold, orb_deg) grid."""
    eval_cache: dict[tuple[str, float], dict[str, Any]] = {}
    for ctx in contexts:
        cid = ctx["case"]["case_id"]
        for orb in orbs:
            eval_cache[(cid, orb)] = evaluate_nadi_promise_and_scores(
                ctx["matrix"],
                ctx["ephem"]["planet_longitudes"],
                ctx["ephem"]["cusps"],
                ctx["case"]["event_type"],
                orb_deg=orb,
                retrograde_map=ctx["ephem"]["retrograde"],
            )

    rows: list[dict[str, Any]] = []
    promised_total = sum(1 for ctx in contexts if ctx["case"]["expected_promise"] == "PROMISED")

    for thr in thresholds:
        for orb in orbs:
            case_results = [
                evaluate_case(
                    ctx,
                    dba_threshold=thr,
                    orb_deg=orb,
                    padding_years=padding_years,
                    cached_eval=eval_cache[(ctx["case"]["case_id"], orb)],
                )
                for ctx in contexts
            ]
            promised_results = [r for r in case_results if r["expected_promise"] == "PROMISED"]
            dba_hits = sum(1 for r in promised_results if r["dba_hit"])
            transit_hits = sum(1 for r in promised_results if r["transit_hit"])
            promise_matches = sum(1 for r in case_results if r["promise_match"])
            fp_dba = sum(r["fp_passing_windows"] for r in case_results)
            fp_transit = sum(r["fp_transit_confirmed_windows"] for r in case_results)
            total_passing = sum(r["passing_dba_windows"] for r in case_results)

            dba_rate = (dba_hits / promised_total * 100.0) if promised_total else 0.0
            transit_rate = (transit_hits / promised_total * 100.0) if promised_total else 0.0
            rows.append({
                "dba_threshold": thr,
                "orb_deg": orb,
                "promised_cases": promised_total,
                "promise_matches": f"{promise_matches}/{len(case_results)}",
                "dba_hits": dba_hits,
                "dba_hit_rate_pct": round(dba_rate, 1),
                "transit_hits": transit_hits,
                "transit_hit_rate_pct": round(transit_rate, 1),
                "total_passing_windows": total_passing,
                "fp_dba_windows": fp_dba,
                "fp_transit_windows": fp_transit,
            })
    return rows


def format_report(
    results: list[dict[str, Any]],
    sensitivity_rows: list[dict[str, Any]],
    *,
    dba_threshold: float,
    orb_deg: float,
    padding_years: int,
) -> str:
    """Format a readable backtest & sensitivity console report."""
    lines: list[str] = []
    lines.append("=" * 88)
    lines.append(
        f"KP-NADI BACKTEST REPORT  |  Threshold={dba_threshold}%  Orb=+/-{orb_deg} deg  "
        f"Scan=+/-{padding_years} yrs"
    )
    lines.append("=" * 88)

    for res in results:
        lines.append(f"\n[{res['case_id']}] {res['label']}")
        lines.append(
            f"  Event: {res['event_type']}  |  Actual Date: {res['actual_event_date']}  "
            f"|  Scan: {res['scan_range']} ({res['total_pd_windows_scanned']} PD windows)"
        )
        lines.append(
            f"  a) Promise Match : {'PASS' if res['promise_match'] else 'MISS'} "
            f"(Expected={res['expected_promise']}, Engine={res['engine_promise_status']})"
        )
        lines.append(
            f"  b) DBA Hit       : {'YES' if res['dba_hit'] else 'NO'} "
            f"(Passing DBA Windows in +-2yr: {res['passing_dba_windows']}, FP DBA={res['fp_passing_windows']})"
        )
        lines.append(
            f"  c) Transit Hit   : {'YES' if res['transit_hit'] else 'NO'} "
            f"(FP Transit-Confirmed={res['fp_transit_confirmed_windows']})"
        )
        if res["matched_windows"]:
            for mw in res["matched_windows"]:
                confs = ", ".join(
                    f"{c['transit_planet']}[{'/'.join(c['matched_checkpoints'])}]"
                    for c in mw["slow_planet_confirmations"]
                ) or "None"
                lines.append(
                    f"     Matched Window: {mw['dba_label']} ({mw['start_date']} .. {mw['end_date']}) "
                    f"Score={mw['dba_score']}% [MD {mw['md_score']} / AD {mw['ad_score']} / PD {mw['pd_score']}] "
                    f"Transits={confs}"
                )
        if res["miss_diagnosis"]:
            mdg = res["miss_diagnosis"]
            lines.append("  d) Miss Diagnosis:")
            lines.append(
                f"     Active on {res['actual_event_date']}: {mdg['active_dba']} ({mdg['active_span']})"
            )
            lines.append(
                f"     Scores: Combined DBA={mdg['combined_dba_score']}% "
                f"(MD={mdg['md_score']}%, AD={mdg['ad_score']}%, PD={mdg['pd_score']}%)"
            )
            lines.append(
                f"     SL Gatekeeper Blocked: {mdg['sl_gatekeeper_blocked']} "
                f"(MD={mdg['sl_gatekeeper_by_lord']['MD']}, "
                f"AD={mdg['sl_gatekeeper_by_lord']['AD']}, "
                f"PD={mdg['sl_gatekeeper_by_lord']['PD']})"
            )
            lines.append(f"     Root Cause: {'; '.join(mdg['reasons'])}")

    lines.append("\n" + "=" * 88)
    lines.append("THRESHOLD SENSITIVITY REPORT (Hit Rate measured across PROMISED cases)")
    lines.append("=" * 88)
    header = (
        f"{'Thr(%)':>6} | {'Orb':>4} | {'Promise':>7} | {'DBA Hit':>13} | "
        f"{'Transit Hit':>13} | {'PassWin':>7} | {'FP(DBA)':>7} | {'FP(Trn)':>7}"
    )
    lines.append(header)
    lines.append("-" * len(header))
    for row in sensitivity_rows:
        p_tot = row["promised_cases"]
        lines.append(
            f"{row['dba_threshold']:>6.0f} | {row['orb_deg']:>4.1f} | {row['promise_matches']:>7} | "
            f"{row['dba_hits']}/{p_tot} ({row['dba_hit_rate_pct']:>5.1f}%) | "
            f"{row['transit_hits']}/{p_tot} ({row['transit_hit_rate_pct']:>5.1f}%) | "
            f"{row['total_passing_windows']:>7} | {row['fp_dba_windows']:>7} | {row['fp_transit_windows']:>7}"
        )
    lines.append("-" * len(header))
    lines.append(
        "FP(DBA) = Passing DBA windows inside +-2yr outside actual_event_date (or any on DENIED cases); "
        "FP(Trn) = subset with 3-point Transit Confirmed."
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Backtest KP-Nadi engine against dated chart cases.")
    parser.add_argument("--input", type=Path, default=DEFAULT_DATA_PATH, help="Path to backtest cases JSON")
    parser.add_argument("--threshold", type=float, default=65.0, help="Primary DBA threshold (default: 65)")
    parser.add_argument("--orb", type=float, default=4.0, help="Primary Hit Theory / Transit orb (default: 4.0)")
    parser.add_argument("--horizon-years", type=int, default=2, help="+- years around actual_event_date (default: 2)")
    parser.add_argument("--json", action="store_true", help="Print JSON summary instead of text table")
    args = parser.parse_args(argv)

    cases = load_backtest_cases(args.input)
    contexts = [_prepare_case_context(case) for case in cases]
    results = [
        evaluate_case(ctx, dba_threshold=args.threshold, orb_deg=args.orb, padding_years=args.horizon_years)
        for ctx in contexts
    ]
    sensitivity = run_sensitivity_analysis(contexts, padding_years=args.horizon_years)

    if args.json:
        clean_results = [{k: v for k, v in r.items() if k != "_eval_res"} for r in results]
        print(json.dumps({"results": clean_results, "sensitivity": sensitivity}, indent=2, ensure_ascii=False))
    else:
        print(
            format_report(
                results,
                sensitivity,
                dba_threshold=args.threshold,
                orb_deg=args.orb,
                padding_years=args.horizon_years,
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
