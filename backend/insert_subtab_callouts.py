# -*- coding: utf-8 -*-
with open("frontend/dist/assets/index-Cv6k5Sef.js", "r", encoding="utf-8") as f:
    js = f.read()

callout_code = '(0,f.jsxs)(`div`,{className:`subtab-remedy-callout`,children:[(0,f.jsxs)(`span`,{children:[`🌿 `,T===`hi`?`कार्य पूर्ति उपाय परामर्श: वर्तमान चयनित लक्ष्य के सम्पूर्ण ४३-दिवसीय लाल किताब, दशा व केपी उपाय देखने के लिए ' + "'कार्य पूर्ति प्रॉमिस व सटीक तारीखें'" + ' सब-टैब पर जाएं।`:`Karya Poorti Remedies: For 43-day Lal Kitab & Dasha remedies for the selected goal, view the main sub-tab.`]}),(0,f.jsx)(`button`,{type:`button`,className:`subtab-remedy-btn`,onClick:()=>rt(`predictions`),children:T===`hi`?`कार्य पूर्ति उपाय देखें ➔`:`View Remedies ➔`})]}),'

# Insert after cusps card-heading
target_cusps = ')]}),(0,f.jsx)(`div`,{className:`table-wrapper`,children:(0,f.jsxs)(`table`,{className:`analysis-table kp-table`,'
if target_cusps in js:
    js = js.replace(target_cusps, ')]}),' + callout_code + '(0,f.jsx)(`div`,{className:`table-wrapper`,children:(0,f.jsxs)(`table`,{className:`analysis-table kp-table`,', 1)
    print("Inserted callout in cusps card")

# Insert after planets card-heading
target_planets = ')]})}),(0,f.jsx)(`div`,{className:`table-wrapper`,children:(0,f.jsxs)(`table`,{className:`analysis-table kp-table`,'
if target_planets in js:
    js = js.replace(target_planets, ')]})}),' + callout_code + '(0,f.jsx)(`div`,{className:`table-wrapper`,children:(0,f.jsxs)(`table`,{className:`analysis-table kp-table`,', 1)
    print("Inserted callout in planets card")

with open("frontend/dist/assets/index-Cv6k5Sef.js", "w", encoding="utf-8") as f:
    f.write(js)

print("Updated JS with callouts!")
