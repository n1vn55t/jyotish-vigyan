with open('frontend/dist/assets/index-Cv6k5Sef.js', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('overview:`अवलोकन`')
if idx == -1:
    idx = text.find('overview:')
print("Snippet around Hindi tab names:")
print(text[max(0, idx - 100):min(len(text), idx + 800)])
