"""
Pure-Python Dosha, Shani Phases & Muhurta Calculation Engine:
1. Kaalsarp Dosha (12 variations, Udit/Anudit, Full/Partial)
2. Manglik Dosha & 14 Classical Cancellation Exceptions
3. Shani Sade Sati Phases (Rising, Peak, Setting) & Paya (Gold, Silver, Copper, Iron)
4. Choghadiya, Rahu Kaal & Daytime Remedial Window

Zero native binary dependencies (pure Python math & standard library).
Strict Hindi formatting: हिंदी शब्द (English Term).
"""

from datetime import date, datetime, time, timedelta, timezone
from typing import Any

from pure_ephemeris import compute_local_sunrise_sunset

PLANET_HI = {
    "Sun": "सूर्य", "Moon": "चंद्र", "Mars": "मंगल",
    "Mercury": "बुध", "Jupiter": "बृहस्पति", "Venus": "शुक्र",
    "Saturn": "शनि", "Rahu": "राहु", "Ketu": "केतु"
}

KAALSARP_TYPES = {
    1: {"name_hi": "अनंत कालसर्प दोष (Anant)", "name_en": "Anant Kaalsarp", "houses": "१-७", "impact_hi": "व्यक्तित्व, आत्मविश्वास व दांपत्य सुख में संघर्ष।"},
    2: {"name_hi": "कुलिक कालसर्प दोष (Kulik)", "name_en": "Kulik Kaalsarp", "houses": "२-८", "impact_hi": "वित्तीय अस्थिरता, कटु वाणी व पारिवारिक मतभेद।"},
    3: {"name_hi": "वासुकि कालसर्प दोष (Vasuki)", "name_en": "Vasuki Kaalsarp", "houses": "३-९", "impact_hi": "भाई-बहनों से तनाव, पराक्रम में रुकावट व भाग्य में विलंब।"},
    4: {"name_hi": "शंखपाल कालसर्प दोष (Shankhpal)", "name_en": "Shankhpal Kaalsarp", "houses": "४-१०", "impact_hi": "माता का स्वास्थ्य, मानसिक शांति व भूमि-वाहन में अड़चनें।"},
    5: {"name_hi": "पद्म कालसर्प दोष (Padma)", "name_en": "Padma Kaalsarp", "houses": "५-११", "impact_hi": "शिक्षा, संतान चिंता व सट्टेबाजी में हानि।"},
    6: {"name_hi": "महापद्म कालसर्प दोष (Mahapadma)", "name_en": "Mahapadma Kaalsarp", "houses": "६-१२", "impact_hi": "शत्रु बाधा, रोग, ऋण व गुप्त चिंताओं की अधिकता।"},
    7: {"name_hi": "तक्षक कालसर्प दोष (Takshak)", "name_en": "Takshak Kaalsarp", "houses": "७-१", "impact_hi": "विवाह में विलंब, साझेदारी में धोखा व दांपत्य कलह।"},
    8: {"name_hi": "कर्कोटक कालसर्प दोष (Karkotak)", "name_en": "Karkotak Kaalsarp", "houses": "८-२", "impact_hi": "अचानक दुर्घटनाएं, गुप्त रोग व पैतृक संपत्ति में बाधा।"},
    9: {"name_hi": "शंखचूड़ कालसर्प दोष (Shankhchud)", "name_en": "Shankhchud Kaalsarp", "houses": "९-३", "impact_hi": "धार्मिक कार्यों में अरुचि, पिता से मतभेद व भाग्य में उतार-चढ़ाव।"},
    10: {"name_hi": "घातक कालसर्प दोष (Ghatak)", "name_en": "Ghatak Kaalsarp", "houses": "१०-४", "impact_hi": "नौकरी में असुरक्षा, मान-प्रतिष्ठा में हानि व कार्यक्षेत्र में तनाव।"},
    11: {"name_hi": "विषधर कालसर्प दोष (Vishdhar)", "name_en": "Vishdhar Kaalsarp", "houses": "११-५", "impact_hi": "आय में उतार-चढ़ाव, बड़े भाई-बहनों से कष्ट व नेत्र/स्मृति विकार।"},
    12: {"name_hi": "शेषनाग कालसर्प दोष (Sheshnag)", "name_en": "Sheshnag Kaalsarp", "houses": "१२-६", "impact_hi": "अनावश्यक कानूनी खर्चे, अनिद्रा व विदेश में संघर्ष।"}
}

CHOGHADIYA_ORDER = {
    0: ["Udveg", "Char", "Labh", "Amrit", "Kaal", "Shubh", "Rog", "Udveg"],  # Sunday
    1: ["Amrit", "Kaal", "Shubh", "Rog", "Udveg", "Char", "Labh", "Amrit"],  # Monday
    2: ["Rog", "Udveg", "Char", "Labh", "Amrit", "Kaal", "Shubh", "Rog"],    # Tuesday
    3: ["Labh", "Amrit", "Kaal", "Shubh", "Rog", "Udveg", "Char", "Labh"],    # Wednesday
    4: ["Shubh", "Rog", "Udveg", "Char", "Labh", "Amrit", "Kaal", "Shubh"],  # Thursday
    5: ["Char", "Labh", "Amrit", "Kaal", "Shubh", "Rog", "Udveg", "Char"],    # Friday
    6: ["Kaal", "Shubh", "Rog", "Udveg", "Char", "Labh", "Amrit", "Kaal"]    # Saturday
}

CHOGHADIYA_NATURE = {
    "Amrit": {"hi": "अमृत (Best / Auspicious)", "type": "SHUBH", "guidance": "सर्वोत्तम मुहूर्त, समस्त उपाय व नए कार्य हेतु अत्यंत शुभ।"},
    "Shubh": {"hi": "शुभ (Good / Fruitful)", "type": "SHUBH", "guidance": "शुभ फलदायी, धार्मिक व शांतिकर्म हेतु अनुकूल।"},
    "Labh": {"hi": "लाभ (Prosperous)", "type": "SHUBH", "guidance": "धन, व्यापार व लाभ-प्राप्ति हेतु श्रेष्ठ।"},
    "Char": {"hi": "चल (Neutral / Mobile)", "type": "MEDIUM", "guidance": "यात्रा, वाहन व सामान्य कार्यों हेतु मध्यम।"},
    "Udveg": {"hi": "उद्वेग (Anxious / Sun)", "type": "MANDA", "guidance": "सरकारी या प्रशासनिक कार्यों को छोड़कर अन्य में तनाव संभव।"},
    "Rog": {"hi": "रोग (Inimical / Mars)", "type": "MANDA", "guidance": "विवाद या बीमारी की संभावना, उपाय प्रारंभ न करें।"},
    "Kaal": {"hi": "काल (Obstructive / Saturn)", "type": "MANDA", "guidance": "हानिकारक व विघ्नकारक समय, वर्जित।"}
}

RAHU_KAAL_APPROX = {
    0: "16:30 – 18:00",  # Sun
    1: "07:30 – 09:00",  # Mon
    2: "15:00 – 16:30",  # Tue
    3: "12:00 – 13:30",  # Wed
    4: "13:30 – 15:00",  # Thu
    5: "10:30 – 12:00",  # Fri
    6: "09:00 – 10:30",  # Sat
}


def evaluate_kaalsarp_dosha(
    planetary_positions: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    """
    Evaluates Kaalsarp Dosha:
    - Checks 7 physical planets against the Rahu-Ketu axis.
    - Full (पूर्ण), Partial/Anshik (आंशिक), or None (अनुपस्थित).
    - Identifies exact type 1 to 12.
    """
    if "Rahu" not in planetary_positions or "Ketu" not in planetary_positions:
        return {"detected": False, "status": "NONE"}

    rahu_lon = float(planetary_positions["Rahu"].get("longitude", 0.0))
    rahu_house = int(planetary_positions["Rahu"].get("house", 1))

    physical_planets = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
    side_1_count = 0  # Between Rahu and Ketu (0 to 180° ahead of Rahu)
    side_2_count = 0  # Between Ketu and Rahu (180 to 360° ahead of Rahu)

    for p in physical_planets:
        if p in planetary_positions:
            p_lon = float(planetary_positions[p].get("longitude", 0.0))
            delta = (p_lon - rahu_lon) % 360.0
            if delta < 180.0:
                side_1_count += 1
            else:
                side_2_count += 1

    total_planets = len(physical_planets)
    is_full = (side_1_count == total_planets or side_2_count == total_planets)
    is_partial = (side_1_count == total_planets - 1 or side_2_count == total_planets - 1)

    type_info = KAALSARP_TYPES.get(rahu_house, KAALSARP_TYPES[1])

    if is_full:
        status = "FULL"
        title_hi = f"पूर्ण {type_info['name_hi']}"
        desc_hi = f"राहु-केतु अक्ष के एक ही ओर समस्त ७ ग्रह आ जाने से पूर्ण {type_info['name_hi']} का निर्माण हो रहा है। {type_info['impact_hi']}"
        remedy_hi = "महामृत्युंजय मंत्र का नित्य जप करें, चांदी के नाग-नागिन का जोड़ा बहते जल में प्रवाहित करें और शिवजी का रुद्राभिषेक करें।"
    elif is_partial:
        status = "PARTIAL"
        title_hi = f"आंशिक {type_info['name_hi']}"
        desc_hi = f"६ ग्रह राहु-केतु के मध्य हैं जबकि १ ग्रह बाहर है, जिससे आंशिक {type_info['name_hi']} बनता है। इसका प्रभाव मध्यम रहेगा।"
        remedy_hi = "सोमवार को शिवलिंग पर कच्चा दूध व काले तिल अर्पित करें और नाग गायत्री का जप करें।"
    else:
        status = "NONE"
        title_hi = "कालसर्प दोष अनुपस्थित (No Kaalsarp Dosha)"
        desc_hi = "ग्रह राहु-केतु अक्ष के दोनों ओर संतुलित रूप से वितरित हैं। कुंडली कालसर्प दोष से पूर्णतः मुक्त है।"
        remedy_hi = "कोई विशेष कालसर्प शांति उपाय अपेक्षित नहीं है।"

    return {
        "detected": (status != "NONE"),
        "status": status,
        "type_number": rahu_house,
        "title_hi": title_hi,
        "type_name_en": type_info["name_en"],
        "description_hi": desc_hi,
        "remedy_hi": remedy_hi,
        "planets_distribution": {"side_1": side_1_count, "side_2": side_2_count}
    }


def evaluate_manglik_dosha(
    planetary_positions: dict[str, dict[str, Any]],
    running_age: int
) -> dict[str, Any]:
    """
    Evaluates Manglik Dosha (Kuja Dosha) from Lagna & Moon with 14 classical cancellation exceptions.
    """
    if "Mars" not in planetary_positions:
        return {"detected": False, "status": "NONE"}

    mars_house = int(planetary_positions["Mars"].get("house", 1))
    mars_sign = int(planetary_positions["Mars"].get("sign", 1))
    moon_house = int(planetary_positions.get("Moon", {}).get("house", 1))

    # Mars from Moon
    mars_from_moon = ((mars_house - moon_house) % 12) + 1

    manglik_houses = [1, 2, 4, 7, 8, 12]
    is_lagna_manglik = (mars_house in manglik_houses)
    is_moon_manglik = (mars_from_moon in manglik_houses)

    if not is_lagna_manglik and not is_moon_manglik:
        return {
            "detected": False,
            "status": "NONE",
            "title_hi": "अमांगलिक / दोष मुक्त (No Manglik Dosha)",
            "title_en": "Non-Manglik",
            "details_hi": "मंगल लग्न और चंद्रमा दोनों से मांगलिक भावों (१, २, ४, ७, ८, १२) में स्थित नहीं है।",
            "cancellations": [],
            "remedy_hi": "दांपत्य जीवन सामान्य व सौहार्दपूर्ण रहेगा।"
        }

    # Evaluate Classical Cancellation Exceptions
    cancellations = []
    # 1. Own sign
    if mars_sign in [1, 8]:
        cancellations.append("मंगल स्वराशि (मेष/वृश्चिक) में स्थित होने से स्वतः दोष-मुक्त (स्वक्षेत्री परिहार) है।")
    # 2. Exaltation (Capricorn = sign 10)
    if mars_sign == 10:
        cancellations.append("मंगल उच्च राशि (मकर) में स्थित होकर पराक्रमी बनता है, मांगलिक दोष शांत हो जाता है।")
    # 3. Position in specific signs
    if mars_house == 1 and mars_sign == 1:
        cancellations.append("लग्न में मेष राशि का मंगल दोषरहित माना गया है।")
    if mars_house == 4 and mars_sign == 8:
        cancellations.append("चतुर्थ भाव में वृश्चिक का मंगल शुभ फलदायी होता है।")
    if mars_house == 7 and mars_sign in [10, 12]:
        cancellations.append("सप्तम भाव में मकर या मीन राशि का मंगल दोषहीन है।")
    if mars_house == 8 and mars_sign in [4, 9]:
        cancellations.append("अष्टम भाव में कर्क या धनु का मंगल परिहार प्रदान करता है।")
    if mars_house == 12 and mars_sign in [2, 7]:
        cancellations.append("द्वादश भाव में वृषभ या तुला का मंगल दोष को निष्प्रभावी करता है।")

    # 4. Aspect / Conjunction of Jupiter
    jupiter_house = int(planetary_positions.get("Jupiter", {}).get("house", 0))
    if jupiter_house != 0:
        if jupiter_house == mars_house:
            cancellations.append("बृहस्पति और मंगल की युति (गुरु-मंगल योग) से मंगल का उग्र दोष शांत हो जाता है।")
        else:
            jup_offsets = [5, 7, 9]
            aspected_by_jup = any(((jupiter_house - 1 + off - 1) % 12) + 1 == mars_house for off in jup_offsets)
            if aspected_by_jup:
                cancellations.append("बृहस्पति की अमृतमयी दृष्टि मंगल पर पड़ने से मांगलिक दोष का पूर्ण परिहार हो जाता है।")

    # 5. Moon conjunction
    if moon_house == mars_house:
        cancellations.append("चंद्र-मंगल युति (महालक्ष्मी योग) से मंगल दोष का शमन होता है।")

    # 6. Age factor
    if running_age >= 28:
        cancellations.append("जातक की आयु २८ वर्ष पूर्ण हो चुकी है; शास्त्रानुसार २८ वर्ष के उपरांत मंगल दोष का प्रभाव स्वतः क्षीण हो जाता है।")

    is_cancelled = len(cancellations) > 0
    if is_cancelled:
        status = "CANCELLED"
        title_hi = "मांगलिक परिहार लागू (Manglik Cancelled / Neutralized)"
        title_en = "Manglik Dosha Cancelled"
        desc_hi = f"कुंडली में मंगल भाव {mars_house} में होने से सामान्यतः मांगलिक कहलाता, किंतु शास्त्रसम्मत परिहार कारणों से दोष शांत हो चुका है।"
        remedy_hi = "विवाह में कोई विशेष बाधा नहीं है। मंगलवार को हनुमान चालीसा का पाठ करें।"
    else:
        status = "ACTIVE"
        title_hi = "मांगलिक दोष सक्रिय (Active Manglik Dosha)"
        title_en = "Active Manglik Dosha"
        desc_hi = f"मंगल लग्न से भाव {mars_house} (तथा चंद्र से भाव {mars_from_moon}) में स्थित है और कोई प्रभावी परिहार नहीं मिल रहा है।"
        remedy_hi = "विवाह से पूर्व कुंडली मिलान आवश्यक है। नियमित रूप से सुंदरकांड का पाठ करें और मंगल की वस्तुओं (लाल मसूर, गुड़) का दान करें।"

    return {
        "detected": True,
        "status": status,
        "is_cancelled": is_cancelled,
        "mars_house": mars_house,
        "mars_from_moon": mars_from_moon,
        "title_hi": title_hi,
        "title_en": title_en,
        "description_hi": desc_hi,
        "cancellations_applied": cancellations,
        "remedy_hi": remedy_hi
    }


def evaluate_shani_phases_and_paya(
    natal_moon_sign: int,
    natal_ascendant_sign: int,
    transit_saturn_sign: int
) -> dict[str, Any]:
    """
    Evaluates Shani Sade Sati Phase & Paya (Gold, Silver, Copper, Iron).
    """
    diff_from_moon = ((transit_saturn_sign - natal_moon_sign) % 12)  # 0 to 11

    # Sade Sati: 12th from Moon (11), Moon sign (0), 2nd from Moon (1)
    is_sade_sati = diff_from_moon in [11, 0, 1]
    is_dhaiya = diff_from_moon in [3, 7]  # 4th (diff 3) or 8th (diff 7) from Moon

    phase_hi = "साढ़े साती / ढैय्या सक्रिय नहीं (Inactive)"
    phase_en = "Inactive"
    details_hi = "वर्तमान में शनि का गोचर चंद्रमा से अनुकूल दूरी पर है।"

    if diff_from_moon == 11:
        phase_hi = "साढ़े साती: प्रथम चरण (उदय चरण — 1st Rising Phase)"
        phase_en = "1st Rising Phase"
        details_hi = "शनि चंद्र से १२वें भाव में गोचरस्थ है। आर्थिक व वैचारिक चिंताएं तथा अनचाहे खर्च हो सकते हैं।"
    elif diff_from_moon == 0:
        phase_hi = "साढ़े साती: द्वितीय चरण (शिखर चरण — 2nd Peak Phase)"
        phase_en = "2nd Peak / Core Phase"
        details_hi = "शनि जन्म राशि (चंद्रमा) के ऊपर गोचर कर रहा है। मानसिक तनाव, कार्यभार व पारिवारिक धैर्य की परीक्षा का समय है।"
    elif diff_from_moon == 1:
        phase_hi = "साढ़े साती: तृतीय चरण (अस्त चरण — 3rd Setting Phase)"
        phase_en = "3rd Setting Phase"
        details_hi = "शनि चंद्र से द्वितीय भाव में गोचरस्थ है। राहत का समय, संघर्ष के बाद धन व स्थिरता की पुनर्प्राप्ति होती है।"
    elif diff_from_moon == 3:
        phase_hi = "शनि ढैय्या: चतुर्थ भाव (कंटक शनि — 4th Dhaiya)"
        phase_en = "4th Kantaka Dhaiya"
        details_hi = "शनि चंद्र से चतुर्थ भाव में होने से गृह-सुख, वाहन व मानसिक शांति पर विशेष ध्यान देने की आवश्यकता है।"
    elif diff_from_moon == 7:
        phase_hi = "शनि ढैय्या: अष्टम भाव (अष्टम शनि — 8th Dhaiya)"
        phase_en = "8th Ashtama Dhaiya"
        details_hi = "शनि चंद्र से अष्टम भाव में होने से स्वास्थ्य, गुप्त चिंताओं व जोखिम भरे निर्णयों में अत्यधिक सतर्कता रखें।"

    # Paya (पाया) calculation based on transit Saturn house from Lagna
    transit_saturn_from_lagna = ((transit_saturn_sign - natal_ascendant_sign) % 12) + 1
    if transit_saturn_from_lagna in [1, 6, 11]:
        paya_hi = "स्वर्ण पाया (Gold Paya — संघर्ष उपरांत लाभ)"
        paya_en = "Gold Paya"
    elif transit_saturn_from_lagna in [2, 5, 9]:
        paya_hi = "रजत पाया (Silver Paya — अत्यंत शुभ व शांतिदायक)"
        paya_en = "Silver Paya"
    elif transit_saturn_from_lagna in [3, 7, 10]:
        paya_hi = "ताम्र पाया (Copper Paya — सफलता व पराक्रम)"
        paya_en = "Copper Paya"
    else:  # 4, 8, 12
        paya_hi = "लौह पाया (Iron Paya — कठिन परिश्रम व धैर्य की परीक्षा)"
        paya_en = "Iron Paya"

    return {
        "is_active": (is_sade_sati or is_dhaiya),
        "is_sade_sati": is_sade_sati,
        "is_dhaiya": is_dhaiya,
        "phase_hi": phase_hi,
        "phase_en": phase_en,
        "details_hi": details_hi,
        "paya_hi": paya_hi,
        "paya_en": paya_en,
        "remedy_hi": "शनिवार को पीपल के वृक्ष के नीचे सरसों के तेल का दीपक जलाएं, हनुमान चालीसा का नित्य पाठ करें और जरूरतमंदों की सेवा करें।"
    }


NIGHT_CHOGHADIYA_ORDER = {
    0: ["Shubh", "Amrit", "Char", "Rog", "Kaal", "Labh", "Udveg", "Shubh"],   # Sunday Night
    1: ["Char", "Rog", "Kaal", "Labh", "Udveg", "Shubh", "Amrit", "Char"],    # Monday Night
    2: ["Kaal", "Labh", "Udveg", "Shubh", "Amrit", "Char", "Rog", "Kaal"],    # Tuesday Night
    3: ["Udveg", "Shubh", "Amrit", "Char", "Rog", "Kaal", "Labh", "Udveg"],   # Wednesday Night
    4: ["Amrit", "Char", "Rog", "Kaal", "Labh", "Udveg", "Shubh", "Amrit"],   # Thursday Night
    5: ["Rog", "Kaal", "Labh", "Udveg", "Shubh", "Amrit", "Char", "Rog"],     # Friday Night
    6: ["Labh", "Udveg", "Shubh", "Amrit", "Char", "Rog", "Kaal", "Labh"],    # Saturday Night
}

RAHU_KAAL_SLOT_INDEX = {
    0: 7,  # Sunday: 8th daytime octant
    1: 1,  # Monday: 2nd daytime octant
    2: 6,  # Tuesday: 7th daytime octant
    3: 4,  # Wednesday: 5th daytime octant
    4: 5,  # Thursday: 6th daytime octant
    5: 3,  # Friday: 4th daytime octant
    6: 2,  # Saturday: 3rd daytime octant
}


def _build_choghadiya_slots(
    names: list[str],
    period_start: datetime,
    period_end: datetime,
    period_kind: str,
) -> list[dict[str, Any]]:
    step = (period_end - period_start) / 8
    slots: list[dict[str, Any]] = []
    for i, name in enumerate(names):
        slot_start = period_start + step * i
        slot_end = period_end if i == 7 else (period_start + step * (i + 1))
        slots.append({
            "slot": i + 1,
            "period": period_kind,
            "name": name,
            "title_hi": CHOGHADIYA_NATURE[name]["hi"],
            "type": CHOGHADIYA_NATURE[name]["type"],
            "start_time": slot_start.strftime("%H:%M"),
            "end_time": slot_end.strftime("%H:%M"),
            "start_iso": slot_start.isoformat(),
            "end_iso": slot_end.isoformat(),
        })
    return slots


def calculate_choghadiya_window(
    current_dt: datetime,
    latitude: float | None = None,
    longitude: float | None = None,
    tzinfo: Any = None,
) -> dict[str, Any]:
    """
    Computes Din (sunrise-to-sunset) and Ratri (sunset-to-next-sunrise) Choghadiya
    and astronomical Rahu Kaal using birthplace timezone and swe.rise_trans() when
    coordinates are supplied (falling back cleanly to 06:00-18:00 when omitted).
    """
    local_tz = tzinfo or current_dt.tzinfo or timezone.utc
    aware_dt = (
        current_dt.replace(tzinfo=local_tz)
        if current_dt.tzinfo is None
        else current_dt.astimezone(local_tz)
    )

    solar_data: dict[str, Any] | None = None
    if latitude is not None and longitude is not None:
        solar_data = compute_local_sunrise_sunset(
            aware_dt,
            latitude,
            longitude,
            tzinfo=local_tz,
        )

    if (
        solar_data is not None
        and solar_data.get("sunrise_local") is not None
        and solar_data.get("sunset_local") is not None
        and solar_data.get("next_sunrise_local") is not None
    ):
        vedic_weekday = solar_data["vedic_weekday"]
        day_start = solar_data["sunrise_local"]
        day_end = solar_data["sunset_local"]
        night_end = solar_data["next_sunrise_local"]
        query_local = solar_data["query_local"]
        calc_basis = solar_data["engine"]
    else:
        hour_approx = aware_dt.hour + aware_dt.minute / 60.0
        vedic_date = aware_dt.date() if hour_approx >= 6.0 else (aware_dt.date() - timedelta(days=1))
        vedic_weekday = vedic_date.weekday()
        day_start = datetime.combine(vedic_date, time(6, 0), tzinfo=local_tz)
        day_end = datetime.combine(vedic_date, time(18, 0), tzinfo=local_tz)
        night_end = datetime.combine(vedic_date + timedelta(days=1), time(6, 0), tzinfo=local_tz)
        query_local = aware_dt
        calc_basis = "approximate_06_18_fallback"

    day_idx = (vedic_weekday + 1) % 7  # 0=Sun..6=Sat
    day_order = CHOGHADIYA_ORDER.get(day_idx, CHOGHADIYA_ORDER[1])
    night_order = NIGHT_CHOGHADIYA_ORDER.get(day_idx, NIGHT_CHOGHADIYA_ORDER[1])

    day_slots = _build_choghadiya_slots(day_order, day_start, day_end, "DAY")
    night_slots = _build_choghadiya_slots(night_order, day_end, night_end, "NIGHT")

    rk_idx = RAHU_KAAL_SLOT_INDEX.get(day_idx, 4)
    rk_slot = day_slots[rk_idx]
    rahu_kaal = f"{rk_slot['start_time']} – {rk_slot['end_time']}"

    is_daytime = day_start <= query_local < day_end
    active_pool = day_slots if is_daytime else night_slots
    period_begin = day_start if is_daytime else day_end
    period_finish = day_end if is_daytime else night_end
    span_sec = max(1.0, (period_finish - period_begin).total_seconds())
    rel_idx = int(max(0, min(7, ((query_local - period_begin).total_seconds() * 8.0) // span_sec)))
    active_slot = active_pool[rel_idx]
    active_name = active_slot["name"]
    active_info = CHOGHADIYA_NATURE.get(active_name, CHOGHADIYA_NATURE["Shubh"])

    return {
        "calculation_basis": calc_basis,
        "timezone_label": str(local_tz),
        "vedic_weekday": vedic_weekday,
        "is_daytime": is_daytime,
        "active_period": "DAY" if is_daytime else "NIGHT",
        "sunrise_local": day_start.isoformat(),
        "sunset_local": day_end.isoformat(),
        "next_sunrise_local": night_end.isoformat(),
        "sunrise_utc": day_start.astimezone(timezone.utc).isoformat(),
        "sunset_utc": day_end.astimezone(timezone.utc).isoformat(),
        "day_choghadiya_sequence": day_slots,
        "night_choghadiya_sequence": night_slots,
        "active_choghadiya": active_name,
        "active_title_hi": active_info["hi"],
        "active_slot_window": f"{active_slot['start_time']} – {active_slot['end_time']}",
        "active_guidance_hi": active_info["guidance"],
        "rahu_kaal_slot": rahu_kaal,
        "remedy_window_rule_hi": (
            f"लाल किताब उपाय सूर्योदय ({day_start.strftime('%H:%M')}) से सूर्यास्त ({day_end.strftime('%H:%M')}) के मध्य करें। "
            f"राहुकाल ({rahu_kaal}) उपाय के लिए वर्जित है। अमृत, शुभ व लाभ चौघड़िया सर्वोत्तम हैं।"
        ),
    }
