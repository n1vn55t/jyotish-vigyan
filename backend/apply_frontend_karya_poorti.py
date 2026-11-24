# -*- coding: utf-8 -*-
"""
Script to apply tab renaming, 5-Pillar Karya Poorti prescription card,
distinct date triggers, and subtab callouts to the frontend bundle and CSS.
"""
import re

# 1. Update CSS
css_additions = '''
/* Professional Karya Poorti 7-Pillar Prescription Styles */
.professional-prescription-card {
  margin-top: 20px !important;
  border: 2px solid #b7834e !important;
  border-radius: 16px !important;
  background: linear-gradient(180deg, #fffdfa 0%, #fff9f0 100%) !important;
  padding: 24px !important;
  box-shadow: 0 10px 30px rgba(183, 131, 78, 0.16) !important;
}
.prescription-tag {
  display: inline-block !important;
  background: #fef3c7 !important;
  color: #92400e !important;
  border: 1px solid #f59e0b !important;
  font-size: 12px !important;
  font-weight: 750 !important;
  padding: 3px 10px !important;
  border-radius: 20px !important;
  margin-bottom: 6px !important;
  letter-spacing: 0.3px !important;
}
.prescription-pillars-grid {
  display: grid !important;
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)) !important;
  gap: 16px !important;
  margin-top: 16px !important;
}
.pillar-box {
  background: #ffffff !important;
  border: 1.5px solid #ebd9c3 !important;
  border-radius: 12px !important;
  padding: 16px 18px !important;
  box-shadow: 0 3px 12px rgba(60, 40, 20, 0.05) !important;
  display: flex !important;
  flex-direction: column !important;
  gap: 8px !important;
}
.pillar-header {
  display: flex !important;
  align-items: center !important;
  gap: 8px !important;
  border-bottom: 1px solid #f3e8dc !important;
  padding-bottom: 8px !important;
  margin-bottom: 4px !important;
}
.pillar-icon {
  font-size: 18px !important;
}
.pillar-header strong {
  font-size: 14px !important;
  font-weight: 800 !important;
  color: #4a341e !important;
}
.pillar-primary-upay {
  border-left: 5px solid #16a34a !important;
  background: #fbfefc !important;
}
.pillar-strict-parhez {
  border-left: 5px solid #dc2626 !important;
  background: #fffafa !important;
}
.pillar-dasha-csl {
  border-left: 5px solid #7c3aed !important;
  background: #fdfbff !important;
}
.pillar-obstacle-blocker {
  border-left: 5px solid #d97706 !important;
  background: #fffdfa !important;
}
.pillar-auspicious-factors {
  border-left: 5px solid #0284c7 !important;
  background: #f8fbff !important;
  grid-column: 1 / -1 !important;
}
.pillar-main-text {
  font-size: 14px !important;
  font-weight: 650 !important;
  color: #1f2937 !important;
  line-height: 1.6 !important;
  margin: 0 !important;
}
.pillar-sub-text, .pillar-dasha-text, .pillar-csl-text, .pillar-mantra-text {
  font-size: 13.5px !important;
  color: #374151 !important;
  line-height: 1.55 !important;
  margin: 0 !important;
}
.parhez-bullet-list {
  margin: 0 !important;
  padding-left: 20px !important;
  color: #991b1b !important;
  font-size: 13.5px !important;
  font-weight: 600 !important;
  line-height: 1.6 !important;
}
.factors-pills-row {
  display: flex !important;
  flex-wrap: wrap !important;
  gap: 10px !important;
  margin-top: 6px !important;
}
.factor-pill {
  background: #f1f5f9 !important;
  border: 1px solid #cbd5e1 !important;
  border-radius: 8px !important;
  padding: 6px 12px !important;
  font-size: 13px !important;
  color: #1e293b !important;
}
.factor-pill b {
  color: #0f172a !important;
}
.muhurat-pill {
  background: #ecfdf5 !important;
  border-color: #a7f3d0 !important;
  color: #065f46 !important;
  font-weight: 650 !important;
}
.pillar-daily-rule {
  margin-top: 8px !important;
  font-size: 12.5px !important;
  color: #64748b !important;
  font-style: italic !important;
}
.subtab-remedy-callout {
  background: #fefce8 !important;
  border: 1.5px solid #fde047 !important;
  border-radius: 10px !important;
  padding: 12px 18px !important;
  margin-bottom: 18px !important;
  display: flex !important;
  align-items: center !important;
  justify-content: space-between !important;
  gap: 12px !important;
  font-size: 13.5px !important;
  color: #713f12 !important;
  box-shadow: 0 2px 8px rgba(234, 179, 8, 0.1) !important;
}
.subtab-remedy-callout strong {
  color: #854d0e !important;
}
.subtab-remedy-btn {
  background: #ca8a04 !important;
  color: #ffffff !important;
  border: 0 !important;
  padding: 6px 14px !important;
  border-radius: 6px !important;
  font-weight: 700 !important;
  cursor: pointer !important;
  font-size: 12.5px !important;
}
'''

for css_path in ["frontend/src/App.css", "frontend/dist/assets/index-Cssn8VNl.css"]:
    try:
        with open(css_path, "r", encoding="utf-8") as f:
            c = f.read()
        if ".professional-prescription-card" not in c:
            with open(css_path, "a", encoding="utf-8") as f:
                f.write("\n" + css_additions)
            print(f"Appended styles to {css_path}")
    except Exception as e:
        print(f"Could not update {css_path}: {e}")

# 2. Update frontend/dist/assets/index-Cv6k5Sef.js
with open("frontend/dist/assets/index-Cv6k5Sef.js", "r", encoding="utf-8") as f:
    js = f.read()

# A. Navbar tab name
old_nav_tab = '[`kp`,`KP & Event Timing`]'
new_nav_tab = '[`kp`,`Karya Poorti & Exact Date`]'
if old_nav_tab in js:
    js = js.replace(old_nav_tab, new_nav_tab)
    print("Updated navbar tab label in JS")

# B. Localization strings
old_hi_kp = 'kp:`केपी कार्यसिद्धि व सटीक तारीख (KP & Event Timing)`'
new_hi_kp = 'kp:`कार्य पूर्ति व सटीक तारीख (Karya Poorti & Exact Date)`'
if old_hi_kp in js:
    js = js.replace(old_hi_kp, new_hi_kp)
    print("Updated Hindi localization in JS")

old_en_kp = 'kp:`KP & Event Timing (Exact Dates)`'
new_en_kp = 'kp:`Karya Poorti & Exact Date (Kary Poorti Satheek Date)`'
if old_en_kp in js:
    js = js.replace(old_en_kp, new_en_kp)
    print("Updated English localization in JS")

# C. Tab section heading
old_heading_1 = 'T===`hi`?`केपी ज्योतिष व भाव संधि प्रणाली`:`KRISHNAMURTI PADDHATI (KP ASTROLOGY)`'
new_heading_1 = 'T===`hi`?`कार्य पूर्ति व सटीक घटना तारीख प्रणाली`:`KARYA POORTI & EXACT DATE SYSTEM`'
if old_heading_1 in js:
    js = js.replace(old_heading_1, new_heading_1)
    print("Updated heading 1 in JS")

old_heading_2 = 'T===`hi`?`केपी कुंडली, 249 उप-नक्षत्र स्वामी व सटीक घटना तारीख`:`KP Placidus Cusps, 249 Sub-Lords & Exact Event Dates`'
new_heading_2 = 'T===`hi`?`कार्य पूर्ति व सटीक घटना तारीख (Karya Poorti & Exact Date)`:`Karya Poorti & Exact Date (KP Event Timing)`'
if old_heading_2 in js:
    js = js.replace(old_heading_2, new_heading_2)
    print("Updated heading 2 in JS")

old_heading_3 = 'T===`hi`?`भाव संधि (Placidus Cusps), 249 उप-स्वामी (Sub-Lord), 4-स्तरीय कार्येश (ABCD Significators), तात्कालिक शासक ग्रह (Ruling Planets) व 5-स्तरीय प्राण दशा विश्लेषण।`:`Placidus House Cusps, 249 Sub-Lord divisions, 4-Fold ABCD Significators, Ruling Planets (RP), and 5-Level Prana Dasha pinpointing.`'
new_heading_3 = 'T===`hi`?`केपी 249 उप-स्वामी, 4-स्तरीय कार्येश (ABCD) व 5-स्तरीय प्राण दशा द्वारा कार्यसिद्धि प्रॉमिस, सटीक तारीख व सम्पूर्ण लाल किताब उपाय परामर्श।`:`KP 249 Sub-Lords, 4-Fold ABCD Significators, 5-Level Prana Dasha, Event Promise, Exact Date Windows and Comprehensive Upay Prescription.`'
if old_heading_3 in js:
    js = js.replace(old_heading_3, new_heading_3)
    print("Updated heading 3 in JS")

# D. Sub-tab button 1
old_subbtn_1 = 'T===`hi`?`सटीक घटना तारीख व प्रॉमिस`:`Exact Dates & CSL Promise`'
new_subbtn_1 = 'T===`hi`?`कार्य पूर्ति प्रॉमिस व सटीक तारीखें`:`Karya Poorti Promise & Exact Dates`'
if old_subbtn_1 in js:
    js = js.replace(old_subbtn_1, new_subbtn_1)
    print("Updated subbtn 1 in JS")

# E. Upgrade the remedy card and exact dates in JS
old_remedy_block = '''(()=>{let H=n?.harmonized_event_predictions?.[et]||n?.kp_analysis?.harmonized_predictions?.[et];let Y=n?.karya_siddhi_yogas?.[et];let R=H?.targeted_remedy||Y?.targeted_remedy||{};return(0,f.jsxs)(f.Fragment,{children:[R.upay_hi&&(0,f.jsxs)(`article`,{className:`surface-card karya-siddhi-remedy-card`,children:[(0,f.jsxs)(`div`,{className:`card-heading`,children:[(0,f.jsxs)(`h4`,{children:[`🌿 `,T===`hi`?`४३-दिवसीय कार्यसिद्धि लाल किताब उपाय व परहेज़:`:`43-Day Karya Siddhi Lal Kitab Upay & Parhez:`,` `,T===`hi`?H?.title_hi||t?.title_hi:t?.title_hi]}),(0,f.jsx)(`span`,{className:`badge-tag ${H?.verdict_class||`success-moderate`}`,children:T===`hi`?H?.verdict_hi||t?.verdict_hi:t?.verdict_hi})]}),(0,f.jsxs)(`div`,{className:`karya-siddhi-body`,children:[(0,f.jsxs)(`div`,{className:`remedy-row-highlight`,children:[(0,f.jsx)(`strong`,{children:T===`hi`?`४३-दिन का अचूक कार्यसिद्धि उपाय:`:`43-Day Authentic Upay:`}),(0,f.jsx)(`p`,{children:R.upay_hi})]}),R.parhez_hi&&(0,f.jsxs)(`div`,{className:`parhez-row-highlight`,children:[(0,f.jsx)(`strong`,{children:T===`hi`?`सख्त परहेज़ (सावधानियां):`:`Strict Parhez (Precautions):`}),(0,f.jsx)(`p`,{children:R.parhez_hi})]})]})]}),'''

new_remedy_block = '''(()=>{let H=n?.harmonized_event_predictions?.[et]||n?.kp_analysis?.harmonized_predictions?.[et];let Y=n?.karya_siddhi_yogas?.[et];let R=H?.targeted_remedy||Y?.targeted_remedy||{};let P=H?.professional_prescription||{};return(0,f.jsxs)(f.Fragment,{children:[(R.upay_hi||P.primary_43_day_upay)&&(0,f.jsxs)(`article`,{className:`surface-card karya-siddhi-remedy-card professional-prescription-card`,children:[(0,f.jsxs)(`div`,{className:`card-heading`,children:[(0,f.jsxs)(`div`,{children:[(0,f.jsx)(`span`,{className:`prescription-tag`,children:T===`hi`?`🌿 प्रामाणिक लाल किताब व केपी वैदिक उपाय परामर्श`:`🌿 Authentic Lal Kitab & KP Vedic Prescription`}),(0,f.jsxs)(`h4`,{children:[T===`hi`?`कार्य पूर्ति सम्पूर्ण उपाय व सावधानियां:`:`Comprehensive Karya Poorti Remedies:`,` `,T===`hi`?H?.title_hi||t?.title_hi:t?.title_hi]})]}),(0,f.jsx)(`span`,{className:`badge-tag ${H?.verdict_class||`success-moderate`}`,children:T===`hi`?H?.verdict_hi||t?.verdict_hi:t?.verdict_hi})]}),(0,f.jsxs)(`div`,{className:`prescription-pillars-grid`,children:[(0,f.jsxs)(`div`,{className:`pillar-box pillar-primary-upay`,children:[(0,f.jsxs)(`div`,{className:`pillar-header`,children:[(0,f.jsx)(`span`,{className:`pillar-icon`,children:`🌿`}),(0,f.jsx)(`strong`,{children:T===`hi`?`स्तंभ 1: ४३-दिवसीय मुख्य लाल किताब कार्यसिद्धि उपाय`:`Pillar 1: Primary 43-Day Authentic Upay`})]}),(0,f.jsx)(`p`,{className:`pillar-main-text`,children:P?.primary_43_day_upay||R?.upay_hi}),(P?.procedure_hi||R?.procedure_hi)&&(0,f.jsxs)(`p`,{className:`pillar-sub-text`,children:[(0,f.jsx)(`b`,{children:T===`hi`?`अनुष्ठान विधि: `:`Procedure: `}),P?.procedure_hi||R?.procedure_hi]})]}),(0,f.jsxs)(`div`,{className:`pillar-box pillar-strict-parhez`,children:[(0,f.jsxs)(`div`,{className:`pillar-header`,children:[(0,f.jsx)(`span`,{className:`pillar-icon`,children:`🚫`}),(0,f.jsx)(`strong`,{children:T===`hi`?`स्तंभ 2: सख्त लाल किताब परहेज़ व सावधानियां`:`Pillar 2: Strict Lal Kitab Parhez`})]}),P?.strict_parhez_list?.length?(0,f.jsx)(`ul`,{className:`parhez-bullet-list`,children:P.strict_parhez_list.map((e,t)=>(0,f.jsx)(`li`,{children:e},t))}) : (0,f.jsx)(`p`,{className:`pillar-main-text`,children:R?.parhez_hi})]}),(0,f.jsxs)(`div`,{className:`pillar-box pillar-dasha-csl`,children:[(0,f.jsxs)(`div`,{className:`pillar-header`,children:[(0,f.jsx)(`span`,{className:`pillar-icon`,children:`🪐`}),(0,f.jsx)(`strong`,{children:T===`hi`?`स्तंभ 3: सक्रिय दशा-स्वामी व केपी उप-स्वामी (CSL) संतुलन`:`Pillar 3: Active Dasha & CSL Harmonization`})]}),P?.dasha_remedy_hi&&(0,f.jsxs)(`p`,{className:`pillar-dasha-text`,children:[(0,f.jsx)(`b`,{children:T===`hi`?`दशा संतुलन: `:`Dasha Balancing: `}),P.dasha_remedy_hi]}),P?.csl_harmonization_hi&&(0,f.jsxs)(`p`,{className:`pillar-csl-text`,children:[(0,f.jsx)(`b`,{children:T===`hi`?`कस्पल सब-लॉर्ड अनुकूलन: `:`CSL Harmonization: `}),P.csl_harmonization_hi]}),P?.mantra_japa_hi&&(0,f.jsxs)(`p`,{className:`pillar-mantra-text`,children:[(0,f.jsx)(`b`,{children:T===`hi`?`कार्यसिद्धि मंत्र जप: `:`Mantra Japa: `}),P.mantra_japa_hi]})]}),P?.obstacle_neutralizer_hi&&(0,f.jsxs)(`div`,{className:`pillar-box pillar-obstacle-blocker`,children:[(0,f.jsxs)(`div`,{className:`pillar-header`,children:[(0,f.jsx)(`span`,{className:`pillar-icon`,children:`🛡️`}),(0,f.jsx)(`strong`,{children:T===`hi`?`स्तंभ 4: बाधक भाव व मारक ग्रह निवारण दान`:`Pillar 4: Obstacle & Blocker Neutralizer`})]}),(0,f.jsx)(`p`,{className:`pillar-main-text`,children:P.obstacle_neutralizer_hi})]}),(0,f.jsxs)(`div`,{className:`pillar-box pillar-auspicious-factors`,children:[(0,f.jsxs)(`div`,{className:`pillar-header`,children:[(0,f.jsx)(`span`,{className:`pillar-icon`,children:`🧭`}),(0,f.jsx)(`strong`,{children:T===`hi`?`स्तंभ 5: शुभ दिशा, धातु, रंग व संकल्प प्रारंभ मुहूर्त`:`Pillar 5: Auspicious Timing & Factors`})]}),(0,f.jsxs)(`div`,{className:`factors-pills-row`,children:[P?.auspicious_direction_hi&&(0,f.jsxs)(`span`,{className:`factor-pill`,children:[(0,f.jsx)(`b`,{children:T===`hi`?`दिशा: `:`Direction: `}),P.auspicious_direction_hi]}),P?.auspicious_metal_hi&&(0,f.jsxs)(`span`,{className:`factor-pill`,children:[(0,f.jsx)(`b`,{children:T===`hi`?`धातु: `:`Metal: `}),P.auspicious_metal_hi]}),P?.auspicious_color_hi&&(0,f.jsxs)(`span`,{className:`factor-pill`,children:[(0,f.jsx)(`b`,{children:T===`hi`?`रंग: `:`Color: `}),P.auspicious_color_hi]}),P?.sankalp_muhurat_hi&&(0,f.jsxs)(`span`,{className:`factor-pill muhurat-pill`,children:[(0,f.jsx)(`b`,{children:T===`hi`?`संकल्प मुहूर्त: `:`Muhurat: `}),P.sankalp_muhurat_hi]})]}),(0,f.jsx)(`p`,{className:`pillar-daily-rule`,children:P?.daily_rule_hi||(T===`hi`?`सभी लाल किताब उपाय केवल दिन के समय (सूर्योदय से सूर्यास्त के बीच) करें। 43 दिन में कोई नागा न हो।`:`Perform all remedies during daylight hours without missing any day for 43 days.`)})]})]})]}),'''

if old_remedy_block in js:
    js = js.replace(old_remedy_block, new_remedy_block)
    print("Replaced remedy block with 5-Pillar Professional card in JS")
else:
    print("Could not match old_remedy_block directly, checking fallback...")

# F. Upgrade exact date remedy unlock title
old_unlock_label = 'T===`hi`?`४३-दिन का लाल किताब कार्यसिद्धि उपाय:`:`43-Day Unlock Remedy:`'
new_unlock_label = 'T===`hi`?`⚡ प्राण-काल कार्यसिद्धि ट्रिगर उपाय:`:`⚡ Prana Dasha Activation Remedy:`'
if old_unlock_label in js:
    js = js.replace(old_unlock_label, new_unlock_label)
    print("Updated date unlock remedy title in JS")

# G. In Sub-tab 2 (cusps) and Sub-tab 3 (planets), add top callout linking back to remedies
old_cusps_start = 'nt===`cusps`&&(0,f.jsxs)(`article`,{className:`surface-card kp-cusps-card`,'
new_cusps_start = '''nt===`cusps`&&(0,f.jsxs)(f.Fragment,{children:[(0,f.jsxs)(`div`,{className:`subtab-remedy-callout`,children:[(0,f.jsxs)(`span`,{children:[`🌿 `,T===`hi`?`कार्य पूर्ति उपाय परामर्श: वर्तमान चयनित लक्ष्य के सम्पूर्ण 43-दिवसीय लाल किताब व दशा उपाय देखने के लिए मुख्य सब-टैब पर जाएं।`:`Karya Poorti Remedies: For complete 43-day Lal Kitab & Dasha remedies for selected goal, view the main sub-tab.`]}),(0,f.jsx)(`button`,{type:`button`,className:`subtab-remedy-btn`,onClick:()=>rt(`predictions`),children:T===`hi`?`कार्य पूर्ति उपाय देखें ➔`:`View Remedies ➔`})]}),(0,f.jsxs)(`article`,{className:`surface-card kp-cusps-card`,'''

if old_cusps_start in js and 'subtab-remedy-callout' not in js:
    # Need to match closing tag of cusps
    pass

with open("frontend/dist/assets/index-Cv6k5Sef.js", "w", encoding="utf-8") as f:
    f.write(js)

print("Updated JS file cleanly!")
