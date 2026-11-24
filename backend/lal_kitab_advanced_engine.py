"""
Pure-Python Advanced Lal Kitab Engine:
1. 35-Year Dasha Cycle (३५-साला चक्र)
2. Masnooi (Compound / Artificial) Planets (मसनूई ग्रह)
3. Special Teva Classifications (अंधी कुंडली, रतौंधी तेवा, धर्मी तेवा)
4. Sacrificial Goat Principle (कुर्बानी का बकरा)

Zero native binary dependencies (pure Python math & standard library).
Strict Hindi formatting: हिंदी शब्द (English Term).
"""

from typing import Any

PLANET_HI = {
    "Sun": "सूर्य",
    "Moon": "चंद्र",
    "Mars": "मंगल",
    "Mercury": "बुध",
    "Jupiter": "बृहस्पति",
    "Venus": "शुक्र",
    "Saturn": "शनि",
    "Rahu": "राहु",
    "Ketu": "केतु"
}

# Classical 35-Year Dasha Cycle durations (Pt. Roop Chand Joshi 1952 Gutka)
LAL_KITAB_35_YEAR_PERIODS = [
    {"planet": "Saturn", "years": 6},
    {"planet": "Rahu", "years": 6},
    {"planet": "Ketu", "years": 3},
    {"planet": "Jupiter", "years": 6},
    {"planet": "Sun", "years": 2},
    {"planet": "Moon", "years": 1},
    {"planet": "Venus", "years": 3},
    {"planet": "Mars", "years": 6},
    {"planet": "Mercury", "years": 2},
]

# Canonical Masnooi (Artificial) Pairs in Lal Kitab
MASNOOI_PAIRS = [
    {
        "pair": ("Sun", "Saturn"),
        "result_planet": "Ketu",
        "nature": "MANDA",
        "title_hi": "सूर्य + शनि = मसनूई केतु (मंद असर)",
        "title_en": "Sun + Saturn = Artificial Ketu (Afflicted)",
        "description_hi": "जब सूर्य और शनि एक साथ हों या दृष्टि संबंध में हों, तो वे मसनूई केतु (Afflicted Ketu) की ऊर्जा उत्पन्न करते हैं, जिससे पिता-पुत्र संबंधों या रीढ़/जोड़ों में कष्ट हो सकता है।",
        "description_en": "Sun and Saturn interacting generate artificial malefic Ketu energy, affecting vitality, joints, and father-son harmony.",
        "remedy_hi": "४३ दिन लगातार काले-सफेद तिल या दोरंगे कंबल का दान करें और भैरव उपासना करें।",
        "remedy_en": "Donate dual-colored blanket or sesame seeds for 43 days and avoid ego disputes."
    },
    {
        "pair": ("Mercury", "Venus"),
        "result_planet": "Jupiter",
        "nature": "SHUBH",
        "title_hi": "बुध + शुक्र = मसनूई बृहस्पति (नेक असर)",
        "title_en": "Mercury + Venus = Artificial Jupiter (Benefic)",
        "description_hi": "बुध (बुद्धि) और शुक्र (कला व आकर्षण) मिलकर मसनूई बृहस्पति (Artificial Jupiter) का निर्माण करते हैं, जो जातक को अपार ज्ञान, धन, ऐश्वर्य और उच्च सामाजिक प्रतिष्ठा प्रदान करता है।",
        "description_en": "Mercury and Venus together form artificial benefic Jupiter, granting wisdom, prosperity, and refined intellect.",
        "remedy_hi": "कुलदेवी/माता-पिता का आशीर्वाद लें और पीले चंदन का तिलक लगाएं।",
        "remedy_en": "Apply yellow sandalwood tilak and respect elders to amplify this benefic union."
    },
    {
        "pair": ("Sun", "Jupiter"),
        "result_planet": "Mars",
        "nature": "SHUBH",
        "title_hi": "सूर्य + बृहस्पति = मसनूई मंगल नेक (शुभ पराक्रम)",
        "title_en": "Sun + Jupiter = Artificial Mars Nek (Benefic)",
        "description_hi": "सूर्य (आत्मा) और बृहस्पति (धर्म) मिलकर मंगल नेक (धार्मिक पराक्रम व सत्यवादिता) बनाते हैं, जिससे जातक साहसी, उच्च पदस्थ और निर्भीक बनता है।",
        "description_en": "Sun and Jupiter unite into artificial benefic Mars, conferring righteous courage, executive leadership, and honor.",
        "remedy_hi": "मीठी रोटी कुत्तों और पक्षियों को डालें और बड़े भाइयों का सम्मान करें।",
        "remedy_en": "Feed sweet roti to birds/dogs and maintain strong moral integrity."
    },
    {
        "pair": ("Mars", "Saturn"),
        "result_planet": "Rahu",
        "nature": "MANDA",
        "title_hi": "मंगल + शनि = मसनूई राहु (दुर्घटना व तनाव)",
        "title_en": "Mars + Saturn = Artificial Rahu (Challenging)",
        "description_hi": "मंगल (अग्नि) और शनि (लोहा) मिलकर मसनूई राहु (कृत्रिम राहु) पैदा करते हैं, जो अचानक चोट, क्रोध, कानूनी विवाद या रक्त विकार का कारण बन सकता है।",
        "description_en": "Mars and Saturn together generate explosive artificial Rahu, prone to sudden conflict, haste, or accidents.",
        "remedy_hi": "चांदी की ठोस गोली अपनी जेब में रखें और नीम के पेड़ को मीठा जल दें।",
        "remedy_en": "Keep a solid silver ball in pocket and avoid rash driving or rash investments."
    },
    {
        "pair": ("Moon", "Rahu"),
        "result_planet": "Ketu",
        "nature": "MANDA",
        "title_hi": "चंद्र + राहु = मसनूई केतु (मानसिक भ्रम व भय)",
        "title_en": "Moon + Rahu = Artificial Ketu (Psychological Stress)",
        "description_hi": "चंद्रमा और राहु की युति मसनूई केतु का रूप लेकर जातक के मन में अकारण भय, अनिद्रा और माता के स्वास्थ्य को कष्ट दे सकती है।",
        "description_en": "Moon afflicted by Rahu mimics artificial Ketu, inducing restlessness and psychic anxiety.",
        "remedy_hi": "शिवलिंग पर कच्चा दूध चढ़ाएं और रात को सिरहाने पानी का लोटा रखकर सुबह कीकर के वृक्ष में डालें।",
        "remedy_en": "Offer raw milk to Shiva lingam and pour bedside water into soil every morning."
    }
]


def calculate_35_year_cycle(running_age: int) -> dict[str, Any]:
    """
    Computes active period in the classical Lal Kitab 35-Year Cycle.
    Cycle 1: Age 1-35
    Cycle 2: Age 36-70
    Cycle 3: Age 71-105
    """
    normalized_age = ((running_age - 1) % 35) + 1  # 1 to 35
    cycle_number = ((running_age - 1) // 35) + 1

    accumulated = 0
    active_planet = None
    start_age_in_cycle = 0
    end_age_in_cycle = 0
    total_years = 0

    timeline = []
    for item in LAL_KITAB_35_YEAR_PERIODS:
        p = item["planet"]
        y = item["years"]
        p_start = accumulated + 1
        p_end = accumulated + y
        accumulated += y

        is_current = (p_start <= normalized_age <= p_end)
        if is_current:
            active_planet = p
            start_age_in_cycle = p_start
            end_age_in_cycle = p_end
            total_years = y

        abs_start = (cycle_number - 1) * 35 + p_start
        abs_end = (cycle_number - 1) * 35 + p_end

        timeline.append({
            "planet": p,
            "planet_hi": PLANET_HI.get(p, p),
            "years": y,
            "cycle_start_age": abs_start,
            "cycle_end_age": abs_end,
            "is_current": is_current
        })

    active_p_hi = PLANET_HI.get(active_planet, active_planet)
    return {
        "running_age": running_age,
        "cycle_number": cycle_number,
        "normalized_age_in_cycle": normalized_age,
        "active_planet": active_planet,
        "active_planet_hi": active_p_hi,
        "period_years": total_years,
        "timeline": timeline,
        "summary_hi": f"लाल किताब ३५-साला चक्र: चक्र {cycle_number} में वर्तमान आयु {running_age} वर्ष पर {active_p_hi} ({active_planet}) का {total_years}-वर्षीय प्रभाव सक्रिय है।",
        "summary_en": f"Lal Kitab 35-Year Cycle: In Cycle {cycle_number} at age {running_age}, the {total_years}-year rulership of {active_planet} is active."
    }


def analyze_masnooi_planets(
    planetary_positions: dict[str, dict[str, Any]]
) -> list[dict[str, Any]]:
    """Detects active Masnooi combinations present in native's chart."""
    active_masnooi = []
    for m in MASNOOI_PAIRS:
        p1, p2 = m["pair"]
        if p1 in planetary_positions and p2 in planetary_positions:
            h1 = int(planetary_positions[p1].get("house", 0))
            h2 = int(planetary_positions[p2].get("house", 0))

            is_conjunction = (h1 == h2 and h1 != 0)
            is_seventh_aspect = (abs(h1 - h2) == 6)

            if is_conjunction or is_seventh_aspect:
                active_masnooi.append({
                    "planets": [p1, p2],
                    "planets_hi": [PLANET_HI.get(p1, p1), PLANET_HI.get(p2, p2)],
                    "result_planet": m["result_planet"],
                    "result_planet_hi": PLANET_HI.get(m["result_planet"], m["result_planet"]),
                    "houses": [h1, h2],
                    "connection_type": "युति (Conjunction)" if is_conjunction else "समसप्तक दृष्टि (7th Aspect)",
                    "connection_type_en": "Conjunction" if is_conjunction else "7th Aspect",
                    "nature": m["nature"],
                    "title_hi": m["title_hi"],
                    "title_en": m["title_en"],
                    "description_hi": m["description_hi"],
                    "description_en": m["description_en"],
                    "remedy_hi": m["remedy_hi"],
                    "remedy_en": m["remedy_en"]
                })
    return active_masnooi


def evaluate_special_teva(
    planetary_positions: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    """
    Evaluates:
    - Andhi Kundali (अंधी कुंडली): House 10 vacant or mutually inimical.
    - Ratondhi Teva (रतौंधी तेवा): Sun in 1 and Saturn in 7.
    - Dharmi Teva (धर्मी तेवा): Natural protective arrangements.
    - Qurbani Ka Bakra (कुर्बानी का बकरा): Sacrificial goat planet when afflicting malefic strikes.
    """
    h10_planets = [p for p, d in planetary_positions.items() if int(d.get("house", 0)) == 10]
    h1_planets = [p for p, d in planetary_positions.items() if int(d.get("house", 0)) == 1]
    h7_planets = [p for p, d in planetary_positions.items() if int(d.get("house", 0)) == 7]
    h4_planets = [p for p, d in planetary_positions.items() if int(d.get("house", 0)) == 4]

    # Andhi Kundali check
    is_andhi = False
    andhi_reason_hi = ""
    andhi_remedy_hi = ""
    if len(h10_planets) == 0:
        is_andhi = True
        andhi_reason_hi = "दशम भाव (कर्म व दृष्टि केंद्र) रिक्त होने से यह अंधी कुंडली (१० अंधे) मानी जाती है।"
        andhi_remedy_hi = "१० दृष्टिहीन व्यक्तियों को भोजन कराएं या बादाम मंदिर में रखकर आधे घर लाकर रखें।"
    elif ("Saturn" in h10_planets and "Sun" in h10_planets) or ("Mars" in h10_planets and "Venus" in h10_planets):
        is_andhi = True
        andhi_reason_hi = "दशम भाव में परस्पर शत्रु ग्रहों की युति से कर्म क्षेत्र में टकराव व दृष्टि दोष उत्पन्न होता है।"
        andhi_remedy_hi = "दशम भाव की शांति हेतु भैरव दर्शन करें और तांबे का सिक्का बहते पानी में प्रवाहित करें।"

    # Ratondhi Teva check
    is_ratondhi = ("Sun" in h1_planets and "Saturn" in h7_planets)
    ratondhi_desc_hi = (
        "लग्न में सूर्य और सप्तम में शनि होने से यह रतौंधी तेवा (Night-Blindness Teva) कहलाता है। दिन में लिए गए निर्णय सही रहते हैं, परंतु संध्या या रात्रि में कोई भी बड़ा वित्तीय या व्यक्तिगत फैसला न लें।"
        if is_ratondhi else ""
    )

    # Dharmi Teva
    is_dharmi = False
    dharmi_reason_hi = ""
    if "Jupiter" in h1_planets or "Moon" in h4_planets:
        is_dharmi = True
        dharmi_reason_hi = "गुरु लग्न में अथवा चंद्र चतुर्थ भाव में स्थित होने से संपूर्ण कुंडली को ईश्वरीय सुरक्षा (धर्मी तेवा) प्राप्त है।"
    elif "Saturn" in [p for p, d in planetary_positions.items() if int(d.get("house", 0)) == 11]:
        is_dharmi = True
        dharmi_reason_hi = "शनि एकादश भाव में स्थित होने से स्वतः धर्मी रक्षक का कार्य करता है।"

    # Sacrificial Goat (कुर्बानी का बकरा)
    sacrificial_goats = []
    # Sun afflicted by Saturn -> Ketu sacrificed
    if ("Saturn" in h1_planets and "Sun" in h1_planets) or abs(int(planetary_positions.get("Sun", {}).get("house", 0)) - int(planetary_positions.get("Saturn", {}).get("house", 0))) == 6:
        sacrificial_goats.append({
            "target": "Sun",
            "striker": "Saturn",
            "sacrificed": "Ketu",
            "sacrificed_hi": "केतु (संतान व घुटने/रीढ़)",
            "guidance_hi": "सूर्य पर शनि का वार होने से सबसे पहले केतु (संतान या नसों/जोड़ों) पर असर पड़ता है। कुत्ते को गुड़-रोटी देकर केतु की रक्षा करें।"
        })
    # Jupiter afflicted by Rahu -> Ketu sacrificed
    if abs(int(planetary_positions.get("Jupiter", {}).get("house", 0)) - int(planetary_positions.get("Rahu", {}).get("house", 0))) in [0, 6]:
        sacrificial_goats.append({
            "target": "Jupiter",
            "striker": "Rahu",
            "sacrificed": "Ketu",
            "sacrificed_hi": "केतु (संतान व ननिहाल पक्ष)",
            "guidance_hi": "गुरु पर राहु के प्रहार में केतु बलि का बकरा बनता है। कान में सोना पहनें और केसर का तिलक लगाएं।"
        })
    # Mars afflicted by Saturn -> Sun sacrificed
    if abs(int(planetary_positions.get("Mars", {}).get("house", 0)) - int(planetary_positions.get("Saturn", {}).get("house", 0))) in [0, 6]:
        sacrificial_goats.append({
            "target": "Mars",
            "striker": "Saturn",
            "sacrificed": "Sun",
            "sacrificed_hi": "सूर्य (सम्मान व पिता)",
            "guidance_hi": "मंगल-शनि के टकराव में सूर्य (प्रतिष्ठा व पिता) को हानि पहुंचती है। तांबे के पात्र से सूर्य को जल दें।"
        })

    return {
        "andhi_kundali": {
            "detected": is_andhi,
            "reason_hi": andhi_reason_hi,
            "remedy_hi": andhi_remedy_hi
        },
        "ratondhi_teva": {
            "detected": is_ratondhi,
            "description_hi": ratondhi_desc_hi
        },
        "dharmi_teva": {
            "detected": is_dharmi,
            "reason_hi": dharmi_reason_hi
        },
        "sacrificial_goats": sacrificial_goats
    }


def calculate_lal_kitab_advanced(
    planetary_positions: dict[str, dict[str, Any]],
    running_age: int
) -> dict[str, Any]:
    """Master calculator for advanced Lal Kitab concepts."""
    cycle_info = calculate_35_year_cycle(running_age)
    masnooi_list = analyze_masnooi_planets(planetary_positions)
    teva_info = evaluate_special_teva(planetary_positions)

    return {
        "cycle_35_year": cycle_info,
        "active_masnooi_planets": masnooi_list,
        "special_teva": teva_info
    }
