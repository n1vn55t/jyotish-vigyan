# -*- coding: utf-8 -*-
with open("frontend/dist/assets/index-Cv6k5Sef.js", "r", encoding="utf-8") as f:
    js = f.read()

callout_code = '(0,f.jsxs)(`div`,{className:`subtab-remedy-callout`,children:[(0,f.jsxs)(`span`,{children:[`🌿 `,T===`hi`?`कार्य पूर्ति उपाय परामर्श: वर्तमान चयनित लक्ष्य के सम्पूर्ण ४३-दिवसीय लाल किताब, दशा व केपी उपाय देखने के लिए \'कार्य पूर्ति प्रॉमिस व सटीक तारीखें\' सब-टैब पर जाएं।`:`Karya Poorti Remedies: For 43-day Lal Kitab & Dasha remedies for the selected goal, view the main sub-tab.`]}),(0,f.jsx)(`button`,{type:`button`,className:`subtab-remedy-btn`,onClick:()=>rt(`predictions`),children:T===`hi`?`कार्य पूर्ति उपाय देखें ➔`:`View Remedies ➔`})]}),'

target = '9 KP Planets & ABCD Significators`]})}),(0,f.jsx)(`div`,{className:`table-wrapper`'
replacement = '9 KP Planets & ABCD Significators`]})}),' + callout_code + '(0,f.jsx)(`div`,{className:`table-wrapper`'

if target in js:
    js = js.replace(target, replacement, 1)
    with open("frontend/dist/assets/index-Cv6k5Sef.js", "w", encoding="utf-8") as f:
        f.write(js)
    print("Inserted callout in planets card successfully!")
else:
    print("Target not found in planets card")
