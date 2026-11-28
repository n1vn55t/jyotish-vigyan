"""Free-form question answering from a calculated chart (no LLM needed).

A question is matched to one of 10 life goals (uses the full prediction engine), else to
one of the 12 houses (classical house reading), else a general chart summary. Everything
returned is localized ("hi" / "en") and contains no internal algorithm names.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Any

SIGNS_EN = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio",
            "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
SIGNS_HI = ["मेष", "वृषभ", "मिथुन", "कर्क", "सिंह", "कन्या", "तुला", "वृश्चिक",
            "धनु", "मकर", "कुंभ", "मीन"]
SIGN_LORD = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars",
             "Jupiter", "Saturn", "Saturn", "Jupiter"]
PLANET_HI = {"Sun": "सूर्य", "Moon": "चंद्र", "Mars": "मंगल", "Mercury": "बुध", "Jupiter": "गुरु",
             "Venus": "शुक्र", "Saturn": "शनि", "Rahu": "राहु", "Ketu": "केतु"}
BENEFICS = {"Jupiter", "Venus", "Mercury", "Moon"}
MONTHS_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTHS_HI = ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"]
HORIZON_YEARS = 12

# goal key -> (title en, title hi, houses that matter, keywords). ASCII keywords are regexes (prefix match).
GOALS: dict[str, tuple[str, str, list[int], list[str]]] = {
    "job_career": ("Job & career", "नौकरी व करियर", [10, 6, 11],
                   [r"job", r"career", r"promotion", r"profession", r"salary", r"interview", r"naukri", r"transfer", r"employ",
                    "नौकरी", "करियर", "कैरियर", "पदोन्नति", "प्रमोशन", "वेतन", "रोज़गार", "रोजगार"]),
    "business_startup": ("Business", "व्यापार", [7, 10, 11],
                         [r"business", r"startup", r"shop", r"vyapar", r"vyavsay", r"partnership",
                          "व्यापार", "व्यवसाय", "दुकान", "बिज़नेस", "बिजनेस", "पार्टनरशिप"]),
    "marriage": ("Marriage & relationships", "विवाह व संबंध", [7, 2, 11],
                 [r"marri", r"shaadi", r"shadi", r"wedding", r"spouse", r"husband", r"wife", r"relationship", r"love", r"divorce", r"partner",
                  "विवाह", "शादी", "जीवनसाथी", "पति", "पत्नी", "प्रेम", "तलाक", "रिश्ता", "रिश्ते"]),
    "education": ("Education", "शिक्षा", [4, 5, 9],
                  [r"educat", r"study", r"studies", r"exam", r"degree", r"college", r"admission", r"school", r"padhai",
                   "पढ़ाई", "पढाई", "शिक्षा", "परीक्षा", "कॉलेज", "प्रवेश", "डिग्री"]),
    "house_property": ("Home & property", "घर व संपत्ति", [4, 11, 2],
                       [r"house", r"home", r"property", r"flat", r"land", r"plot", r"real estate", r"makaan",
                        "मकान", "घर", "प्रॉपर्टी", "संपत्ति", "ज़मीन", "जमीन", "फ्लैट", "प्लॉट"]),
    "child_birth": ("Children", "संतान", [5, 2, 11],
                    [r"child", r"baby", r"pregnan", r"santan", r"progeny", r"\bson\b", r"daughter", r"kids?\b",
                     "संतान", "बच्चा", "बच्चे", "गर्भ", "बेटा", "बेटी", "औलाद"]),
    "vehicle": ("Vehicle", "वाहन", [4, 11, 2],
                [r"\bcar\b", r"vehicle", r"\bbike\b", r"scooter", r"gaadi",
                 "गाड़ी", "वाहन", "कार", "बाइक", "स्कूटर"]),
    "wealth_debt": ("Money & debt", "धन व कर्ज", [2, 11, 6],
                    [r"money", r"wealth", r"debt", r"loan", r"income", r"financ", r"saving", r"rich", r"paisa", r"invest",
                     "धन", "पैसा", "पैसे", "कर्ज", "ऋण", "लोन", "आय", "कमाई", "निवेश"]),
    "foreign_travel": ("Foreign travel & settlement", "विदेश यात्रा", [12, 9, 3],
                       [r"foreign", r"abroad", r"visa", r"immigra", r"overseas", r"\bpr\b", r"travel", r"settle",
                        "विदेश", "वीज़ा", "वीजा", "यात्रा", "बाहर जाना"]),
    "health_recovery": ("Health", "स्वास्थ्य", [6, 1, 8],
                        [r"health", r"disease", r"illness", r"surgery", r"recover", r"sick", r"cure", r"operation", r"medical",
                         "स्वास्थ्य", "सेहत", "बीमारी", "रोग", "ऑपरेशन", "इलाज", "तबीयत"]),
}

# house -> (title en, title hi, keywords) for questions outside the 10 goals.
HOUSES: dict[int, tuple[str, str, list[str]]] = {
    1: ("Self & personality", "स्वभाव व व्यक्तित्व",
        [r"personality", r"nature", r"appearance", r"\bself\b", r"character", "स्वभाव", "व्यक्तित्व", "शरीर", "चरित्र"]),
    2: ("Family & speech", "परिवार व वाणी", [r"family", r"speech", r"voice", "परिवार", "कुटुंब", "वाणी", "बोली"]),
    3: ("Siblings & courage", "भाई-बहन व साहस",
        [r"sibling", r"brother", r"sister", r"courage", r"communicat", "भाई", "बहन", "साहस", "पराक्रम"]),
    4: ("Mother, peace & happiness", "माता व मानसिक सुख",
        [r"mother", r"peace", r"happiness", r"mental", "माता", "माँ", "मां", "सुख", "शांति", "मन"]),
    5: ("Intellect, romance & creativity", "बुद्धि, प्रेम व रचनात्मकता",
        [r"intellig", r"creativ", r"romance", r"affair", r"talent", "बुद्धि", "रचनात्मक", "प्रेम संबंध", "प्रतिभा"]),
    6: ("Enemies, litigation & service", "शत्रु, मुकदमा व सेवा",
        [r"enem", r"court", r"lawsuit", r"\bcase\b", r"compet", r"litigation", "शत्रु", "दुश्मन", "मुकदमा", "कोर्ट", "प्रतियोगिता"]),
    7: ("Partnerships", "साझेदारी", [r"partnership", "साझेदारी"]),
    8: ("Sudden events, inheritance & longevity", "अचानक घटनाएँ, विरासत व आयु",
        [r"longevity", r"accident", r"inherit", r"occult", r"sudden", r"hidden", "आयु", "दुर्घटना", "विरासत", "तंत्र", "अचानक"]),
    9: ("Luck, father & dharma", "भाग्य, पिता व धर्म",
        [r"luck", r"fortune", r"father", r"dharma", r"guru", r"pilgrim", r"destiny", "भाग्य", "किस्मत", "पिता", "धर्म", "तीर्थ"]),
    10: ("Status & reputation", "प्रतिष्ठा व पद",
         [r"fame", r"status", r"reputation", r"politic", r"government", r"authority", "प्रतिष्ठा", "सरकारी", "राजनीति", "मान-सम्मान", "यश"]),
    11: ("Gains & friends", "लाभ व मित्र", [r"gain", r"profit", r"friend", r"wish", r"desire", "लाभ", "मित्र", "दोस्त", "इच्छा"]),
    12: ("Expenses, sleep & spirituality", "खर्च, नींद व आध्यात्म",
         [r"expense", r"sleep", r"moksha", r"spiritual", r"meditat", r"\bloss\b", "खर्च", "नींद", "मोक्ष", "आध्यात्म", "ध्यान"]),
}

# Short remedies for each goal in English (Hindi text comes from the chart itself).
REMEDY_EN: dict[str, tuple[str, str]] = {
    "job_career": ("Offer water to the rising Sun from a copper pot and respect seniors at work.",
                   "On Saturdays, do not speak harshly to subordinates."),
    "business_startup": ("Feed green moong dal to birds and keep a green plant in the north.",
                         "Avoid false promises and vague contracts."),
    "marriage": ("Keep a solid square piece of silver with you.",
                 "Never insult your spouse or any young woman."),
    "child_birth": ("Feed a black-and-white dog a sweet roti with a little oil.",
                    "Do not disrespect elders or saints."),
    "house_property": ("On Tuesdays, release rewari or batashe into flowing water (use a safe, legal spot; do not litter waterways).",
                       "Do not keep junk in the west or south of the house."),
    "vehicle": ("Feed a white cow green fodder and roti.",
                "Do not keep unnecessary blue or black cloth inside the vehicle."),
    "wealth_debt": ("Apply a saffron tilak on forehead and navel and use yellow sandalwood.",
                    "Do not lend cash to anyone in the evening."),
    "foreign_travel": ("Offer a coconut to flowing water (safely) and feed millet to birds.",
                       "Avoid harsh speech, anger and unethical conduct."),
    "health_recovery": ("Drink water kept overnight in a copper vessel in the morning.",
                        "Stop eating late at night."),
    "education": ("On Wednesdays donate green fruit or moong, and apply a saffron tilak in the study room.",
                  "Avoid harsh speech, anger and unethical conduct."),
}

HOUSE_STRONG = {1, 4, 5, 7, 9, 10, 11}
HOUSE_STRAINED = {6, 8, 12}


def _match(text: str, keywords: list[str]) -> int:
    score = 0
    for kw in keywords:
        if kw.isascii():
            if re.search(r"\b" + kw if not kw.startswith(r"\b") else kw, text):
                score += 1
        elif kw in text:
            score += 1
    return score


def classify(question: str) -> tuple[str | None, int | None]:
    """Return (goal_key, None) or (None, house) or (None, None)."""
    text = question.lower()
    best_goal = max(GOALS, key=lambda g: _match(text, GOALS[g][3]))
    if _match(text, GOALS[best_goal][3]) > 0:
        return best_goal, None
    best_house = max(HOUSES, key=lambda h: _match(text, HOUSES[h][2]))
    if _match(text, HOUSES[best_house][2]) > 0:
        return None, best_house
    return None, None


def _pname(planet: str, lang: str) -> str:
    return PLANET_HI.get(planet, planet) if lang == "hi" else planet


def _sname(sign: int, lang: str) -> str:
    return (SIGNS_HI if lang == "hi" else SIGNS_EN)[sign - 1]


def _fmt_date(iso: str, lang: str) -> str:
    y, m, _ = iso[:10].split("-")
    return f"{(MONTHS_HI if lang == 'hi' else MONTHS_EN)[int(m) - 1]} {y}"


def _ordinal_house(h: int, lang: str) -> str:
    if lang == "hi":
        return f"भाव {h}"
    suffix = "th" if 10 <= h % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(h % 10, "th")
    return f"{h}{suffix} house"


def _house_info(chart: dict[str, Any], h: int) -> dict[str, Any]:
    asc = int(chart["ascendant_sign"])
    sign = (asc - 1 + h - 1) % 12 + 1
    lord = SIGN_LORD[sign - 1]
    positions = chart["planetary_positions"]
    return {
        "house": h, "sign": sign, "lord": lord,
        "lord_house": positions[lord]["house"],
        "occupants": [p for p, d in positions.items() if d["house"] == h],
    }


def _house_point(info: dict[str, Any], title: str, lang: str) -> str:
    h, lh = info["house"], info["lord_house"]
    natural = h in HOUSE_STRAINED and lh in HOUSE_STRAINED  # a 6/8/12 lord in 6/8/12 is normal for those houses
    tone_en = ("a supportive placement" if lh in HOUSE_STRONG
               else "a natural placement for this house" if natural
               else "a strained placement (6th/8th/12th)" if lh in HOUSE_STRAINED else "a neutral placement")
    tone_hi = ("सहायक स्थिति" if lh in HOUSE_STRONG
               else "इस भाव के लिए स्वाभाविक स्थिति" if natural
               else "कमज़ोर स्थिति (6/8/12 भाव)" if lh in HOUSE_STRAINED else "सामान्य स्थिति")
    occ = info["occupants"]
    if lang == "hi":
        occ_txt = ("इसमें " + ", ".join(_pname(p, lang) for p in occ) + " स्थित हैं" +
                   (" (शुभ प्रभाव)" if all(p in BENEFICS for p in occ) else " (मिश्रित/कठोर प्रभाव)" if any(p not in BENEFICS for p in occ) else "")
                   ) if occ else "इसमें कोई ग्रह नहीं है"
        return (f"{_ordinal_house(h, lang)} ({title}): {_sname(info['sign'], lang)} राशि; स्वामी {_pname(info['lord'], lang)} "
                f"{_ordinal_house(lh, lang)} में — {tone_hi}। {occ_txt}।")
    occ_txt = (("Occupied by " + ", ".join(occ) +
                (" (benefic influence)" if all(p in BENEFICS for p in occ) else " (mixed/harsh influence)"))
               if occ else "No planets occupy it")
    return (f"{_ordinal_house(h, lang)} ({title}): {_sname(info['sign'], lang)}; its lord {info['lord']} sits in the "
            f"{_ordinal_house(lh, lang)} — {tone_en}. {occ_txt}.")


def _signifies(chart: dict[str, Any], planet: str, houses: list[int]) -> bool:
    asc = int(chart["ascendant_sign"])
    ruled = {h for h in range(1, 13) if SIGN_LORD[(asc - 1 + h - 1) % 12] == planet}
    placed = {chart["planetary_positions"][planet]["house"]}
    return bool((ruled | placed) & set(houses))


def _dasha_point(chart: dict[str, Any], houses: list[int], lang: str) -> str | None:
    active = (chart.get("vimshottari_dasha") or {}).get("active_period") or {}
    md = (active.get("mahadasha") or {}).get("lord")
    ad = (active.get("antardasha") or {}).get("lord")
    if not md or not ad:
        return None
    until = _fmt_date(active["antardasha"]["end_date"], lang)
    linked = [p for p in dict.fromkeys((md, ad)) if _signifies(chart, p, houses)]
    hs = ", ".join(str(h) for h in houses)
    if lang == "hi":
        base = f"चल रही दशा: {_pname(md, lang)} / {_pname(ad, lang)} ({until} तक)। "
        return base + (f"{', '.join(_pname(p, lang) for p in linked)} का इस विषय के भावों ({hs}) से सीधा संबंध है — दशा सहायक।"
                       if linked else f"इस समय की दशा का इस विषय के भावों ({hs}) से सीधा संबंध नहीं है — परिणाम धीमे रह सकते हैं।")
    base = f"Running period: {md} / {ad} (until {until}). "
    return base + (f"{' and '.join(linked)} {'is' if len(linked) == 1 else 'are'} directly tied to the houses for this topic ({hs}) — the period supports it."
                   if linked else f"The current period is not directly tied to this topic's houses ({hs}) — results may be slow.")


def _upcoming_periods(chart: dict[str, Any], houses: list[int], lang: str, limit: int = 3) -> list[dict[str, Any]]:
    today = date.today().isoformat()
    horizon = date.today().replace(year=date.today().year + HORIZON_YEARS).isoformat()
    out: list[dict[str, Any]] = []
    for md in (chart.get("vimshottari_dasha") or {}).get("mahadashas", []):
        for ad in md.get("antardashas", []):
            start, end = ad.get("start_date", ""), ad.get("end_date", "")
            if not start or not end or end <= start or end < today or start > horizon:
                continue
            if _signifies(chart, ad["lord"], houses) and _signifies(chart, md["lord"], houses):
                strength = "strong"
            elif _signifies(chart, ad["lord"], houses):
                strength = "moderate"
            else:
                continue
            out.append({
                "from": max(start, today), "to": end, "strength": strength,
                "label": f"{_fmt_date(max(start, today), lang)} – {_fmt_date(end, lang)}",
                "period": f"{_pname(md['lord'], lang)} / {_pname(ad['lord'], lang)}",
            })
    out.sort(key=lambda w: (w["strength"] != "strong", w["from"]))
    return sorted(out[:limit], key=lambda w: w["from"])


def _goal_windows(pred: dict[str, Any], lang: str, limit: int = 3) -> list[dict[str, Any]]:
    wins = (pred.get("kp_nadi") or {}).get("timing", {}).get("windows", []) or []
    today = date.today().isoformat()
    wins = [w for w in wins if w.get("end_date", "") >= today]
    wins.sort(key=lambda w: (not w.get("passed_dba_threshold"), -float(w.get("dba_score", 0))))
    out = []
    for w in wins[:limit]:
        if w.get("passed_dba_threshold") and w.get("transit_confirmed"):
            strength = "strong"
        elif w.get("passed_dba_threshold"):
            strength = "moderate"
        else:
            strength = "weak"
        label_key = "dba_label_hi" if lang == "hi" else "dba_label"
        period = re.sub(r"\s*\([A-Za-z ]+\)", "", str(w.get(label_key, ""))).replace(" / ", " → ")
        out.append({
            "from": w["start_date"], "to": w["end_date"], "strength": strength,
            "label": f"{_fmt_date(w['start_date'], lang)} – {_fmt_date(w['end_date'], lang)}",
            "period": period,
        })
    return sorted(out, key=lambda w: w["from"])


def _verdict(pred: dict[str, Any]) -> str:
    code, score = pred.get("verdict_code"), float(pred.get("unified_score", 50))
    if code in ("SUCCESS_PROMISED", "PROMISED") or score >= 60:
        return "yes"
    if code in ("CHALLENGING_DELAY", "AVOID") or score < 40:
        return "no"
    return "caution"


HEADLINES = {
    "yes": ("हाँ — कुंडली इस कार्य का समर्थन करती है।", "Yes — your chart supports this."),
    "caution": ("संभव है, पर धैर्य व तैयारी के साथ।", "Possible, with patience and preparation."),
    "no": ("अभी अनुकूल नहीं — विलंब या बाधा संभव है, पहले उपाय करें।", "Not favourable right now — expect delay or obstacles; do the remedy first."),
}


def answer_question(chart: dict[str, Any], question: str, lang: str = "hi") -> dict[str, Any]:
    lang = "en" if lang == "en" else "hi"
    goal, house = classify(question)
    t = (lambda hi, en: hi if lang == "hi" else en)
    followups = [t("मेरी नौकरी कब लगेगी?", "When will I get a job?"),
                 t("शादी का योग कब बनता है?", "When is marriage indicated?"),
                 t("मेरा स्वास्थ्य कैसा रहेगा?", "How will my health be?")]

    if goal:
        title_en, title_hi, houses, _ = GOALS[goal]
        title = t(title_hi, title_en)
        pred = (chart.get("harmonized_event_predictions") or {}).get(goal) or {}
        points = [_house_point(_house_info(chart, houses[0]), title, lang)]
        dp = _dasha_point(chart, houses, lang)
        if dp:
            points.append(dp)
        windows = _goal_windows(pred, lang) or _upcoming_periods(chart, houses, lang)
        if not windows:
            points.append(t(f"अगले {HORIZON_YEARS} वर्षों में इस विषय के लिए कोई स्पष्ट अनुकूल अवधि नहीं मिली।",
                            f"No clearly favourable period was found for this topic in the next {HORIZON_YEARS} years."))
        rem_hi = (pred.get("targeted_remedy") or {})
        remedy = (f"{rem_hi.get('upay_hi', '')} {rem_hi.get('parhez_hi', '')}".strip() if lang == "hi"
                  else " ".join(REMEDY_EN[goal]))
        verdict = _verdict(pred) if pred else "caution"
        return {"intent": "goal", "topic": title, "verdict": verdict,
                "score": round(float(pred["unified_score"])) if pred else None,
                "headline": HEADLINES[verdict][0 if lang == "hi" else 1], "points": points, "windows": windows,
                "remedy": remedy or None, "followups": followups}

    if house:
        title_en, title_hi, _ = HOUSES[house]
        title = t(title_hi, title_en)
        points = [_house_point(_house_info(chart, house), title, lang)]
        dp = _dasha_point(chart, [house], lang)
        if dp:
            points.append(dp)
        windows = _upcoming_periods(chart, [house], lang)
        if not windows:
            points.append(t(f"अगले {HORIZON_YEARS} वर्षों में इस विषय की कोई स्पष्ट अनुकूल अवधि नहीं मिली।",
                            f"No clearly favourable period was found for this topic in the next {HORIZON_YEARS} years."))
        return {"intent": "house", "topic": title, "verdict": None, "score": None,
                "headline": t(f"आपकी कुंडली में «{title}» की स्थिति:", f"What your chart shows about {title.lower()}:"),
                "points": points, "windows": windows, "remedy": None, "followups": followups}

    asc = int(chart["ascendant_sign"])
    moon_sign = ((int(chart["planetary_positions"]["Moon"]["longitude"]) // 30) % 12) + 1
    points = [t(f"लग्न: {_sname(asc, lang)}, चंद्र राशि: {_sname(moon_sign, lang)}।", f"Ascendant: {_sname(asc, lang)}; Moon sign: {_sname(moon_sign, lang)}.")]
    active = (chart.get("vimshottari_dasha") or {}).get("active_period") or {}
    if active.get("mahadasha") and active.get("antardasha"):
        md, ad = active["mahadasha"]["lord"], active["antardasha"]["lord"]
        points.append(t(f"चल रही दशा: {_pname(md, lang)} / {_pname(ad, lang)} ({_fmt_date(active['antardasha']['end_date'], lang)} तक)।",
                        f"Running period: {md} / {ad} (until {_fmt_date(active['antardasha']['end_date'], lang)})."))
    return {"intent": "general", "topic": None, "verdict": None, "score": None,
            "headline": t("मैं इस प्रश्न का विशिष्ट उत्तर नहीं पहचान पाया — नीचे आपकी कुंडली की सामान्य झलक है। कृपया विषय (जैसे नौकरी, विवाह, स्वास्थ्य, विदेश, परिवार) जोड़कर पूछें।",
                          "I couldn't tie that to a specific life area — here is a general snapshot. Try mentioning a topic (job, marriage, health, abroad, family…)."),
            "points": points, "windows": [], "remedy": None, "followups": followups}
