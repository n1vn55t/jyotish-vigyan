with open('frontend/dist/assets/index-Cv6k5Sef.js', 'r', encoding='utf-8') as f:
    text = f.read()

for t in ['planets', 'remedies']:
    pos = 0
    while True:
        idx = text.find(f"Ie===`{t}`", pos)
        if idx == -1:
            break
        print(f"=== Found Ie===`{t}` at {idx} ===")
        print(text[idx:idx + 300])
        pos = idx + 1
