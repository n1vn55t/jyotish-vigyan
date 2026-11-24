import os

js_path = 'frontend/dist/assets/index-Cv6k5Sef.js'
with open(js_path, 'r', encoding='utf-8') as f:
    js = f.read()

# Target around event form button and event-results start
marker1 = 'className:`event-form surface-card`'
pos1 = js.find(marker1)
if pos1 == -1:
    print("Could not find marker1")
    exit(1)

pos_btn = js.find('runEvent', pos1)
pos_form_close = js.find(')]}),', pos_btn)
if pos_form_close == -1:
    print("Could not find pos_form_close")
    exit(1)

form_close_str = ')]}),'
split_pos = pos_form_close + len(form_close_str)

# Top Karya Siddhi Remedies Card component code:
karya_siddhi_card_js = (
    '(()=>{let Y=n?.karya_siddhi_yogas?.[Ge];if(!Y)return null;return(0,f.jsxs)(`article`,{'
    'className:`surface-card karya-siddhi-remedy-card`,children:['
    '(0,f.jsxs)(`div`,{className:`card-heading`,children:['
    '(0,f.jsxs)(`h4`,{children:[`🌿 `,T===`hi`?`कार्यसिद्धि लाल किताब उपाय व योग:`:`Karya Siddhi Lal Kitab Upay & Yogas:`,` `,T===`hi`?Y.title_hi:Y.title_en]}),'
    '(0,f.jsx)(`span`,{className:`badge-tag ${Y.verdict_class||`success-moderate`}`,children:T===`hi`?Y.verdict_hi:Y.verdict_en})'
    ']}),'
    '(0,f.jsxs)(`div`,{className:`karya-siddhi-body`,children:['
    'Y.targeted_remedy&&(0,f.jsxs)(`div`,{className:`karya-remedy-box`,children:['
    '(0,f.jsxs)(`div`,{className:`remedy-row-highlight`,children:['
    '(0,f.jsx)(`strong`,{children:T===`hi`?`४३-दिन का अचूक कार्यसिद्धि उपाय:`:`43-Day Authentic Upay:`}),'
    '(0,f.jsx)(`p`,{children:Y.targeted_remedy.upay_hi})'
    ']}),'
    '(0,f.jsxs)(`div`,{className:`parhez-row-highlight`,children:['
    '(0,f.jsx)(`strong`,{children:T===`hi`?`सख्त परहेज़ (सावधानियां):`:`Strict Parhez (Precautions):`}),'
    '(0,f.jsx)(`p`,{children:Y.targeted_remedy.parhez_hi})'
    ']})'
    ']}),'
    'Y.formed_yogas&&Y.formed_yogas.length>0&&(0,f.jsxs)(`div`,{className:`karya-yogas-row`,children:['
    '(0,f.jsx)(`strong`,{children:T===`hi`?`⭐ सक्रिय कार्यसिद्धि योग:`:`Active Success Yogas:`}),'
    '(0,f.jsx)(`ul`,{children:Y.formed_yogas.map((e,t)=>(0,f.jsxs)(`li`,{children:[(0,f.jsx)(`b`,{children:e.name_hi}),` — `,e.description]},t))})'
    ']}),'
    'Y.blockers&&Y.blockers.length>0&&(0,f.jsxs)(`div`,{className:`karya-blockers-row`,children:['
    '(0,f.jsx)(`strong`,{children:T===`hi`?`⚠️ रुकावट व दोष (Blockers):`:`Blockers & Delays:`}),'
    '(0,f.jsx)(`ul`,{children:Y.blockers.map((e,t)=>(0,f.jsx)(`li`,{children:e},t))})'
    ']}),'
    'Y.activation_trigger&&(0,f.jsxs)(`div`,{className:`karya-trigger-row`,children:['
    '(0,f.jsx)(`strong`,{children:T===`hi`?`🎯 फलित होने का समय (Activation Trigger):`:`Activation Window:`}),'
    '(0,f.jsx)(`p`,{children:Y.activation_trigger})'
    ']})'
    ']})'
    ']})})(),'
)

# Also insert a prominent 43-Day Remedy Card at the TOP of event-results right after event-hero:
pos_event_hero = js.find('article`,{className:`surface-card event-hero`', split_pos)
pos_hero_close = js.find(']})]}),', pos_event_hero)
if pos_hero_close == -1:
    print("Could not find pos_hero_close")
    exit(1)

hero_close_str = ']})]}),'
split_hero = pos_hero_close + len(hero_close_str)

top_event_remedy_js = (
    'F?.remedy&&(0,f.jsxs)(`article`,{className:`surface-card event-practice event-practice-top`,children:['
    '(0,f.jsxs)(`div`,{className:`card-heading`,children:['
    '(0,f.jsxs)(`h4`,{children:[`🛡️ `,I(`eventRemedyTitle`)]}),'
    '(0,f.jsxs)(`span`,{className:`badge-tag`,children:[C[T][F.remedy.planet],` · `,I(`house`),` `,F.remedy.house,` · `,E(F.remedy.status,T)]})'
    ']}),'
    '(0,f.jsxs)(`div`,{className:`remedy-row-highlight`,children:['
    '(0,f.jsx)(`strong`,{children:T===`hi`?`४३-दिन का प्रामाणिक लाल किताब उपाय:`:`Authentic 43-Day Action:`}),'
    '(0,f.jsx)(`p`,{children:F.remedy.action[T]})'
    ']}),'
    '(0,f.jsxs)(`div`,{className:`parhez-row-highlight`,children:['
    '(0,f.jsx)(`strong`,{children:T===`hi`?`सख्त परहेज़ व सावधानियां:`:`Strict Parhez & Precautions:`}),'
    '(0,f.jsx)(`p`,{children:F.remedy.parhez[T]})'
    ']}),'
    '(0,f.jsxs)(`p`,{className:`remedy-reason-note`,children:[(0,f.jsx)(`strong`,{children:[I(`eventRemedyReason`),`: `]}),F.remedy.reason[T]]})'
    ']}),'
)

# Splice both into the JS string
new_js = js[:split_pos] + karya_siddhi_card_js + js[split_pos:split_hero] + top_event_remedy_js + js[split_hero:]

with open(js_path, 'w', encoding='utf-8') as f:
    f.write(new_js)

print("Successfully patched index-Cv6k5Sef.js!")

# Now add CSS rules to index-Cssn8VNl.css and App.css
css_rules = """
/* Enhanced Karya Siddhi & Event Remedy Cards */
.karya-siddhi-remedy-card {
  margin-top: 18px !important;
  border: 2px solid #b7834e !important;
  border-radius: 14px !important;
  background: #fffdf9 !important;
  padding: 20px 24px !important;
  box-shadow: 0 6px 20px rgba(183, 131, 78, 0.14) !important;
}
.karya-siddhi-remedy-card .card-heading {
  display: flex !important;
  justify-content: space-between !important;
  align-items: center !important;
  border-bottom: 1.5px solid #ebd9c3 !important;
  padding-bottom: 12px !important;
  margin-bottom: 14px !important;
}
.karya-siddhi-remedy-card .card-heading h4 {
  font-size: 16px !important;
  font-weight: 800 !important;
  color: #3b2a1a !important;
  margin: 0 !important;
}
.remedy-row-highlight {
  background: #f0fdf4 !important;
  border-left: 5px solid #16a34a !important;
  padding: 12px 16px !important;
  border-radius: 0 10px 10px 0 !important;
  margin-bottom: 12px !important;
}
.remedy-row-highlight strong {
  color: #15803d !important;
  font-size: 13.5px !important;
  display: block !important;
  margin-bottom: 5px !important;
}
.remedy-row-highlight p {
  color: #14532d !important;
  font-size: 14.5px !important;
  font-weight: 650 !important;
  margin: 0 !important;
  line-height: 1.55 !important;
}
.parhez-row-highlight {
  background: #fef2f2 !important;
  border-left: 5px solid #dc2626 !important;
  padding: 12px 16px !important;
  border-radius: 0 10px 10px 0 !important;
  margin-bottom: 14px !important;
}
.parhez-row-highlight strong {
  color: #b91c1c !important;
  font-size: 13.5px !important;
  display: block !important;
  margin-bottom: 5px !important;
}
.parhez-row-highlight p {
  color: #7f1d1d !important;
  font-size: 14.5px !important;
  font-weight: 650 !important;
  margin: 0 !important;
  line-height: 1.55 !important;
}
.karya-yogas-row, .karya-blockers-row, .karya-trigger-row {
  margin-top: 10px !important;
  font-size: 13.5px !important;
  line-height: 1.65 !important;
}
.karya-yogas-row strong { color: #1e3a8a !important; }
.karya-blockers-row strong { color: #991b1b !important; }
.karya-trigger-row strong { color: #b45309 !important; }
.karya-yogas-row ul, .karya-blockers-row ul {
  margin: 6px 0 0 20px !important;
  padding: 0 !important;
}
.event-practice-top {
  border: 2.5px solid #16a34a !important;
  background: #fcfdfd !important;
  margin-top: 18px !important;
  margin-bottom: 18px !important;
  padding: 20px 24px !important;
  border-radius: 14px !important;
  box-shadow: 0 6px 20px rgba(22, 163, 74, 0.12) !important;
}
.event-practice-top .card-heading {
  display: flex !important;
  justify-content: space-between !important;
  align-items: center !important;
  border-bottom: 1.5px solid #bbf7d0 !important;
  padding-bottom: 10px !important;
  margin-bottom: 14px !important;
}
.event-practice-top .card-heading h4 {
  font-size: 16px !important;
  font-weight: 800 !important;
  color: #14532d !important;
  margin: 0 !important;
}
.remedy-reason-note {
  font-size: 12.5px !important;
  color: #4b5563 !important;
  margin-top: 10px !important;
  font-style: italic !important;
}
"""

with open('frontend/dist/assets/index-Cssn8VNl.css', 'a', encoding='utf-8') as f:
    f.write(css_rules)

with open('frontend/src/App.css', 'a', encoding='utf-8') as f:
    f.write(css_rules)

print("Successfully patched CSS files!")
