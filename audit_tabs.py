with open('frontend/dist/assets/index-Cv6k5Sef.js', 'r', encoding='utf-8') as f:
    text = f.read()

tabs = ['overview', 'kundali', 'varshphal', 'gochar', 'dasha', 'santana', 'kp', 'life_predictions', 'planets', 'forecast', 'rins', 'matching', 'remedies']

for t in tabs:
    needle = f"Ie==='{t}'"
    idx = text.find(needle)
    if idx == -1:
        needle = f'Ie==="{t}"'
        idx = text.find(needle)
    if idx != -1:
        print(f"=== Tab '{t}' found at {idx} ===")
        print(text[idx:idx + 500])
    else:
        print(f"=== Tab '{t}' NOT found with Ie === '{t}' ===")
