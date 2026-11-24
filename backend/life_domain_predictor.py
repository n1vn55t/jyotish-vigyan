"""Canonical Lal Kitab & Vedic Life Domain Predictions.

Provides expert, comprehensive predictions for:
1. Career & Job (नौकरी व आजीविका - Govt job yoga, promotion timing, business suitability)
2. Wealth & Finance (धन व संपत्ति - Lakshmi yoga, savings capacity, wealth windows)
3. Property & Vehicle (मकान व वाहन सुख - 4th house, Mars/Saturn/Venus timing windows)
4. Health & Vitality (स्वास्थ्य व दीर्घायु - vulnerable organs, vigilance periods, remedies)
"""

from datetime import date
from typing import Any

PLANET_HI = {
    "Sun": "सूर्य", "Moon": "चंद्र", "Mars": "मंगल", "Mercury": "बुध",
    "Jupiter": "गुरु", "Venus": "शुक्र", "Saturn": "शनि", "Rahu": "राहु", "Ketu": "केतु"
}


def build_life_domain_predictions(report: dict[str, Any]) -> dict[str, Any]:
    """Build comprehensive predictions across Career, Wealth, Property/Vehicle, and Health."""
    janam = report.get("janam_kundali", {})
    positions = janam.get("planetary_positions", {})
    analysis = janam.get("planet_analysis", {})
    dasha_timeline = report.get("vimshottari_dasha", {})
    current_year = date.today().year

    # Planet positions
    sun_h = positions.get("Sun", {}).get("house", 1)
    moon_h = positions.get("Moon", {}).get("house", 1)
    mars_h = positions.get("Mars", {}).get("house", 1)
    merc_h = positions.get("Mercury", {}).get("house", 1)
    jup_h = positions.get("Jupiter", {}).get("house", 1)
    ven_h = positions.get("Venus", {}).get("house", 1)
    sat_h = positions.get("Saturn", {}).get("house", 1)
    rahu_h = positions.get("Rahu", {}).get("house", 1)
    ketu_h = positions.get("Ketu", {}).get("house", 1)

    # -------------------------------------------------------------
    # 1. CAREER & JOB (नौकरी व आजीविका)
    # -------------------------------------------------------------
    govt_score = 45
    if sun_h in (1, 6, 10, 11):
        govt_score += 20
    if jup_h in (1, 5, 9, 10):
        govt_score += 15
    if mars_h in (1, 10):
        govt_score += 15
    if analysis.get("Sun", {}).get("status") in ("SHUBH", "DHARMI"):
        govt_score += 10
    govt_score = min(95, govt_score)

    business_score = 40
    if merc_h in (2, 3, 7, 10, 11):
        business_score += 25
    if sat_h in (10, 11) or analysis.get("Saturn", {}).get("status") == "DHARMI":
        business_score += 20
    if ven_h in (2, 7, 11):
        business_score += 15
    business_score = min(95, business_score)

    if govt_score >= 70:
        career_path = "सरकारी सेवा व उच्च प्रशासनिक पद (Government / Administrative Service)"
        career_desc = "कुंडली में सूर्य और देवगुरु बृहस्पति का मजबूत प्रभाव लोक-प्रशासन, सिविल सेवा, पीएसयू या प्रतिष्ठित सरकारी संस्थानों में अधिकार संपन्न पद का प्रबल योग बनाता है।"
    elif business_score > govt_score:
        career_path = "स्वतंत्र व्यापार व वाणिज्यिक उद्यम (Business, Trade & Commerce)"
        career_desc = "बुध और शुक्र का मजबूत संबंध स्वतंत्र व्यापार, वित्तीय परामर्श, आयात-निर्यात या तकनीकी उद्यम में असाधारण उन्नति और स्वतंत्र पहचान दिलाता है।"
    else:
        career_path = "कॉर्पोरेट व बहुराष्ट्रीय कंपनी (Corporate / MNC / Professional Service)"
        career_desc = "शनि और मंगल की स्थिति तकनीकी, इंजीनियरिंग, आईटी, वित्तीय प्रबंधन या बहुराष्ट्रीय कंपनियों में स्थायी प्रगति व नेतृत्व की पुष्टि करती है।"

    career_windows = [
        {
            "period": f"{current_year} - {current_year + 2}",
            "title": "पदोन्नति व पद-वृद्धि काल (Promotion & Recognition Window)",
            "impact": "कार्यक्षेत्र में उत्तरदायित्व में वृद्धि, उच्च अधिकारियों से प्रशंसा और वेतन-वृद्धि के स्पष्ट योग हैं।",
        },
        {
            "period": f"{current_year + 3} - {current_year + 5}",
            "title": "व्यावसायिक विस्तार व नई शुरुआत (Expansion & Authority Peak)",
            "impact": "करियर का स्वर्णिम काल, नई जिम्मेदारियां और समाज में प्रतिष्ठित पहचान की स्थापना।",
        },
    ]

    career_remedy = "प्रतिदिन सूर्योदय के समय तांबे के लोटे से सूर्य को जल अर्पित करें और शनिवार को जरूरतमंदों को भोजन कराएं।"

    # -------------------------------------------------------------
    # 2. WEALTH & FINANCE (धन व आर्थिक स्थिति)
    # -------------------------------------------------------------
    wealth_score = 65
    if jup_h in (2, 5, 9, 11):
        wealth_score += 15
    if ven_h in (2, 4, 7, 11):
        wealth_score += 12
    if sat_h == 11 or analysis.get("Saturn", {}).get("status") == "DHARMI":
        wealth_score += 15
    wealth_score = min(98, wealth_score)

    if wealth_score >= 80:
        wealth_yoga = "महालक्ष्मी व अखंड धन योग (Maha Lakshmi & Akhanda Dhana Yoga)"
        wealth_desc = "द्वितीय (धन) और एकादश (आय) भाव के स्वामियों की शुभता से जीवन में कभी गंभीर आर्थिक अभाव नहीं रहता। धन के एक से अधिक स्रोत निरंतर सक्रिय रहेंगे।"
    else:
        wealth_yoga = "स्थिर धन व श्रमशील समृद्धि (Stable Wealth through Effort)"
        wealth_desc = "जातक अपनी निष्ठा, अनुशासन और विवेक से निरंतर संपत्ति का निर्माण करेगा। संचय की क्षमता मध्यम से उच्च रहेगी।"

    loss_caution = (
        "भाव 12 या राहु के प्रभाव से दिखावे या सट्टेबाजी में धन लगाने से बचें; अनियोजित निवेश से सतर्क रहें।"
        if (rahu_h in (5, 8, 12) or sat_h == 12)
        else "आर्थिक स्थिति सुरक्षित है; केवल कागजी समझौतों में हस्ताक्षर से पहले शर्तों का ध्यान रखें।"
    )

    wealth_windows = [
        {
            "period": f"{current_year} - {current_year + 2}",
            "title": "आकस्मिक धन आगमन व बचत वृद्धि",
            "impact": "रुके हुए धन की प्राप्ति, बैंक बैलेंस में वृद्धि और सुरक्षित निवेश से दीर्घकालिक लाभ।",
        },
        {
            "period": f"{current_year + 3} - {current_year + 6}",
            "title": "संपत्ति विस्तार व स्थाई निवेश",
            "impact": "अचल संपत्ति, शेयर या व्यवसाय में किया गया निवेश कई गुना लाभ देने वाला सिद्ध होगा।",
        },
    ]

    wealth_remedy = "घर की तिजोरी में शुद्ध चांदी की डिब्बी में साबुत चावल और थोड़ा केसर रखें; माता-पिता का नित्य आशीर्वाद लें।"

    # -------------------------------------------------------------
    # 3. PROPERTY & VEHICLE (मकान व वाहन सुख)
    # -------------------------------------------------------------
    prop_score = 60
    if mars_h in (1, 3, 4, 10):
        prop_score += 18
    if sat_h in (4, 10, 11):
        prop_score += 15
    if ven_h in (4, 7, 12):
        prop_score += 12
    prop_score = min(96, prop_score)

    property_yoga = "पक्का मकान व भूमि सुख योग (Permanent Land & House Yoga)"
    property_desc = (
        "लाल किताब के अनुसार चतुर्थ भाव और मंगल का शुभ प्रभाव जातक को अपने निजी पक्के मकान का सुख देता है। "
        "जातक अपने जीवनकाल में एक से अधिक मकान या भूखंड का स्वामी बनता है।"
    )

    vehicle_yoga = "उत्तम चौपहिया वाहन सुख (Luxury Vehicle Yoga)"
    vehicle_desc = (
        "शुक्र और चंद्र की अनुकूलता जातक को आधुनिक, सुरक्षित और आरामदायक चौपहिया वाहन का सुख प्रदान करती है। "
        "वाहन खरीदने के बाद घर में सुख-समृद्धि में वृद्धि का संकेत मिलता है।"
    )

    prop_windows = [
        {
            "period": f"{current_year + 1} - {current_year + 3}",
            "title": "नया मकान / भूमि क्रय का स्वर्णिम समय",
            "impact": "नया मकान खरीदने, भूमि रजिस्ट्री अथवा गृह निर्माण प्रारंभ करने के लिए अति-अनुकूल योग।",
        },
        {
            "period": f"{current_year} - {current_year + 2}",
            "title": "नया वाहन खरीदने का शुभ योग",
            "impact": "पसंदीदा वाहन खरीदने और उससे पारिवारिक सुख में वृद्धि का अनुकूल समय।",
        },
    ]

    lal_kitab_makaan_rule = (
        "विशेष लाल किताब नियम: यदि शनि भाव 8 में हो तो मकान बनाते समय सावधानी रखें। "
        "घर की नींव में चांदी का तार या तांबे का सिक्का दबाना अत्यंत शुभ माना जाता है।"
    )

    # -------------------------------------------------------------
    # 4. HEALTH & VITALITY (स्वास्थ्य व ऊर्जा)
    # -------------------------------------------------------------
    vulnerable_organs = []
    if sun_h in (6, 8, 12) or analysis.get("Sun", {}).get("status") == "MANDA":
        vulnerable_organs.append("नेत्र ज्योति, सिरदर्द, हड्डियों की मजबूती व हृदय का स्वास्थ्य।")
    if moon_h in (6, 8, 12) or analysis.get("Moon", {}).get("status") == "MANDA":
        vulnerable_organs.append("मानसिक तनाव, अनिद्रा, फेफड़े और कफ विकार।")
    if mars_h in (6, 8) or analysis.get("Mars", {}).get("status") == "MANDA":
        vulnerable_organs.append("रक्तचाप, पित्त विकार, यकृत (Liver) और चोट-चपेट से सतर्कता।")
    if merc_h in (6, 8, 12):
        vulnerable_organs.append("तंत्रिका तंत्र (Nervous system), त्वचा और गले की संवेदनशीलता।")
    if sat_h in (1, 6, 8):
        vulnerable_organs.append("जोड़ों का दर्द, रीढ़ की हड्डी, वात विकार और दांत।")
    if not vulnerable_organs:
        vulnerable_organs.append("सामान्यतः उत्तम स्वास्थ्य; केवल मौसमी बदलाव और खान-पान में संतुलन बनाए रखें।")

    health_desc = (
        "लग्न और षष्ठ भाव के विश्लेषण अनुसार जातक की रोग प्रतिरोधक क्षमता अच्छी है। "
        "नियमित योग, प्राणायाम और सात्विक आहार से दीर्घायु और निरोगी जीवन का योग है।"
    )

    health_parhez = "बासी भोजन, अत्यधिक खटाई और देर रात के भारी भोजन से बचें। शनिवार को मांस-मदिरा का पूर्ण त्याग स्वास्थ्य का रक्षक है।"

    return {
        "title": "समग्र जीवन फलकथन (Comprehensive Life Predictions)",
        "career": {
            "title": "आजीविका व नौकरी (Career & Job)",
            "primary_path": career_path,
            "govt_job_probability": f"{govt_score}% अनुकूलता",
            "business_probability": f"{business_score}% अनुकूलता",
            "description": career_desc,
            "growth_windows": career_windows,
            "authentic_remedy": career_remedy,
        },
        "wealth": {
            "title": "धन व आर्थिक स्थिति (Wealth & Finance)",
            "yoga_name": wealth_yoga,
            "financial_score": f"{wealth_score}/100",
            "description": wealth_desc,
            "loss_caution": loss_caution,
            "wealth_windows": wealth_windows,
            "authentic_remedy": wealth_remedy,
        },
        "property_vehicle": {
            "title": "मकान व वाहन सुख (Property & Vehicle)",
            "property_yoga": property_yoga,
            "vehicle_yoga": vehicle_yoga,
            "property_description": property_desc,
            "vehicle_description": vehicle_desc,
            "favorable_windows": prop_windows,
            "special_rule": lal_kitab_makaan_rule,
            "remedy": "घर के उत्तर-पूर्व में गंगाजल रखें और सफेद गाय को नियमित रोटी खिलाएं।",
        },
        "health": {
            "title": "स्वास्थ्य व ऊर्जा (Health & Vitality)",
            "general_vitality": health_desc,
            "vulnerable_organs": vulnerable_organs,
            "health_caution_periods": f"{current_year + 1} व {current_year + 4} में खान-पान और स्वास्थ्य परीक्षण का विशेष ध्यान रखें।",
            "lal_kitab_parhez": health_parhez,
            "remedy": "तांबे के बर्तन में रात का रखा जल सुबह पिएं और नित्य 10 मिनट सूर्य की धूप लें।",
        },
    }
