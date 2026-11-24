with open('frontend/dist/assets/index-Cv6k5Sef.js', 'r', encoding='utf-8') as f:
    text = f.read()

pos = 0
while True:
    idx = text.find('hindi:`हिन्दी`', pos)
    if idx == -1:
        break
    print("Found hindi:`हिन्दी` at", idx)
    print(text[max(0, idx - 100):min(len(text), idx + 400)])
    pos = idx + 1
