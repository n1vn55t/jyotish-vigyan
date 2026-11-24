# -*- coding: utf-8 -*-
with open("backend/kp_engine.py", "r", encoding="utf-8") as f:
    text = f.read()

pos_start = text.find("def harmonize_kp_and_event_prediction")

clean_harmonize = '''def harmonize_kp_and_event_prediction(
    goal_key: str,
    csl_promise: dict[str, Any],
    karya_siddhi_goal: dict[str, Any],
    kp_exact_dates: list[dict[str, Any]],
    active_dasha: dict[str, Any] | None = None,
    cusps_table: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    Harmonize KP Cuspal Sub-Lord (CSL) with Vedic Karya Siddhi Yogas, Balabal,
    and Lal Kitab Varshphal to produce a unified, non-contradictory verdict and score.
    """
    csl_code = csl_promise.get("verdict_code", "NEUTRAL")
    csl_score = 85.0 if csl_code == "SUCCESS" else (58.0 if csl_code == "PROMISED_DELAY" else 35.0)

    yoga_score = float(karya_siddhi_goal.get("yoga_score", 50.0))

    # Harmonized composite score (50% KP CSL Signification + 50% Vedic Karya Siddhi Yogas)
    unified_score = round(0.50 * csl_score + 0.50 * yoga_score, 1)

    title_hi = csl_promise.get("title_hi") or karya_siddhi_goal.get("title_hi") or goal_key

    if unified_score >= 70.0:
        verdict_code = "STRONG_SUCCESS"
        verdict_hi = "पूर्ण कार्यसिद्धि योग (Full Success Promised)"
        verdict_en = "Promised and Strong Success"
        verdict_class = "success-full"
        summary_hi = (
            f"केपी उप-स्वामी (CSL) और वैदिक कार्यसिद्धि योग दोनों एकमत होकर {title_hi} "
            f"की सफलता की पुष्टि करते हैं। अनुकूल दशा व गोचर में कार्य बिना बाधा सिद्ध होगा।"
        )
    elif unified_score >= 48.0:
        verdict_code = "EFFORT_AND_UPAY"
        verdict_hi = "प्रयास व ४३-दिन उपाय से सिद्धि (Success with Effort and Upay)"
        verdict_en = "Moderate Success with Effort and Upay"
        verdict_class = "success-moderate"
        trigger = karya_siddhi_goal.get("activation_trigger", "दशा-गोचर")
        summary_hi = (
            f"केपी व वैदिक दोनों गणनाओं में शुभ योगों के साथ-साथ कुछ विलंब/बाधा कारक मौजूद हैं। "
            f"{trigger} एवं ४३-दिवसीय लाल किताब उपाय करने पर कार्य सिद्ध होगा।"
        )
    else:
        verdict_code = "CHALLENGING_DELAY"
        verdict_hi = "बाधा व विलंब काल — पूर्व उपाय अनिवार्य (Challenging Delay — Upay Required)"
        verdict_en = "Challenging / Delay — Upay Required"
        verdict_class = "success-challenging"
        summary_hi = (
            f"केपी उप-स्वामी एवं वैदिक कार्येश दोनों पर विपरीत प्रभाव हैं। इस समय किसी बड़े जोखिम अथवा जल्दबाजी से बचें; "
            f"नीचे दिए गए अचूक लाल किताब उपाय व सख्त परहेज़ का पालन करें।"
        )

    targeted_remedy = karya_siddhi_goal.get("targeted_remedy", {})
    if not targeted_remedy or not targeted_remedy.get("upay_hi"):
        targeted_remedy = {
            "upay_hi": csl_promise.get("default_upay", "दैनिक प्रार्थना व अपने इष्टदेव का ध्यान करें।"),
            "parhez_hi": "कटु वाणी, क्रोध और अनैतिक आचरण से पूर्ण परहेज़ रखें।",
        }

    prescription = build_professional_karya_poorti_prescription(
        goal_key=goal_key,
        csl_promise=csl_promise,
        karya_siddhi_goal=karya_siddhi_goal,
        active_dasha=active_dasha,
        cusps_table=cusps_table,
    )
    targeted_remedy.update({
        "primary_43_day_upay": prescription["primary_43_day_upay"],
        "procedure_hi": prescription["procedure_hi"],
        "strict_parhez_list": prescription["strict_parhez_list"],
        "dasha_remedy_hi": prescription["dasha_remedy_hi"],
        "csl_harmonization_hi": prescription["csl_harmonization_hi"],
        "obstacle_neutralizer_hi": prescription["obstacle_neutralizer_hi"],
        "auspicious_direction_hi": prescription["auspicious_direction_hi"],
        "auspicious_metal_hi": prescription["auspicious_metal_hi"],
        "auspicious_color_hi": prescription["auspicious_color_hi"],
        "sankalp_muhurat_hi": prescription["sankalp_muhurat_hi"],
        "mantra_japa_hi": prescription["mantra_japa_hi"],
        "daily_rule_hi": prescription["daily_rule_hi"],
    })

    return {
        "goal_key": goal_key,
        "title_hi": title_hi,
        "unified_score": unified_score,
        "verdict_code": verdict_code,
        "verdict_hi": verdict_hi,
        "verdict_en": verdict_en,
        "verdict_class": verdict_class,
        "summary_hi": summary_hi,
        "kp_csl_evaluation": {
            "primary_cusps": csl_promise.get("primary_cusps", []),
            "verdict_hi": csl_promise.get("verdict_hi", ""),
            "summary_hi": csl_promise.get("summary_hi", ""),
            "supportive_houses": csl_promise.get("supportive_houses", []),
            "obstruction_houses": csl_promise.get("obstruction_houses", []),
            "evaluations": csl_promise.get("evaluations", []),
        },
        "vedic_karya_siddhi": {
            "yoga_score": yoga_score,
            "verdict_hi": karya_siddhi_goal.get("verdict_hi", ""),
            "formed_yogas": karya_siddhi_goal.get("formed_yogas", []),
            "blockers": karya_siddhi_goal.get("blockers", []),
            "activation_trigger": karya_siddhi_goal.get("activation_trigger", ""),
        },
        "targeted_remedy": targeted_remedy,
        "professional_prescription": prescription,
        "exact_dates": kp_exact_dates,
    }
'''

new_text = text[:pos_start] + clean_harmonize + "\n"
with open("backend/kp_engine.py", "w", encoding="utf-8") as f:
    f.write(new_text)

print("Cleaned harmonize_kp_and_event_prediction successfully!")
