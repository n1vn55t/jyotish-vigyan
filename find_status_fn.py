with open('frontend/dist/assets/index-Cv6k5Sef.js', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('` · `,E(n.varshphal_kundali.muntha.lord_status,T)')
# Search backwards for E= or function E(
pos = idx
while pos > 0:
    p1 = text.rfind('E=', 0, pos)
    p2 = text.rfind('const E', 0, pos)
    p3 = text.rfind('function E', 0, pos)
    p = max(p1, p2, p3)
    if p != -1:
        print(f"Found at {p}: {text[p:p+100]}")
        break
    pos -= 1000
