"""Canonical Lal Kitab & Vedic Progeny (संतान विचार) Predictive Engine.

Evaluates 5th, 7th, and 9th houses (Child 1, Child 2, Child 3 sequence),
Jupiter (जीव / संतान कारक), Ketu (लाल किताब नर संतान / पुत्र कारक),
Venus & Moon (कन्या / पुत्री कारक), realistic child count, present children
status according to native's age and Dasha history, future capacity,
conception/birth timing windows with boy/girl (पुत्र/पुत्री) probabilities,
and authentic 43-day Lal Kitab remedies.
"""

from datetime import date
from typing import Any

ODD_SIGNS = {"Aries", "Gemini", "Leo", "Libra", "Sagittarius", "Aquarius"}
EVEN_SIGNS = {"Taurus", "Cancer", "Virgo", "Scorpio", "Capricorn", "Pisces"}

ZODIAC_SIGNS = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"
]

SIGN_HI = {
    "Aries": "मेष", "Taurus": "वृषभ", "Gemini": "मिथुन", "Cancer": "कर्क",
    "Leo": "सिंह", "Virgo": "कन्या", "Libra": "तुला", "Scorpio": "वृश्चिक",
    "Sagittarius": "धनु", "Capricorn": "मकर", "Aquarius": "कुंभ", "Pisces": "मीन"
}

SIGN_LORDS = {
    "Aries": "Mars", "Taurus": "Venus", "Gemini": "Mercury", "Cancer": "Moon",
    "Leo": "Sun", "Virgo": "Mercury", "Libra": "Venus", "Scorpio": "Mars",
    "Sagittarius": "Jupiter", "Capricorn": "Saturn", "Aquarius": "Saturn", "Pisces": "Jupiter"
}

PLANET_HI = {
    "Sun": "सूर्य", "Moon": "चंद्र", "Mars": "मंगल", "Mercury": "बुध",
    "Jupiter": "गुरु", "Venus": "शुक्र", "Saturn": "शनि", "Rahu": "राहु", "Ketu": "केतु"
}

MALE_PLANETS = {"Sun", "Mars", "Jupiter", "Ketu"}
FEMALE_PLANETS = {"Moon", "Venus", "Mercury", "Rahu"}


def _analyze_child_house(
    house_num: int,
    child_order: int,
    asc_sign: str,
    positions: dict[str, Any],
    aspects_list: list[dict[str, Any]],
    analysis: dict[str, Any],
) -> dict[str, Any]:
    """Analyze a specific child house (5th for 1st, 7th for 2nd, 9th for 3rd)."""
    try:
        asc_idx = ZODIAC_SIGNS.index(asc_sign)
    except ValueError:
        asc_idx = 0

    house_sign_idx = (asc_idx + house_num - 1) % 12
    sign_name = ZODIAC_SIGNS[house_sign_idx]
    is_odd = sign_name in ODD_SIGNS
    lord = SIGN_LORDS.get(sign_name, "Jupiter")
    lord_house = positions.get(lord, {}).get("house", house_num)

    occupants = [p for p, data in positions.items() if data.get("house") == house_num]
    aspects = [
        asp for asp in aspects_list
        if asp.get("target_house") == house_num and asp.get("source_house") != house_num
    ]

    male_points = 0
    female_points = 0
    reasons = []

    # 1. Sign Odd/Even
    if is_odd:
        male_points += 3
        reasons.append(f"भाव {house_num} में विषम/पुरुष राशि '{SIGN_HI[sign_name]}' स्थित है (पुत्र कारक प्रभाव)।")
    else:
        female_points += 3
        reasons.append(f"भाव {house_num} में सम/स्त्री राशि '{SIGN_HI[sign_name]}' स्थित है (पुत्री कारक प्रभाव)।")

    # 2. House Lord Gender & Dignity
    if lord in MALE_PLANETS:
        male_points += 3
        reasons.append(f"भाव स्वामी {PLANET_HI.get(lord, lord)} पुरुष ग्रह होकर भाव {lord_house} में स्थित हैं।")
    else:
        female_points += 3
        reasons.append(f"भाव स्वामी {PLANET_HI.get(lord, lord)} सौम्य स्त्री ग्रह होकर भाव {lord_house} में स्थित हैं।")

    # 3. Occupants
    for p in occupants:
        if p in MALE_PLANETS:
            male_points += 4
            if p == "Ketu":
                reasons.append(f"भाव {house_num} में केतु (लाल किताब नर संतान स्वामी) की उपस्थिति पुत्र सुख को अत्यंत प्रबल करती है।")
            else:
                reasons.append(f"भाव {house_num} में पुरुष ग्रह {PLANET_HI.get(p, p)} की उपस्थिति पुत्र योग का संकेत है।")
        else:
            female_points += 4
            if p in ("Moon", "Venus"):
                reasons.append(f"भाव {house_num} में {PLANET_HI.get(p, p)} की उपस्थिति लक्ष्मी स्वरूपा पुत्री के जन्म का प्रबल योग बनाती है।")
            else:
                reasons.append(f"भाव {house_num} में स्त्री ग्रह {PLANET_HI.get(p, p)} स्थित है।")

    # 4. Aspects
    for asp in aspects:
        sp = asp.get("source_planet")
        if sp in MALE_PLANETS:
            male_points += 1
            reasons.append(f"भाव {house_num} पर {PLANET_HI.get(sp, sp)} की दृष्टि पुरुष प्रभाव बढ़ाती है।")
        elif sp in FEMALE_PLANETS:
            female_points += 1
            reasons.append(f"भाव {house_num} पर {PLANET_HI.get(sp, sp)} की दृष्टि स्त्री प्रभाव बढ़ाती है।")

    # 5. Child order specifics
    if child_order == 1:
        ketu_house = positions.get("Ketu", {}).get("house", 1)
        if ketu_house in (1, 2, 3, 5, 9, 12):
            male_points += 2
            reasons.append("लाल किताब अनुसार केतु अनुकूल भाव में होने से प्रथम संतान के रूप में पुत्र प्राप्ति का स्वाभाविक योग बनता है।")
    elif child_order == 2:
        venus_house = positions.get("Venus", {}).get("house", 7)
        moon_house = positions.get("Moon", {}).get("house", 4)
        if venus_house in (2, 4, 7, 12) or moon_house in (2, 4, 7):
            female_points += 2
            reasons.append("शुक्र व चंद्र की अनुकूलता दूसरी संतान के रूप में कन्या (पुत्री) सुख की ओर प्रबल संकेत करती है।")

    tot = male_points + female_points or 1
    boy_pct = max(30, min(80, round((male_points / tot) * 100)))
    girl_pct = 100 - boy_pct

    if boy_pct >= 55:
        expected_gender = "पुत्र योग (Boy Child)"
        gender_code = "BOY"
    elif girl_pct >= 55:
        expected_gender = "पुत्री योग (Girl Child)"
        gender_code = "GIRL"
    else:
        expected_gender = "सम-संभावना (Equal Chance - पुत्र अथवा पुत्री)"
        gender_code = "EQUAL"

    title_hi_map = {1: "प्रथम संतान (First Child)", 2: "द्वितीय संतान (Second Child)", 3: "तृतीय संतान (Third Child)"}

    return {
        "order": child_order,
        "title_hi": title_hi_map.get(child_order, f"{child_order}वीं संतान"),
        "house_analyzed": house_num,
        "sign": sign_name,
        "sign_hi": SIGN_HI.get(sign_name, sign_name),
        "sign_type": "विषम / पुरुष राशि (Male Sign)" if is_odd else "सम / स्त्री राशि (Female Sign)",
        "lord": lord,
        "lord_hi": PLANET_HI.get(lord, lord),
        "lord_house": lord_house,
        "occupants": [f"{PLANET_HI.get(p, p)} ({p})" for p in occupants] or ["रिक्त भाव (No occupants)"],
        "boy_probability": boy_pct,
        "girl_probability": girl_pct,
        "expected_gender": expected_gender,
        "gender_code": gender_code,
        "reasons": reasons,
    }


def build_progeny_analysis(report: dict[str, Any]) -> dict[str, Any]:
    """Calculate comprehensive Lal Kitab & Vedic child predictions."""
    janam = report.get("janam_kundali", {})
    positions = janam.get("planetary_positions", {})
    analysis = janam.get("planet_analysis", {})
    aspects_list = janam.get("aspects_and_clashes", [])
    dasha_timeline = report.get("vimshottari_dasha", {})
    birth_date_str = report.get("birth_details", {}).get("date")

    today = date.today()
    if birth_date_str:
        try:
            b_date = date.fromisoformat(birth_date_str)
            current_age = today.year - b_date.year - ((today.month, today.day) < (b_date.month, b_date.day))
        except Exception:
            current_age = 32
    else:
        current_age = 32

    asc_sign = report.get("ascendant_sign", "Aries")

    # Analyze Child 1 (5th house), Child 2 (7th house), Child 3 (9th house)
    c1 = _analyze_child_house(5, 1, asc_sign, positions, aspects_list, analysis)
    c2 = _analyze_child_house(7, 2, asc_sign, positions, aspects_list, analysis)
    c3 = _analyze_child_house(9, 3, asc_sign, positions, aspects_list, analysis)
    children_sequence = [c1, c2, c3]

    # Dignity of universal Karakas
    jup_data = analysis.get("Jupiter", {})
    ketu_data = analysis.get("Ketu", {})
    jup_house = positions.get("Jupiter", {}).get("house", 1)
    ketu_house = positions.get("Ketu", {}).get("house", 1)

    # Calculate overall fertility & capacity score
    fertility_score = 65
    if jup_data.get("status") in ("SHUBH", "DHARMI") or jup_house in (1, 2, 4, 5, 9, 11):
        fertility_score += 15
    if ketu_data.get("status") in ("SHUBH", "DHARMI") or ketu_house in (1, 2, 3, 5, 9, 12):
        fertility_score += 10
    if positions.get("Venus", {}).get("house") in (2, 4, 7, 12):
        fertility_score += 10

    # Deductions for afflictions
    occupants_5 = [p for p, d in positions.items() if d.get("house") == 5]
    if "Rahu" in occupants_5:
        fertility_score -= 15
    if "Saturn" in occupants_5:
        fertility_score -= 10
    if ketu_data.get("status") == "MANDA":
        fertility_score -= 10

    fertility_score = max(40, min(98, fertility_score))

    # Realistic child count in modern era
    if fertility_score >= 80:
        est_total = 2  # Strong indication of 2-3
        total_range = "2 से 3 संतान"
    elif fertility_score >= 60:
        est_total = 2
        total_range = "2 संतान"
    else:
        est_total = 1
        total_range = "1 से 2 संतान (विलंब के बाद)"

    # Sequential gender breakdown
    # If 1st child is Boy and 2nd is Girl -> 1 Son, 1 Daughter
    if est_total == 2:
        if c1["gender_code"] == "BOY" and c2["gender_code"] == "GIRL":
            est_sons = 1
            est_daughters = 1
        elif c1["gender_code"] == "GIRL" and c2["gender_code"] == "BOY":
            est_sons = 1
            est_daughters = 1
        elif c1["gender_code"] == "BOY" and c2["gender_code"] == "BOY":
            est_sons = 2
            est_daughters = 0
        elif c1["gender_code"] == "GIRL" and c2["gender_code"] == "GIRL":
            est_sons = 0
            est_daughters = 2
        else:
            est_sons = 1
            est_daughters = 1
    elif est_total == 3:
        genders = [c1["gender_code"], c2["gender_code"], c3["gender_code"]]
        est_sons = sum(1 for g in genders if g == "BOY")
        est_daughters = sum(1 for g in genders if g == "GIRL")
        if est_sons == 0 and est_daughters == 0:
            est_sons = 2
            est_daughters = 1
        elif est_sons == 0:
            est_sons = 1
            est_daughters = 2
        elif est_daughters == 0:
            est_sons = 2
            est_daughters = 1
    else:  # est_total == 1
        if c1["gender_code"] == "BOY":
            est_sons = 1
            est_daughters = 0
        else:
            est_sons = 0
            est_daughters = 1

    # Ratio percentages for display (realistic balanced range)
    avg_boy_pct = round((c1["boy_probability"] + c2["boy_probability"]) / 2)
    avg_girl_pct = 100 - avg_boy_pct

    # Historical & Future Dasha timing windows
    mahadashas = dasha_timeline.get("mahadashas", [])
    current_year = today.year
    birth_year = b_date.year if birth_date_str else current_year - current_age

    all_windows = []
    past_delivered_windows = []
    upcoming_windows = []

    for maha in mahadashas:
        m_lord = maha.get("lord")
        for antar in maha.get("antardashas", []):
            a_lord = antar.get("lord")
            s_date_str = antar.get("start_date", "")[:10]
            e_date_str = antar.get("end_date", "")[:10]
            try:
                s_year = int(s_date_str[:4])
                e_year = int(e_date_str[:4])
            except Exception:
                continue

            # Native age during this dasha
            age_at_start = s_year - birth_year
            age_at_end = e_year - birth_year

            # Filter relevant childbearing window (native age 20 to 48)
            if age_at_end < 21 or age_at_start > 48:
                continue

            lords = {m_lord, a_lord}
            m_score = sum(1 for l in lords if l in MALE_PLANETS)
            f_score = sum(1 for l in lords if l in FEMALE_PLANETS)

            # Fertility suitability
            prob = 60
            if "Jupiter" in lords:
                prob += 22
            if "Ketu" in lords:
                prob += 18
            if "Venus" in lords:
                prob += 14
            if "Moon" in lords:
                prob += 12
            if "Sun" in lords or "Mars" in lords:
                prob += 10
            if "Mercury" in lords:
                prob += 6

            prob = min(96, prob)

            # Determine gender affinity for this specific window
            # Dasha + 5th/7th house lords
            if m_score > f_score or ("Ketu" in lords and "Venus" not in lords):
                w_gender = "पुत्र योग (Boy Child - 70% अनुकूलता)"
                w_gender_code = "BOY"
                w_reason = f"दशा स्वामी {PLANET_HI.get(m_lord, m_lord)} और {PLANET_HI.get(a_lord, a_lord)} पुरुष/नर कारक प्रभाव में हैं, जो लाल किताब अनुसार पुत्र जन्म का प्रबल योग बनाते हैं।"
            elif f_score > m_score or ("Venus" in lords and "Ketu" not in lords):
                w_gender = "पुत्री योग (Girl Child - 70% अनुकूलता)"
                w_gender_code = "GIRL"
                w_reason = f"दशा स्वामी {PLANET_HI.get(m_lord, m_lord)} और {PLANET_HI.get(a_lord, a_lord)} सौम्य स्त्री कारक प्रभाव में हैं, जो लक्ष्मी स्वरूपा पुत्री के जन्म का प्रबल योग बनाते हैं।"
            else:
                w_gender = "सम-संभावना (Equal Chance - 50% पुत्र / 50% पुत्री)"
                w_gender_code = "EQUAL"
                w_reason = "दशा में पुरुष व स्त्री दोनों ग्रहों का संतुलित प्रभाव होने से दोनों लिंगों की समान अनुकूलता है।"

            is_active = (s_year <= current_year <= e_year)
            is_past = (e_year < current_year)
            is_future = (s_year > current_year)

            window_obj = {
                "period_label": f"{s_date_str} से {e_date_str}",
                "start_year": s_year,
                "end_year": e_year,
                "native_age_window": f"{age_at_start} से {age_at_end} वर्ष की आयु",
                "mahadasha_lord": m_lord,
                "antardasha_lord": a_lord,
                "dasha_title": f"{PLANET_HI.get(m_lord, m_lord)} महादशा - {PLANET_HI.get(a_lord, a_lord)} अंतर्दशा",
                "probability_percent": prob,
                "is_current_active": is_active,
                "is_past": is_past,
                "is_future": is_future,
                "time_category": "वर्तमान सक्रिय (Currently Active)" if is_active else "आगामी (Upcoming)" if is_future else "बीता हुआ (Past Period)",
                "gender_prediction": w_gender,
                "gender_code": w_gender_code,
                "astrological_reason": w_reason,
                "guidance": "संतान प्राप्ति के लिए यह समय अत्यंत शुभ और आशीर्वादकारी है। स्वास्थ्य का ध्यान रखें और नियमित ध्यान-प्रार्थना करें।",
            }

            all_windows.append(window_obj)
            if is_past and prob >= 75:
                past_delivered_windows.append(window_obj)
            elif is_future or is_active:
                upcoming_windows.append(window_obj)

    # Sort upcoming by relevance (active first, then probability, then year)
    upcoming_windows.sort(key=lambda x: (not x["is_current_active"], -x["probability_percent"], x["start_year"]))

    # Present offspring estimate as of today
    if current_age < 23:
        born_estimate = 0
        born_sons = 0
        born_daughters = 0
        present_summary = "वर्तमान आयु (23 वर्ष से कम) शिक्षा व करियर की नींव का समय है। प्रथम संतान योग आगामी दशा चक्र में सक्रिय होगा।"
        present_count_text = "अभी संतान का सक्रिय काल प्रारंभ होना शेष है (0 संतान)।"
        future_count_text = f"आगामी समय में कुल {total_range} (प्रथम: {c1['expected_gender']}, द्वितीय: {c2['expected_gender']}) का पूर्ण योग है।"
    elif current_age <= 34:
        # Check past windows
        if len(past_delivered_windows) >= 1:
            born_estimate = 1
            born_sons = 1 if c1["gender_code"] == "BOY" else 0
            born_daughters = 1 if c1["gender_code"] == "GIRL" else 0
            present_summary = f"वर्तमान आयु ({current_age} वर्ष) के अनुसार जातक के जीवन में प्रथम संतान का योग पहले ही पूर्ण हो चुका है (संभावित: {c1['expected_gender']})।"
            present_count_text = f"वर्तमान संभावित स्थिति: 1 संतान ({'1 पुत्र' if born_sons else '1 पुत्री'})।"
            future_count_text = f"आगे द्वितीय संतान ({c2['expected_gender']}) का समय चक्र सक्रिय रहेगा। कुल क्षमता: {total_range}।"
        else:
            born_estimate = 0
            born_sons = 0
            born_daughters = 0
            present_summary = f"वर्तमान आयु ({current_age} वर्ष) में संतान प्राप्ति का सर्वाधिक उर्वर समय चल रहा है।"
            present_count_text = "वर्तमान स्थिति: प्रथम संतान के लिए अत्यंत अनुकूल समय सक्रिय।"
            future_count_text = f"कुल संभावित संतान: {total_range} (प्रथम: {c1['expected_gender']}, द्वितीय: {c2['expected_gender']})।"
    else:  # age > 34
        born_estimate = min(est_total, max(1, len(past_delivered_windows)))
        if born_estimate == 1:
            born_sons = 1 if c1["gender_code"] == "BOY" else 0
            born_daughters = 1 if c1["gender_code"] == "GIRL" else 0
            present_summary = f"वर्तमान आयु ({current_age} वर्ष) के अनुसार परिवार में 1 संतान सुख स्थापित है; आगे द्वितीय संतान की संभावना बनी हुई है।"
            present_count_text = f"वर्तमान संभावित स्थिति: 1 संतान ({'1 पुत्र' if born_sons else '1 पुत्री'})।"
            future_count_text = f"द्वितीय संतान के लिए: {c2['expected_gender']} का योग आगामी अनुकूल दशा में रहेगा।"
        else:
            born_sons = est_sons
            born_daughters = est_daughters
            present_summary = f"वर्तमान आयु ({current_age} वर्ष) के अनुसार जातक के परिवार में संतान सुख पूर्णतः स्थापित हो चुका है।"
            present_count_text = f"वर्तमान स्थिति: {est_total} संतान (संभावित: {est_sons} पुत्र, {est_daughters} पुत्री)।"
            future_count_text = "वर्तमान समय संतानों की उच्च शिक्षा, संस्कार, करियर व प्रतिष्ठा की उन्नति का काल है।"

    # Next child prediction based on sequence
    next_child = c1 if born_estimate == 0 else c2 if born_estimate == 1 else c3
    next_window = upcoming_windows[0] if upcoming_windows else None

    # Afflictions & Doshas
    afflictions = []
    if "Rahu" in occupants_5:
        afflictions.append({
            "title": "पंचम भाव में राहु (नाग दोष व संतान विलंब)",
            "impact": "संतान प्राप्ति में अनपेक्षित विलंब, मानसिक व्यग्रता या गर्भधारण में रुकावट की संभावना।",
            "remedy": "चांदी की ठोस गोली या चौकोर टुकड़ा पास रखें और रसोई में बैठकर भोजन करें।"
        })
    if "Saturn" in occupants_5:
        afflictions.append({
            "title": "पंचम भाव में शनि (शनि का विलंबकारी प्रभाव)",
            "impact": "संतान सुख में थोड़ा धैर्य व विलंब; संतान के जन्म के बाद जातक के करियर में तीव्र उन्नति का योग।",
            "remedy": "शनिवार को काले कुत्ते को सरसों के तेल से चुपड़ी मीठी रोटी खिलाएं।"
        })
    if ketu_data.get("status") == "MANDA":
        afflictions.append({
            "title": "मंदा केतु (पुत्र कारक संवेदनशीलता)",
            "impact": "लाल किताब के अनुसार केतु पुत्र का मुख्य स्वामी है। मंदा होने पर पुत्र पक्ष से चिंता या विलंब होता है।",
            "remedy": "कान छिदवाकर सोने का कुंडल या तार पहनना लाल किताब का सबसे अचूक पुत्र रक्षा उपाय है।"
        })
    if jup_data.get("status") == "SLEEPING":
        afflictions.append({
            "title": "सोया हुआ गुरु (संतान कारक निद्रा)",
            "impact": "संतान के मूल कारक देवगुरु बृहस्पति की सुप्त स्थिति से संतान सुख में विलंब।",
            "remedy": "नाभि और माथे पर नित्य केसर या हल्दी का तिलक लगाएं और कुलपुरोहित का आशीर्वाद लें।"
        })

    # Remedies
    remedies = [
        {
            "name": "कान छिदवाना (Ear Piercing with Gold)",
            "purpose": "लाल किताब में पुत्र संतान (नर संतान) की रक्षा व वंश वृद्धि का सर्वोच्च अचूक उपाय।",
            "procedure": "शुभ मुहूर्त (गुरुवार या रविवार) में कान छिदवाकर सोने का तार या कुंडल धारण करें।",
            "duration": "स्थायी अथवा न्यूनतम 43 दिन",
        },
        {
            "name": "काले-सफेद कुत्ते को रोटी (Ketu Shanti)",
            "purpose": "नर संतान कारक केतु को प्रसन्न कर पुत्र सुख व वंश रक्षा का आशीर्वाद प्राप्त करना।",
            "procedure": "प्रतिदिन अथवा बुधवार व रविवार को दो-रंगे (चितकबरे) कुत्ते को मीठी रोटी या गुड़-रोटी खिलाएं।",
            "duration": "43 दिन लगातार",
        },
        {
            "name": "केसर का तिलक व पीपल सेवा (Guru Kripa)",
            "purpose": "संतान के मूल कारक देवगुरु बृहस्पति को जागृत कर कुशाग्र व संस्कारी संतान प्राप्त करना।",
            "procedure": "प्रतिदिन स्नान के बाद केसर या हल्दी का तिलक नाभि और माथे पर लगाएं। गुरुवार को पीपल वृक्ष को जल अर्पित करें।",
            "duration": "नित्य अभ्यास",
        },
        {
            "name": "चांदी की ठोस डिब्बी में गंगाजल (Chandra-Shukra Blessing)",
            "purpose": "पुत्री (लक्ष्मी) सुख, पारिवारिक शांति और गर्भ रक्षा के लिए।",
            "procedure": "चांदी की डिब्बी में गंगाजल या शहद भरकर घर के ईशान कोण अथवा पूजा स्थान में स्थापित करें।",
            "duration": "स्थायी",
        },
    ]

    return {
        "title": "संतान विचार व पुत्र-पुत्री योग (Progeny & Child Prediction)",
        "fertility_score": fertility_score,
        "total_range": total_range,
        "children_sequence": children_sequence,
        "child_counts": {
            "estimated_total": est_total,
            "estimated_sons": est_sons,
            "estimated_daughters": est_daughters,
            "avg_boy_pct": avg_boy_pct,
            "avg_girl_pct": avg_girl_pct,
            "ratio_text": f"पुत्र योग अनुकूलता: {avg_boy_pct}% | पुत्री योग अनुकूलता: {avg_girl_pct}%",
        },
        "present_status": {
            "current_age": current_age,
            "estimated_born_count": born_estimate,
            "estimated_born_sons": born_sons,
            "estimated_born_daughters": born_daughters,
            "summary": present_summary,
            "present_count_text": present_count_text,
            "future_count_text": future_count_text,
        },
        "next_child_prediction": {
            "child_order": next_child["order"],
            "title_hi": f"अगली संभावित संतान: {next_child['title_hi']}",
            "expected_gender": next_child["expected_gender"],
            "boy_probability": next_child["boy_probability"],
            "girl_probability": next_child["girl_probability"],
            "house_analyzed": next_child["house_analyzed"],
            "astrological_reason": next_child["reasons"][:3],
            "recommended_window": next_window["period_label"] if next_window else "आगामी अनुकूल दशा",
            "dasha_title": next_window["dasha_title"] if next_window else "शुभ दशा चक्र",
        },
        "timing_windows": upcoming_windows[:6],
        "past_windows": past_delivered_windows[:4],
        "afflictions": afflictions,
        "authentic_remedies": remedies,
    }
