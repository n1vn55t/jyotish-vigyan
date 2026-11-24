with open('frontend/dist/assets/index-Cv6k5Sef.js', 'r', encoding='utf-8') as f:
    text = f.read()

# Let's search for matching in the main hi dictionary (around 246128)
hi_dict = text[246128:246128 + 16500]

idx = hi_dict.find('matching:')
if idx != -1:
    print("Found matching: in hi dict:")
    print(hi_dict[max(0, idx - 50):min(len(hi_dict), idx + 200)])
else:
    print("matching: NOT found in hi dict!")
