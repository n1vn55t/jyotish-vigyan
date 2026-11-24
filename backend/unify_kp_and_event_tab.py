import os

js_path = 'frontend/dist/assets/index-Cv6k5Sef.js'
with open(js_path, 'r', encoding='utf-8') as f:
    js = f.read()

# 1. Update tab navigation list `te`
old_te = '[`kp`,`KP Exact Date`],[`life_predictions`,`Life Predictions`],[`planets`,`Planet status`],[`event`,`Event timing`],[`forecast`,`Annual forecast`]'
new_te = '[`kp`,`KP & Event Timing`],[`life_predictions`,`Life Predictions`],[`planets`,`Planet status`],[`forecast`,`Annual forecast`]'

if old_te in js:
    js = js.replace(old_te, new_te, 1)
    print("Replaced te tab navigation!")
else:
    print("Warning: old_te not found, checking variations...")
    pos_te = js.find('var te=[')
    print("te snippet:", js[pos_te:pos_te+350])

# 2. Update Hindi and English translations for kp
old_hi_kp = 'kp:`केपी कुंडली व सटीक तारीख (KP Exact Date)`'
new_hi_kp = 'kp:`केपी कार्यसिद्धि व सटीक तारीख (KP & Event Timing)`'
if old_hi_kp in js:
    js = js.replace(old_hi_kp, new_hi_kp, 1)
    print("Updated Hindi kp tab title!")

old_en_kp = 'kp:`KP Exact Date & Cusps`'
new_en_kp = 'kp:`KP & Event Timing (Exact Dates)`'
if old_en_kp in js:
    js = js.replace(old_en_kp, new_en_kp, 1)
    print("Updated English kp tab title!")

# 3. Inside the KP tab, enhance the `nt === 'predictions'` view with the Harmonized Synthesis Card & Top Remedy Card
# Locate the start of `nt===`predictions`&&` inside `Ie===`kp``
pos_csl_card = js.find('article`,{className:`surface-card kp-csl-promise-card`')
if pos_csl_card == -1:
    print("Error: could not find kp-csl-promise-card")
    exit(1)

# Before kp-csl-promise-card, let's insert the Harmonized Synthesis Card and Top Remedy Card:
# Let's inspect what is right before kp-csl-promise-card
# Usually: (0,f.jsx)(`button`,{type:`button`,className:`kp-goal-btn ...`},e.id))})]}),
pos_goal_pills_end = js.rfind(')]}),', 0, pos_csl_card)
if pos_goal_pills_end == -1:
    print("Error: could not find goal pills end")
    exit(1)

insert_pos = pos_goal_pills_end + len(')]}),')

harmonized_cards_js = (
    '(()=>{let H=n?.harmonized_event_predictions?.[et]||n?.kp_analysis?.harmonized_predictions?.[et];'
    'let Y=n?.karya_siddhi_yogas?.[et];'
    'let R=H?.targeted_remedy||Y?.targeted_remedy||{};'
    'return(0,f.jsxs)(f.Fragment,{children:['
    # Top 43-Day Authentic Remedy Card
    'R.upay_hi&&(0,f.jsxs)(`article`,{className:`surface-card karya-siddhi-remedy-card`,children:['
    '(0,f.jsxs)(`div`,{className:`card-heading`,children:['
    '(0,f.jsxs)(`h4`,{children:[`🌿 `,T===`hi`?`४३-दिवसीय कार्यसिद्धि लाल किताब उपाय व परहेज़:`:`43-Day Karya Siddhi Lal Kitab Upay & Parhez:`,` `,T===`hi`?H?.title_hi||t?.title_hi:t?.title_hi]}),'
    '(0,f.jsx)(`span`,{className:`badge-tag ${H?.verdict_class||`success-moderate`}`,children:T===`hi`?H?.verdict_hi||t?.verdict_hi:t?.verdict_hi})'
    ']}),'
    '(0,f.jsxs)(`div`,{className:`karya-siddhi-body`,children:['
    '(0,f.jsxs)(`div`,{className:`remedy-row-highlight`,children:['
    '(0,f.jsx)(`strong`,{children:T===`hi`?`४३-दिन का अचूक कार्यसिद्धि उपाय:`:`43-Day Authentic Upay:`}),'
    '(0,f.jsx)(`p`,{children:R.upay_hi})'
    ']}),'
    'R.parhez_hi&&(0,f.jsxs)(`div`,{className:`parhez-row-highlight`,children:['
    '(0,f.jsx)(`strong`,{children:T===`hi`?`सख्त परहेज़ (सावधानियां):`:`Strict Parhez (Precautions):`}),'
    '(0,f.jsx)(`p`,{children:R.parhez_hi})'
    ']})'
    ']})'
    ']}),'
    # Harmonized Synthesis Card
    'H&&(0,f.jsxs)(`article`,{className:`surface-card harmonized-synthesis-card`,children:['
    '(0,f.jsxs)(`div`,{className:`synthesis-header`,children:['
    '(0,f.jsxs)(`div`,{children:['
    '(0,f.jsx)(`span`,{className:`synthesis-tag`,children:T===`hi`?`केपी + वैदिक कार्यसिद्धि संयुक्त विश्लेषण`:`KP + Vedic Unified Synthesis`}),'
    '(0,f.jsxs)(`h4`,{children:[`🎯 `,H.title_hi]})'
    ']}),'
    '(0,f.jsxs)(`div`,{className:`synthesis-score-box`,children:['
    '(0,f.jsx)(`span`,{className:`score-lbl`,children:T===`hi`?`संयुक्त कार्यसिद्धि अंक`:`Unified Score`}),'
    '(0,f.jsxs)(`strong`,{children:[H.unified_score,`/100`]}),'
    '(0,f.jsx)(`span`,{className:`badge-tag ${H.verdict_class}`,children:H.verdict_hi})'
    ']})'
    ']}),'
    '(0,f.jsx)(`p`,{className:`synthesis-summary`,children:H.summary_hi}),'
    '(0,f.jsxs)(`div`,{className:`synthesis-grid`,children:['
    '(0,f.jsxs)(`div`,{className:`synthesis-col kp-col`,children:['
    '(0,f.jsxs)(`strong`,{children:[`🏛️ `,T===`hi`?`केपी उप-स्वामी (CSL) पुष्टि:`:`KP Sub-Lord Check:`]}),'
    '(0,f.jsx)(`p`,{children:H.kp_csl_evaluation?.summary_hi}),'
    '(0,f.jsxs)(`p`,{children:[(0,f.jsx)(`b`,{children:T===`hi`?`सकारात्मक भाव: `:`Supportive: `}),H.kp_csl_evaluation?.supportive_houses?.join(`, `)]}),'
    '(0,f.jsxs)(`p`,{children:[(0,f.jsx)(`b`,{children:T===`hi`?`बाधा भाव: `:`Obstruction: `}),H.kp_csl_evaluation?.obstruction_houses?.join(`, `)]})'
    ']}),'
    '(0,f.jsxs)(`div`,{className:`synthesis-col vedic-col`,children:['
    '(0,f.jsxs)(`strong`,{children:[`⭐ `,T===`hi`?`वैदिक कार्यसिद्धि योग व रुकावटें:`:`Vedic Yogas & Blockers:`]}),'
    'H.vedic_karya_siddhi?.formed_yogas?.length>0?(0,f.jsx)(`ul`,{children:H.vedic_karya_siddhi.formed_yogas.map((y,i)=>(0,f.jsxs)(`li`,{children:[(0,f.jsx)(`b`,{children:y.name_hi}),` — `,y.description]},i))}):(0,f.jsx)(`p`,{children:T===`hi`?`सामान्य ग्रह प्रभाव`:`Neutral placements`}),'
    'H.vedic_karya_siddhi?.blockers?.length>0&&(0,f.jsxs)(`p`,{className:`blocker-text`,children:[(0,f.jsx)(`b`,{children:`⚠️ `}),H.vedic_karya_siddhi.blockers.join(`; `)]}),'
    'H.vedic_karya_siddhi?.activation_trigger&&(0,f.jsxs)(`p`,{className:`trigger-text`,children:[(0,f.jsx)(`b`,{children:`🎯 `}),H.vedic_karya_siddhi.activation_trigger]})'
    ']})'
    ']})'
    ']})'
    ']})})(),'
)

new_js = js[:insert_pos] + harmonized_cards_js + js[insert_pos:]

# 4. If someone clicks on event (or if Ie === 'event'), also route to kp tab
old_event_condition = 'Ie===`event`&&'
new_event_condition = '(Ie===`event`||Ie===`kp_unified`)&&'
new_js = new_js.replace(old_event_condition, new_event_condition)

with open(js_path, 'w', encoding='utf-8') as f:
    f.write(new_js)

print("Successfully unified KP and Event Timing in index-Cv6k5Sef.js!")

# 5. Add styling for harmonized synthesis card
css_additions = """
/* Harmonized KP & Vedic Synthesis Card */
.harmonized-synthesis-card {
  margin-top: 18px !important;
  border: 2px solid #2563eb !important;
  border-radius: 14px !important;
  background: #f8faff !important;
  padding: 22px 24px !important;
  box-shadow: 0 6px 20px rgba(37, 99, 235, 0.12) !important;
}
.synthesis-header {
  display: flex !important;
  justify-content: space-between !important;
  align-items: flex-start !important;
  border-bottom: 1.5px solid #dbeafe !important;
  padding-bottom: 14px !important;
  margin-bottom: 14px !important;
  gap: 16px !important;
}
.synthesis-tag {
  font-size: 11px !important;
  font-weight: 800 !important;
  color: #1e40af !important;
  text-transform: uppercase !important;
  letter-spacing: 0.5px !important;
  background: #dbeafe !important;
  padding: 3px 8px !important;
  border-radius: 6px !important;
  display: inline-block !important;
  margin-bottom: 6px !important;
}
.synthesis-header h4 {
  font-size: 18px !important;
  font-weight: 800 !important;
  color: #1e3a8a !important;
  margin: 0 !important;
}
.synthesis-score-box {
  display: flex !important;
  flex-direction: column !important;
  align-items: flex-end !important;
  gap: 3px !important;
}
.synthesis-score-box .score-lbl {
  font-size: 11px !important;
  color: #64748b !important;
  font-weight: 600 !important;
}
.synthesis-score-box strong {
  font-size: 22px !important;
  color: #1e40af !important;
  font-weight: 850 !important;
}
.synthesis-summary {
  font-size: 14.5px !important;
  line-height: 1.6 !important;
  color: #1e293b !important;
  font-weight: 550 !important;
  margin-bottom: 16px !important;
  background: #ffffff !important;
  padding: 12px 16px !important;
  border-radius: 8px !important;
  border-left: 4px solid #3b82f6 !important;
}
.synthesis-grid {
  display: grid !important;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)) !important;
  gap: 16px !important;
}
.synthesis-col {
  background: #ffffff !important;
  padding: 14px 18px !important;
  border-radius: 10px !important;
  border: 1px solid #e2e8f0 !important;
}
.synthesis-col strong {
  font-size: 14px !important;
  display: block !important;
  margin-bottom: 8px !important;
}
.kp-col strong { color: #1e40af !important; }
.vedic-col strong { color: #b45309 !important; }
.synthesis-col p {
  font-size: 13px !important;
  color: #334155 !important;
  margin: 4px 0 !important;
  line-height: 1.5 !important;
}
.synthesis-col ul {
  margin: 6px 0 6px 18px !important;
  padding: 0 !important;
  font-size: 12.5px !important;
  color: #334155 !important;
}
.blocker-text { color: #991b1b !important; font-weight: 600 !important; }
.trigger-text { color: #065f46 !important; font-weight: 600 !important; }
"""

with open('frontend/dist/assets/index-Cssn8VNl.css', 'a', encoding='utf-8') as f:
    f.write(css_additions)

with open('frontend/src/App.css', 'a', encoding='utf-8') as f:
    f.write(css_additions)

print("Successfully added CSS styles!")
