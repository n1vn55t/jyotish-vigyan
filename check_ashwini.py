with open('frontend/dist/assets/index-Cv6k5Sef.js', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('Ashwini.Bharani')
if idx != -1:
    print("Found Ashwini.Bharani at", idx)
    print(text[max(0, idx - 100):min(len(text), idx + 600)])
else:
    print("Not found")
