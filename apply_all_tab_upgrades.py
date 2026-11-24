with open('frontend/dist/assets/index-Cv6k5Sef.js', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Overview Tab Target
stats_target = "(0,f.jsx)(je,{label:I(`sleeping`),value:Ot.SLEEPING,detail:I(`sleepingRule`),tone:`tone-violet`})]}),"
overview_insert = "(n.prioritized_remedies&&n.prioritized_remedies.length>0&&(0,f.jsxs)(`article`,{className:`surface-card active-remedy-highlight-card`,style:{border:`1px solid #10b981`,background:`linear-gradient(135deg, rgba(16, 185, 129, 0.08), rgba(245, 158, 11, 0.06))`,borderRadius:`12px`,padding:`1.25rem`,margin:`1rem 0`,boxShadow:`0 4px 16px rgba(0,0,0,0.06)`},children:[(0,f.jsxs)(`div`,{style:{display:`flex`,alignItems:`center`,justifyContent:`space-between`,marginBottom:`0.75rem`,flexWrap:`wrap`,gap:`0.5rem`},children:[(0,f.jsxs)(`div`,{children:[(0,f.jsx)(`span`,{style:{fontSize:`0.75rem`,fontWeight:`700`,color:`#059669`,textTransform:`uppercase`,letterSpacing:`0.05em`},children:T===`hi`?`🌿 तात्कालिक मुख्य लाल किताब उपाय परामर्श`:`PRIMARY ACTIVE LAL KITAB REMEDY`}),(0,f.jsxs)(`h4`,{style:{margin:`0.25rem 0 0`,fontSize:`1.15rem`,fontWeight:`700`},children:[T===`hi`?`प्राथमिक उपचार: `:`Primary Focus: `,C[T][n.prioritized_remedies[0].planet],` (${T===`hi`?`भाव`:`House`} ${n.prioritized_remedies[0].house} · ${E(n.prioritized_remedies[0].status,T)})`]})]}),(0,f.jsx)(`button`,{type:`button`,className:`primary-button`,style:{padding:`0.5rem 1rem`,fontSize:`0.85rem`},onClick:()=>Le(`remedies`),children:T===`hi`?`संपूर्ण उपाय व परहेज़ देखें ➔`:`View All Remedies ➔`})]}),(0,f.jsxs)(`div`,{style:{background:`rgba(255,255,255,0.7)`,padding:`0.85rem 1rem`,borderRadius:`8px`,marginBottom:`0.5rem`,borderLeft:`4px solid #10b981`},children:[(0,f.jsx)(`strong`,{style:{color:`#065f46`},children:T===`hi`?`४३-दिन का शास्त्रीय उपाय:`:`43-Day Authentic Upay:`}),` `,(0,f.jsx)(`span`,{children:O(n.prioritized_remedies[0],T,`action`)})]}),(0,f.jsxs)(`div`,{style:{background:`rgba(255,255,255,0.7)`,padding:`0.85rem 1rem`,borderRadius:`8px`,borderLeft:`4px solid #f59e0b`},children:[(0,f.jsx)(`strong`,{style:{color:`#92400e`},children:T===`hi`?`सख्त परहेज़ व सावधानी:`:`Strict Parhez:`}),` `,(0,f.jsx)(`span`,{children:O(n.prioritized_remedies[0],T,`parhez`)})]})]})),"

# 2. Dasha Tab Target
dasha_target = "C[T][kt.birth_nakshatra.lord]]})]}),(0,f.jsx)(ge,{lifecycle:kt.lifecycle,language:T,t:I}),"
dasha_insert = "(kt&&At&&(0,f.jsxs)(`article`,{className:`surface-card dasha-remedy-highlight-card`,style:{border:`1px solid #3b82f6`,background:`linear-gradient(135deg, rgba(59, 130, 246, 0.08), rgba(99, 102, 241, 0.06))`,borderRadius:`12px`,padding:`1.25rem`,margin:`1rem 0`},children:[(0,f.jsxs)(`div`,{style:{display:`flex`,alignItems:`center`,justifyContent:`space-between`,marginBottom:`0.5rem`,flexWrap:`wrap`,gap:`0.5rem`},children:[(0,f.jsx)(`span`,{style:{fontSize:`0.75rem`,fontWeight:`700`,color:`#2563eb`,textTransform:`uppercase`},children:T===`hi`?`⚡ सक्रिय विंशोत्तरी दशा संतुलन उपाय`:`ACTIVE DASHA HARMONIZATION UPAY`}),(0,f.jsx)(`button`,{type:`button`,className:`secondary-button`,style:{fontSize:`0.8rem`,padding:`0.35rem 0.75rem`},onClick:()=>Le(`remedies`),children:T===`hi`?`सभी उपाय देखें ➔`:`All Remedies ➔`})]}),(0,f.jsxs)(`p`,{style:{margin:`0.25rem 0 0.5rem`,fontSize:`0.95rem`},children:[T===`hi`?`वर्तमान में आप `:`Currently under `,C[T][At.mahadasha.lord],` → `,C[T][At.antardasha.lord],` `,T===`hi`?`की विंशोत्तरी अवधि में हैं। इस समय दशा-स्वामी की ऊर्जा को संतुलित रखने के लिए नीचे दिए गए उपाय का पालन करें:`:`period. Follow this guidance to balance running Dasha lords:`]}),(0,f.jsxs)(`div`,{style:{background:`rgba(255,255,255,0.7)`,padding:`0.75rem 1rem`,borderRadius:`8px`,marginBottom:`0.5rem`,borderLeft:`4px solid #3b82f6`},children:[(0,f.jsx)(`strong`,{style:{color:`#1e40af`},children:T===`hi`?`दशा स्वामी उपाय:`:`Dasha Lord Upay:`}),` `,me(At.mahadasha.lord,n.planet_analysis[At.mahadasha.lord],T)]}),(0,f.jsxs)(`div`,{style:{background:`rgba(255,255,255,0.7)`,padding:`0.75rem 1rem`,borderRadius:`8px`,borderLeft:`4px solid #f59e0b`},children:[(0,f.jsx)(`strong`,{style:{color:`#92400e`},children:T===`hi`?`दशा परहेज़:`:`Dasha Parhez:`}),` `,he(At.mahadasha.lord,n.planet_analysis[At.mahadasha.lord],T)]})]}),(0,f.jsx)(ge,{lifecycle:kt.lifecycle,language:T,t:I}),"

ok = True
if stats_target in text:
    text = text.replace(stats_target, stats_target + overview_insert)
    print("Added remedy highlight to Overview tab!")
else:
    print("Stats target not found!")
    ok = False

if dasha_target in text:
    text = text.replace(dasha_target, dasha_insert)
    print("Added Dasha balance card to Dasha tab!")
else:
    print("Dasha target not found!")
    ok = False

if ok:
    with open('frontend/dist/assets/index-Cv6k5Sef.js', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Successfully updated index-Cv6k5Sef.js with all upgrades!")
