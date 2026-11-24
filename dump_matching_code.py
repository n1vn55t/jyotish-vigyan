with open('frontend/dist/assets/index-Cv6k5Sef.js', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find("ue===`matching`&&")
print(text[idx:idx + 4000])
