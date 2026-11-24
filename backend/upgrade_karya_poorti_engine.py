# -*- coding: utf-8 -*-
"""
Updater script to enrich backend/kp_engine.py and backend/main.py with professional
Karya Poorti 7-Pillar Remedies and Distinct Date Triggers.
"""
import re

with open("backend/kp_engine.py", "r", encoding="utf-8") as f:
    content = f.read()

# 1. Define RITUAL_TRIGGERS_BY_GOAL and PROFESSIONAL_KARYA_POORTI_PRESCRIPTIONS
enrichment_code = '''
# ---------------------------------------------------------------------------
# PROFESSIONAL KARYA POORTI 7-PILLAR REMEDIES & WINDOW TRIGGERS
# ---------------------------------------------------------------------------

RITUAL_TRIGGERS_BY_GOAL: dict[str, list[str]] = {
    "job_career": [
        "प्राण-काल कार्यसिद्धि ट्रिगर #1 (सर्वोत्तम काल): प्रातः सूर्योदय के समय तांबे के लोटे से सूर्यदेव को रोली-अक्षत मिश्रित जल अर्पित करें और कार्यस्थल पर वरिष्ठों का सम्मान कर महत्वपूर्ण निर्णय लें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #2 (सहायक काल): इस शुभ अवधि में किसी जरूरतमंद को गेहूं या तांबे का सिक्का स्वैच्छिक दान दें तथा सहकर्मियों के प्रति वाणी में पूर्ण विनम्रता रखें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #3 (बाधा-निवारक काल): कार्यसिद्धि के लिए संध्या समय पीपल के नीचे तिल के तेल का दीपक प्रज्वलित करें और शनिवार को काले तिल बहते जल में प्रवाहित करें।",
    ],
    "business_startup": [
        "प्राण-काल कार्यसिद्धि ट्रिगर #1 (सर्वोत्तम काल): इस कालखंड के आरंभ में व्यापारिक स्थल पर कपूर जलाएं और पक्षियों को साबुत हरी मूंग की दाल डालकर नए अनुबंध/साझेदारी पर हस्ताक्षर करें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #2 (सहायक काल): गौशाला में गाय को हरा चारा खिलाएं और उत्तर दिशा (कुबेर स्थान) में 5 हरी इलायची व चांदी का चौकोर सिक्का स्थापित करें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #3 (बाधा-निवारक काल): बुधवार को छोटी कन्याओं को हरी चूड़ियां या फल भेंट करें और व्यापार में किसी से भी अस्पष्ट या असत्य वादा न करें।",
    ],
    "marriage": [
        "प्राण-काल कार्यसिद्धि ट्रिगर #1 (सर्वोत्तम काल): शुक्रवार प्रातः गंगाजल से स्नान कर चांदी का चौकोर टुकड़ा अपने पास रखें और सफेद गाय को मीठी रोटी खिलाकर रिश्ते की बात आगे बढ़ाएं।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #2 (सहायक काल): किसी देवी मंदिर में सफेद मिठाई, खीर व इत्र अर्पित करें तथा कन्याओं को मिश्री बांटकर शुभ विवाह वार्ता का निर्णय लें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #3 (बाधा-निवारक काल): संध्याकाल में शिवलिंग पर कच्चा दूध व जल चढ़ाकर 'ॐ नमः शिवाय' जपें; दांपत्य व संबंधों में कटुता का पूर्ण परित्याग करें।",
    ],
    "child_birth": [
        "प्राण-काल कार्यसिद्धि ट्रिगर #1 (सर्वोत्तम काल): इस अवधि में दोरंगे काले-सफेद कुत्ते को सरसों का तेल लगी मीठी रोटी खिलाएं और केसर का तिलक नाभि व माथे पर लगाएं।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #2 (सहायक काल): गुरुवार को चने की दाल व पीले फल मंदिर में अर्पित करें और संतान गोपाल मंत्र (ॐ श्रीं ह्रीं क्लीं ग्लौं देवकीसुत गोविन्द...) का 11 बार पाठ करें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #3 (बाधा-निवारक काल): बरगद के वृक्ष पर दूध व जल अर्पित करें और बड़े-बुजुर्गों का चरण स्पर्श कर संतान प्राप्ति का शुभाशीर्वाद लें।",
    ],
    "house_property": [
        "प्राण-काल कार्यसिद्धि ट्रिगर #1 (सर्वोत्तम काल): मंगलवार दोपहर बहते जल में रेवड़ी या बताशे प्रवाहित करें और भूमि पर थोड़ा कच्चा दूध छिड़ककर रजिस्ट्री/बयाना का कार्य करें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #2 (सहायक काल): हनुमान जी को चमेली के तेल का सिंदूर और गुड़-चना अर्पित करें तथा घर के दक्षिण-पश्चिम कोने को सदैव स्वच्छ रखें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #3 (बाधा-निवारक काल): शनिवार को किसी मजदूर या लोहार को लोहे का बर्तन अथवा तवा दान करें ताकि कागजी व कानूनी रुकावटें समाप्त हों।",
    ],
    "vehicle": [
        "प्राण-काल कार्यसिद्धि ट्रिगर #1 (सर्वोत्तम काल): शुक्रवार को सफेद गाय को हरा चारा व रोटी खिलाएं और वाहन डिलीवरी के समय चांदी का सिक्का व मोरपंख वाहन में स्थापित करें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #2 (सहायक काल): मंदिर में सुगंधित सफेद पुष्प व इत्र अर्पित करें और वाहन के अंदर कभी काले रंग का वस्त्र न बिछाएं।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #3 (बाधा-निवारक काल): शनिवार को 4 जटा वाले सूखे नारियल बहते जल में प्रवाहित करें ताकि दुर्घटना व तकनीकी खराबी से पूर्ण रक्षा हो।",
    ],
    "wealth_debt": [
        "प्राण-काल कार्यसिद्धि ट्रिगर #1 (सर्वोत्तम काल): गुरुवार को पीले चने की दाल व गुड़ मंदिर में दान करें और केसर का तिलक माथे पर लगाकर धन संबंधी महत्वपूर्ण निर्णय लें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #2 (सहायक काल): संध्या समय तिजोरी के समीप घी का दीपक जलाकर कनकधारा स्तोत्र का पाठ करें; गोधूलि वेला में किसी को नकद ऋण न दें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #3 (बाधा-निवारक काल): शनिवार को पीपल के नीचे सरसों के तेल का चौमुखा दीपक रखें और 8वें व 12वें भाव के व्यय/ऋण मुक्ति की प्रार्थना करें।",
    ],
    "foreign_travel": [
        "प्राण-काल कार्यसिद्धि ट्रिगर #1 (सर्वोत्तम काल): 4 सूखे नारियल बहते जल में प्रवाहित करें और पक्षियों को ज्वार या बाजरा डालकर वीज़ा व विदेश यात्रा की अर्जी दें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #2 (सहायक काल): चांदी के बर्तन में रखा जल ग्रहण करें और भैरव मंदिर में सरसों के तेल का दीपदान कर सुगम प्रवास का संकल्प लें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #3 (बाधा-निवारक काल): शनिवार को उड़द की दाल का स्वैच्छिक दान करें और किसी भी अनैतिक या फर्जी दस्तावेज से पूरी तरह बचें।",
    ],
    "health_recovery": [
        "प्राण-काल कार्यसिद्धि ट्रिगर #1 (सर्वोत्तम काल): प्रातःकाल तांबे के पात्र में रखा जल 11 बार महामृत्युंजय मंत्र जपकर ग्रहण करें और उगते सूर्य को अर्घ्य दें।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #2 (सहायक काल): सोमवार को शिवलिंग पर कच्चा दूध व बिल्वपत्र अर्पित करें और रोगी को किसी अस्पताल में मुफ्त जल-सेवा कराएं।",
        "प्राण-काल कार्यसिद्धि ट्रिगर #3 (बाधा-निवारक काल): शनिवार को सात प्रकार के अनाज (सप्तधान्य) का दान करें और रात्रि में देर से भारी भोजन का त्याग करें।",
    ],
}

PROFESSIONAL_KARYA_POORTI_PRESCRIPTIONS: dict[str, dict[str, Any]] = {
    "job_career": {
        "primary_43_day_upay": "तांबे के लोटे में रोली व अक्षत मिलाकर 43 दिन तक नित्य प्रातः सूर्योदय के समय उगते सूर्य को अर्घ्य दें (जल किसी पौधे में गिरे)। साथ ही रविवार से आरंभ कर किसी जरूरतमंद को तांबे का सिक्का अथवा गेहूं का स्वैच्छिक दान दें।",
        "procedure_hi": "नित्य प्रातः 43 दिन बिना नागा सूर्योदय से 1 घंटे के भीतर पूर्व दिशा मुख करके करें। शुद्ध तांबे के पात्र का ही उपयोग करें।",
        "strict_parhez_list": [
            "शराब, मांस और पराए धन के लालच से पूर्ण दूरी रखें।",
            "शनिवार के दिन अधीनस्थ कर्मचारियों, सेवकों या सफाई कर्मियों से कटु वचन न बोलें और उन्हें प्रताड़ित न करें।",
            "कार्यस्थल पर झूठी गवाही, गबन अथवा दूसरों के श्रेय को हड़पने से बचें।",
        ],
        "obstacle_neutralizer_hi": "पंचम, अष्टम व द्वादश भाव की रुकावटों (नौकरी में अस्थिरता/षड्यंत्र) को शांत करने हेतु शनिवार को काले तिल बहते जल में प्रवाहित करें अथवा सरसों के तेल का छायापात्र दान करें।",
        "auspicious_direction_hi": "उत्तर-पूर्व (ईशान कोण) एवं पूर्व दिशा",
        "auspicious_metal_hi": "तांबा (Copper) व सोना/पीतल (Gold/Brass)",
        "auspicious_color_hi": "केसरिया, पीला व हल्का नारंगी (गहरे नीले व काले रंग से बचें)",
        "sankalp_muhurat_hi": "रविवार अथवा गुरुवार, सूर्योदय की प्रथम होरा में ४३-दिवसीय संकल्प लें।",
        "mantra_japa_hi": "ॐ घृणि सूर्याय नमः (नित्य 108 जप) अथवा आदित्य हृदय स्तोत्र पाठ।",
    },
    "business_startup": {
        "primary_43_day_upay": "साबुत हरी मूंग की दाल और कांसे का एक गोल सिक्का 43 दिन तक प्रतिदिन पक्षियों को डालें। व्यापारिक स्थल के उत्तर (कुबेर) कोण में गंगाजल में कपूर डालकर रखें।",
        "procedure_hi": "बुधवार प्रातः 43 दिन नियमित रूप से उत्तर दिशा की ओर मुख करके व्यापारिक वृद्धि का संकल्प लें।",
        "strict_parhez_list": [
            "साझेदारों, ग्राहकों और आपूर्तिकर्ताओं से किसी भी प्रकार का छल अथवा झूठा वादा न करें।",
            "बहन, बेटी अथवा बुआ का अनादर न करें; बुधवार को उन्हें मिष्ठान्न या उपहार दें।",
            "व्यापारिक स्थल पर टूटे-फूटे इलेक्ट्रॉनिक उपकरण अथवा जंग लगा लोहा जमा न होने दें।",
        ],
        "obstacle_neutralizer_hi": "अष्टम व द्वादश भाव की अप्रत्याशित हानि व रुकावट से बचाव हेतु मंगलवार को बताशे बहते जल में प्रवाहित करें।",
        "auspicious_direction_hi": "उत्तर दिशा (North — कुबेर व बुध का स्थान)",
        "auspicious_metal_hi": "कांस्य (Bronze) व चांदी (Silver)",
        "auspicious_color_hi": "हरा (Green), हल्का पीला व श्वेत",
        "sankalp_muhurat_hi": "शुक्ल पक्ष के बुधवार अथवा शुक्रवार को व्यापारिक मुहूर्त में संकल्प करें।",
        "mantra_japa_hi": "ॐ बुं बुधाय नमः (108 जप) अथवा श्री सूक्त का पाठ।",
    },
    "marriage": {
        "primary_43_day_upay": "चांदी का एक ठोस चौकोर टुकड़ा (बिना जोड़ का) सदैव अपनी जेब या पर्स में रखें। 43 दिन तक शुक्रवार के दिन किसी धर्मस्थान में सफेद मिठाई, खीर अथवा इत्र का स्वैच्छिक दान करें।",
        "procedure_hi": "शुक्रवार प्रातः स्नान के पश्चात चांदी के टुकड़े को गंगाजल व कच्चे दूध से पवित्र कर सदैव अपने पास धारण करें।",
        "strict_parhez_list": [
            "जीवनसाथी, कन्या अथवा ससुराल पक्ष का कभी भूलकर भी अपमान न करें।",
            "शुक्रवार के दिन खट्टी चीजों का सेवन न करें।",
            "चरित्र की शुचिता बनाए रखें और अनैतिक संबंधों व पर-स्त्री/पर-पुरुष आकर्षण से पूर्ण दूरी रखें।",
        ],
        "obstacle_neutralizer_hi": "छठे व दसवें भाव की रुकावटों (विवाह वार्ता टूटने/मनमुटाव) को शांत करने हेतु शुक्रवार को 7 छोटी कन्याओं को मिश्री व फल वितरित करें।",
        "auspicious_direction_hi": "दक्षिण-पूर्व (आग्नेय कोण) व उत्तर-पश्चिम (वायव्य कोण)",
        "auspicious_metal_hi": "चांदी (Silver) व स्फटिक (Quartz)",
        "auspicious_color_hi": "श्वेत (White), हल्का गुलाबी व क्रीम (काले व कत्थई रंग से बचें)",
        "sankalp_muhurat_hi": "शुक्ल पक्ष का शुक्रवार, शुक्र की होरा में संकल्प प्रारंभ करें।",
        "mantra_japa_hi": "ॐ शुं शुक्राय नमः (नित्य 108 जप) अथवा ॐ नमः शिवाय।",
    },
    "child_birth": {
        "primary_43_day_upay": "काले-सफेद दोरंगे कुत्ते को 43 दिन तक लगातार सरसों का तेल लगी मीठी रोटी अथवा दूध-ब्रेड खिलाएं। साथ ही 43 दिन तक शुद्ध केसर का तिलक नाभि, जीभ व माथे पर लगाएं।",
        "procedure_hi": "प्रतिदिन दोपहर अथवा संध्या पूर्व कुत्ते को रोटी खिलाएं; कुत्ता स्वयं आकर खाए तो अत्यंत शुभ व शीघ्र फलदायी है।",
        "strict_parhez_list": [
            "गुरु, संत, पिता व परिवार के वृद्धजनों का कभी निरादर न करें।",
            "घर में या गली के पालतू कुत्ते को कभी कष्ट न दें और न ही डंडे से मारें।",
            "पीपल अथवा बरगद का वृक्ष न काटें और न ही उनका अनादर करें।",
        ],
        "obstacle_neutralizer_hi": "प्रथम, चतुर्थ व दशम भाव की बाधक ऊर्जा दूर करने हेतु 43 दिन तक बरगद के वृक्ष पर कच्चा दूध व जल अर्पित करें।",
        "auspicious_direction_hi": "उत्तर-पूर्व (ईशान कोण)",
        "auspicious_metal_hi": "सोना (Gold) व पीतल (Brass)",
        "auspicious_color_hi": "पीला (Yellow), केसरिया व सुनहरी",
        "sankalp_muhurat_hi": "गुरुवार प्रातः गुरु की होरा में दंपत्ति मिलकर संकल्प लें।",
        "mantra_japa_hi": "ॐ श्रीं ह्रीं क्लीं ग्लौं देवकीसुत गोविन्द वासुदेव जगत्पते। देहि मे तनयं कृष्ण त्वामहं शरणं गतः॥ (108 जप)",
    },
    "house_property": {
        "primary_43_day_upay": "मंगलवार के दिन रेवड़ी अथवा बताशे बहते जल में प्रवाहित करें। 43 दिन तक नित्य भूमि पर थोड़ा कच्चा दूध व जल छिड़कें और हनुमान चालीसा का 3 बार पाठ करें।",
        "procedure_hi": "मंगलवार दोपहर के समय बहते साफ जल में रेवड़ी प्रवाहित करें और घर के नैऋत्य (दक्षिण-पश्चिम) कोने को स्वच्छ रखें।",
        "strict_parhez_list": [
            "घर की दक्षिण या पश्चिम दिशा में कभी कबाड़, जंग लगा लोहा या गंदगी न रहने दें।",
            "भाइयों अथवा साझेदारों से भूमि/मकान संबंधी बात में कटुता या धोखाधड़ी न करें।",
            "शराब व तामसिक भोजन से पूर्ण परहेज रखें।",
        ],
        "obstacle_neutralizer_hi": "तृतीय व अष्टम भाव की रुकावटों (कागजी अड़चनें/ऋण बाधा) के निवारण हेतु शनिवार को लोहे का तवा या चिमटा जरूरतमंद को दान करें।",
        "auspicious_direction_hi": "दक्षिण (South) व पश्चिम (West)",
        "auspicious_metal_hi": "तांबा (Copper) व अष्टधातु",
        "auspicious_color_hi": "लाल (Red), सिंदूरी व भूरा",
        "sankalp_muhurat_hi": "मंगलवार प्रातः अथवा शनिवार, मंगल की होरा में संकल्प करें।",
        "mantra_japa_hi": "ॐ धरणीगर्भसंभूतं विद्युत्कान्तिसमप्रभम्। कुमारं शक्तिहस्तं च मङ्गलं प्रणमाम्यहम्॥ (108 जप)",
    },
    "vehicle": {
        "primary_43_day_upay": "सफेद गाय को 43 दिन तक नित्य हरा चारा अथवा गेहूं के आटे का पेड़ा बनाकर खिलाएं। वाहन में सदैव चांदी का एक छोटा सिक्का अथवा मोरपंख स्थापित रखें।",
        "procedure_hi": "प्रातः स्नान के बाद गाय को दोनों हाथों से प्रणाम कर चारा खिलाएं।",
        "strict_parhez_list": [
            "वाहन के भीतर कभी काले या गहरे नीले रंग का वस्त्र न बिछाएं।",
            "तेज गति, उतावलेपन अथवा अनियंत्रित ड्राइविंग से पूर्ण परहेज रखें।",
            "वाहन में कभी अशुद्ध वस्तुएं, मदिरा या कचरा न रखें।",
        ],
        "obstacle_neutralizer_hi": "दुर्घटना व अचानक तकनीकी टूट-फूट से बचाव हेतु शनिवार को 4 जटा वाले सूखे नारियल बहते पानी में प्रवाहित करें।",
        "auspicious_direction_hi": "उत्तर-पश्चिम (वायव्य कोण)",
        "auspicious_metal_hi": "चांदी (Silver) व एल्युमीनियम/स्टील",
        "auspicious_color_hi": "सफेद (White), सिल्वर व हल्का आसमानी नीला",
        "sankalp_muhurat_hi": "शुक्ल पक्ष का शुक्रवार, दोपहर 12 बजे से पूर्व संकल्प लें।",
        "mantra_japa_hi": "ॐ शुं शुक्राय नमः अथवा ॐ हनुमते नमः।",
    },
    "wealth_debt": {
        "primary_43_day_upay": "43 दिन तक नित्य शुद्ध केसर का तिलक अपनी नाभि और माथे पर लगाएं। गुरुवार को पीले चने की दाल व गुड़ मंदिर में दान करें और श्री सूक्त का पाठ करें।",
        "procedure_hi": "प्रतिदिन प्रातः स्नान के उपरांत चांदी की कटोरी में थोड़ा केसर व गंगाजल मिलाकर तिलक लगाएं।",
        "strict_parhez_list": [
            "संध्या काल (गोधूलि वेला) में किसी को भी नकद ऋण न दें और न ही झाड़ू लगाएं।",
            "घर की तिजोरी या धन स्थान पर कभी फटे पर्स, अनावश्यक पर्चियां अथवा फालतू बिल न रखें।",
            "गुरुवार को बाल या नाखून काटने से पूर्ण परहेज रखें।",
        ],
        "obstacle_neutralizer_hi": "द्वादश भाव के व्यय व अष्टम के कर्ज निवारण हेतु 43 दिन तक कौवों व कुत्तों को भोजन दें तथा शनिवार को पीपल के नीचे दीपक जलाएं।",
        "auspicious_direction_hi": "उत्तर (North) — धन कुबेर कोण",
        "auspicious_metal_hi": "सोना (Gold), पीतल (Brass) व चांदी (Silver)",
        "auspicious_color_hi": "पीला (Yellow), सुनहरा व हरा (काले रंग से बचें)",
        "sankalp_muhurat_hi": "शुक्ल पक्ष का गुरुवार, प्रातःकाल गुरु की होरा में संकल्प करें।",
        "mantra_japa_hi": "ॐ श्रीं ह्रीं क्लीं त्रिभुवन महालक्ष्म्यै अस्मांक दारिद्र्य नाशय प्रचुर धन देहि देहि क्लीं ह्रीं श्रीं ॐ॥ (108 जप)",
    },
    "foreign_travel": {
        "primary_43_day_upay": "पानी वाले 4 सूखे नारियल बहते जल में 43 दिन के भीतर 4 बार प्रवाहित करें। पक्षियों को नित्य प्रातः ज्वार या बाजरा डालें और भैरव मंदिर में सरसों के तेल का दीपक जलाएं।",
        "procedure_hi": "बुधवार अथवा शनिवार की संध्या को स्वच्छ बहते जल में नारियल प्रवाहित करें।",
        "strict_parhez_list": [
            "विदेशी संपर्कों या वीज़ा प्रक्रिया में किसी भी प्रकार का जाली दस्तावेज प्रयोग न करें।",
            "नशा व मदिरा से पूर्ण दूरी रखें।",
            "ससुराल पक्ष से बिजली के उपकरण मुफ्त में न लें।",
        ],
        "obstacle_neutralizer_hi": "चतुर्थ भाव (स्वदेश मोह) व एकादश के विघ्न दूर करने हेतु शनिवार को उड़द की दाल का स्वैच्छिक दान करें।",
        "auspicious_direction_hi": "उत्तर-पश्चिम (वायव्य कोण) व दक्षिण-पश्चिम",
        "auspicious_metal_hi": "चांदी (Silver) व सीसा (Lead)",
        "auspicious_color_hi": "धूम्र (Smoky grey), नीला व सफेद",
        "sankalp_muhurat_hi": "बुधवार अथवा शनिवार, चंद्र अथवा राहु काल को छोड़कर।",
        "mantra_japa_hi": "ॐ भ्रां भ्रीं भ्रौं सः राहवे नमः (108 जप)।",
    },
    "health_recovery": {
        "primary_43_day_upay": "तांबे के बर्तन में रात भर रखा जल प्रातःकाल खाली पेट ग्रहण करें। 43 दिन तक लगातार तांबे का एक छोटा सिक्का अथवा गुड़ बहते जल में प्रवाहित करें और महामृत्युंजय मंत्र का पाठ करें।",
        "procedure_hi": "नित्य प्रातः सूर्योदय के समय पूर्व मुख होकर 11 बार महामृत्युंजय मंत्र जपते हुए जल ग्रहण करें।",
        "strict_parhez_list": [
            "रात्रि में देर से भारी या बासी भोजन न करें।",
            "क्रोध व मानसिक तनाव से बचें; तामसिक भोजन (मांस, मदिरा) का पूर्ण त्याग करें।",
            "दवाइयों का कभी अनादर न करें; समय पर सेवन करें।",
        ],
        "obstacle_neutralizer_hi": "षष्ठ व अष्टम भाव के असाध्य रोग निवारण हेतु शनिवार को सात प्रकार के अनाज (सप्तधान्य) का दान करें।",
        "auspicious_direction_hi": "पूर्व (East) व उत्तर-पूर्व (ईशान कोण)",
        "auspicious_metal_hi": "तांबा (Copper) व स्वर्ण (Gold)",
        "auspicious_color_hi": "नारंगी (Orange), केसरिया व श्वेत",
        "sankalp_muhurat_hi": "शुक्ल पक्ष का सोमवार अथवा रविवार, प्रातः सूर्योदय काल में संकल्प करें।",
        "mantra_japa_hi": "ॐ त्र्यम्बकं यजामहे सुगन्धिं पुष्टिवर्धनम्। उर्वारुकमिव बन्धनान्मृत्योर्मुक्षीय मामृतात्॥ (108 जप)",
    },
}


def build_professional_karya_poorti_prescription(
    goal_key: str,
    csl_promise: dict[str, Any],
    karya_siddhi_goal: dict[str, Any],
    active_dasha: dict[str, Any] | None = None,
    cusps_table: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    Build a comprehensive, 7-pillar professional Karya Poorti prescription
    combining authentic 43-day Lal Kitab remedies, strict parhez, active Dasha lord
    pacification, KP Cuspal Sub-Lord harmonization, obstacle neutralization,
    and auspicious timing/direction guidance.
    """
    base = PROFESSIONAL_KARYA_POORTI_PRESCRIPTIONS.get(
        goal_key,
        PROFESSIONAL_KARYA_POORTI_PRESCRIPTIONS["job_career"],
    )

    # 1. Dynamic Dasha Lord harmonization
    maha_lord = "Rahu"
    antar_lord = "Jupiter"
    if active_dasha:
        maha = active_dasha.get("mahadasha", {})
        antar = active_dasha.get("antardasha", {})
        maha_lord = maha.get("lord", maha_lord)
        antar_lord = antar.get("lord", antar_lord)

    maha_hi = PLANET_NAMES_HI.get(maha_lord, maha_lord)
    antar_hi = PLANET_NAMES_HI.get(antar_lord, antar_lord)
    dasha_remedy_hi = (
        f"वर्तमान महादशा स्वामी {maha_hi} ({maha_lord}) व अंतर्दशा स्वामी {antar_hi} ({antar_lord}) हैं। "
        f"कार्यसिद्धि की गति तेज करने के लिए {maha_hi} की शांति हेतु संबंधित वस्तुओं का दान करें तथा "
        f"{antar_hi} के बीज मंत्र का नित्य 1 माला जप कर शुभ ऊर्जा को जागृत रखें।"
    )

    # 2. Dynamic KP Cuspal Sub-Lord (CSL) harmonization
    evaluations = csl_promise.get("evaluations", [])
    if evaluations:
        csl_info = evaluations[0]
        csl_planet = csl_info.get("csl", "Jupiter")
        csl_star = csl_info.get("csl_star_lord", "Sun")
        csl_bhav = csl_info.get("cusp", 1)
        csl_planet_hi = csl_info.get("csl_hi", PLANET_NAMES_HI.get(csl_planet, csl_planet))
        csl_star_hi = csl_info.get("csl_star_lord_hi", PLANET_NAMES_HI.get(csl_star, csl_star))
        csl_harmonization_hi = (
            f"लक्षित भाव {csl_bhav} का उप-नक्षत्र स्वामी (CSL) {csl_planet_hi} है और इसका नक्षत्र स्वामी {csl_star_hi} है। "
            f"इस भाव संधि को फलदायी बनाने के लिए {csl_planet_hi} से संबंधित धातु ({base['auspicious_metal_hi']}) "
            f"व शुभ रंग ({base['auspicious_color_hi']}) का उपयोग महत्वपूर्ण कार्यों में अनिवार्य रूप से करें।"
        )
    else:
        csl_harmonization_hi = (
            f"लक्षित भाव के उप-स्वामी (CSL) की अनुकूलता हेतु संबंधित शुभ धातु ({base['auspicious_metal_hi']}) "
            f"व रंग ({base['auspicious_color_hi']}) का उपयोग करें।"
        )

    return {
        "goal_key": goal_key,
        "title_hi": csl_promise.get("title_hi", goal_key),
        "primary_43_day_upay": base["primary_43_day_upay"],
        "procedure_hi": base["procedure_hi"],
        "strict_parhez_list": base["strict_parhez_list"],
        "dasha_remedy_hi": dasha_remedy_hi,
        "csl_harmonization_hi": csl_harmonization_hi,
        "obstacle_neutralizer_hi": base["obstacle_neutralizer_hi"],
        "auspicious_direction_hi": base["auspicious_direction_hi"],
        "auspicious_metal_hi": base["auspicious_metal_hi"],
        "auspicious_color_hi": base["auspicious_color_hi"],
        "sankalp_muhurat_hi": base["sankalp_muhurat_hi"],
        "mantra_japa_hi": base["mantra_japa_hi"],
        "daily_rule_hi": "सभी लाल किताब उपाय दिन के समय (सूर्योदय से सूर्यास्त के बीच) ही करें। 43 दिन में कोई नागा न हो; यदि नागा हो जाए तो पुनः नए सिरे से आरंभ करें।",
    }
'''

# Check if enrichment already present
if "RITUAL_TRIGGERS_BY_GOAL" not in content:
    # Insert enrichment_code right before harmonize_kp_and_event_prediction
    target_pos = content.find("def harmonize_kp_and_event_prediction")
    if target_pos != -1:
        content = content[:target_pos] + enrichment_code + "\n\n" + content[target_pos:]
        print("Inserted enrichment_code before harmonize_kp_and_event_prediction")
    else:
        print("ERROR: could not find harmonize_kp_and_event_prediction")

# Update pinpoint_kp_event_dates to use RITUAL_TRIGGERS_BY_GOAL
pattern_pinpoint = re.compile(
    r'(\s+)(windows\.append\(\{\s+"target_date": target_date_str,\s+"target_window": [^\n]+,\s+"exact_hour_window": [^\n]+,\s+"confidence_percent": [^\n]+,\s+"dasha_chain": dasha_chain,\s+"matching_ruling_planets": [^\n]+,\s+"transit_trigger_hi": transit_trigger,\s+)"remedy_unlock_hi": [^\n]+,',
    re.MULTILINE
)

replacement_pinpoint = r'''\1triggers = RITUAL_TRIGGERS_BY_GOAL.get(event_goal, RITUAL_TRIGGERS_BY_GOAL["job_career"])
\1trig_text = triggers[min(len(windows), len(triggers) - 1)]
\1\2"remedy_unlock_hi": trig_text,'''

if "RITUAL_TRIGGERS_BY_GOAL.get(event_goal" not in content:
    content, count1 = pattern_pinpoint.subn(replacement_pinpoint, content)
    print("Replaced pinpoint windows remedy_unlock_hi count:", count1)

# Also update fallback loop in pinpoint_kp_event_dates
pattern_fallback = re.compile(
    r'(\s+)windows\.append\(\{\s+"target_date": dt\.strftime\("%Y-%m-%d"\),\s+"target_window": [^\n]+,\s+"exact_hour_window": [^\n]+,\s+"confidence_percent": [^\n]+,\s+"dasha_chain": dasha_chain,\s+"matching_ruling_planets": [^\n]+,\s+"transit_trigger_hi": [^\n]+,\s+"remedy_unlock_hi": rule\["default_upay"\],',
    re.MULTILINE
)
replacement_fallback = r'''\1fallback_triggers = RITUAL_TRIGGERS_BY_GOAL.get(event_goal, RITUAL_TRIGGERS_BY_GOAL["job_career"])
\1windows.append({
\1    "target_date": dt.strftime("%Y-%m-%d"),
\1    "target_window": f"{dt.strftime('%d %b %Y')} (अनुकूल दशा काल)",
\1    "exact_hour_window": "06:00 - 18:00 Local",
\1    "confidence_percent": 75 - i * 5,
\1    "dasha_chain": dasha_chain,
\1    "matching_ruling_planets": [PLANET_NAMES_HI[p] for p in ruling_planets[:2]],
\1    "transit_trigger_hi": f"गुरु व सूर्य का अनुकूल गोचर प्रभाव ({PLANET_NAMES_HI[dasha_chain['pratyantardasha']]})",
\1    "remedy_unlock_hi": fallback_triggers[i % len(fallback_triggers)],'''

if "fallback_triggers" not in content:
    content, count2 = pattern_fallback.subn(replacement_fallback, content)
    print("Replaced fallback windows remedy_unlock_hi count:", count2)

# Update harmonize_kp_and_event_prediction to include professional_prescription
pattern_harm = re.compile(
    r'def harmonize_kp_and_event_prediction\(\s+goal_key: str,\s+csl_promise: dict\[str, Any\],\s+karya_siddhi_goal: dict\[str, Any\],\s+kp_exact_dates: list\[dict\[str, Any\]\],\s*\) -> dict\[str, Any\]:',
    re.MULTILINE
)
replacement_harm = '''def harmonize_kp_and_event_prediction(
    goal_key: str,
    csl_promise: dict[str, Any],
    karya_siddhi_goal: dict[str, Any],
    kp_exact_dates: list[dict[str, Any]],
    active_dasha: dict[str, Any] | None = None,
    cusps_table: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:'''

content = pattern_harm.sub(replacement_harm, content)

# Update the return dict of harmonize_kp_and_event_prediction
pattern_ret = re.compile(
    r'(\s+)"targeted_remedy": targeted_remedy,\s+"exact_dates": kp_exact_dates,\s+\}',
    re.MULTILINE
)
replacement_ret = r'''\1prescription = build_professional_karya_poorti_prescription(
\1    goal_key=goal_key,
\1    csl_promise=csl_promise,
\1    karya_siddhi_goal=karya_siddhi_goal,
\1    active_dasha=active_dasha,
\1    cusps_table=cusps_table,
\1)
\1targeted_remedy.update({
\1    "primary_43_day_upay": prescription["primary_43_day_upay"],
\1    "procedure_hi": prescription["procedure_hi"],
\1    "strict_parhez_list": prescription["strict_parhez_list"],
\1    "dasha_remedy_hi": prescription["dasha_remedy_hi"],
\1    "csl_harmonization_hi": prescription["csl_harmonization_hi"],
\1    "obstacle_neutralizer_hi": prescription["obstacle_neutralizer_hi"],
\1    "auspicious_direction_hi": prescription["auspicious_direction_hi"],
\1    "auspicious_metal_hi": prescription["auspicious_metal_hi"],
\1    "auspicious_color_hi": prescription["auspicious_color_hi"],
\1    "sankalp_muhurat_hi": prescription["sankalp_muhurat_hi"],
\1    "mantra_japa_hi": prescription["mantra_japa_hi"],
\1    "daily_rule_hi": prescription["daily_rule_hi"],
\1})
\1return {
\1    "goal_key": goal_key,
\1    "title_hi": title_hi,
\1    "unified_score": unified_score,
\1    "verdict_code": verdict_code,
\1    "verdict_hi": verdict_hi,
\1    "verdict_en": verdict_en,
\1    "verdict_class": verdict_class,
\1    "summary_hi": summary_hi,
\1    "kp_csl_evaluation": {
\1        "primary_cusps": csl_promise.get("primary_cusps", []),
\1        "verdict_hi": csl_promise.get("verdict_hi", ""),
\1        "summary_hi": csl_promise.get("summary_hi", ""),
\1        "supportive_houses": csl_promise.get("supportive_houses", []),
\1        "obstruction_houses": csl_promise.get("obstruction_houses", []),
\1        "evaluations": csl_promise.get("evaluations", []),
\1    },
\1    "vedic_karya_siddhi": {
\1        "yoga_score": yoga_score,
\1        "verdict_hi": karya_siddhi_goal.get("verdict_hi", ""),
\1        "formed_yogas": karya_siddhi_goal.get("formed_yogas", []),
\1        "blockers": karya_siddhi_goal.get("blockers", []),
\1        "activation_trigger": karya_siddhi_goal.get("activation_trigger", ""),
\1    },
\1    "targeted_remedy": targeted_remedy,
\1    "professional_prescription": prescription,
\1    "exact_dates": kp_exact_dates,
\1}'''

if '"professional_prescription": prescription' not in content:
    content, count3 = pattern_ret.subn(replacement_ret, content)
    print("Replaced harmonize return count:", count3)

with open("backend/kp_engine.py", "w", encoding="utf-8") as f:
    f.write(content)

print("Updated backend/kp_engine.py successfully!")
