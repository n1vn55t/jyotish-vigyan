with open('frontend/dist/assets/index-Cv6k5Sef.js', 'r', encoding='utf-8') as f:
    text = f.read()

en_dict = text[230774:246128]
hi_dict = text[246128:246128 + 16500]

tab_keys = ['overview', 'kundali', 'varshphal', 'gochar', 'dasha', 'santana', 'kp', 'life_predictions', 'planetStatus', 'forecast', 'rins', 'matching', 'remedies']

print("=== CHECKING TAB KEYS IN EN DICT ===")
for k in tab_keys:
    if f"{k}:" in en_dict:
        # Extract value
        idx = en_dict.find(f"{k}:`")
        val = en_dict[idx + len(k) + 2:en_dict.find("`", idx + len(k) + 2)]
        print(f"  {k}: '{val}'")
    else:
        print(f"  MISSING IN EN: {k}")

print("\n=== CHECKING TAB KEYS IN HI DICT ===")
for k in tab_keys:
    if f"{k}:" in hi_dict:
        idx = hi_dict.find(f"{k}:`")
        val = hi_dict[idx + len(k) + 2:hi_dict.find("`", idx + len(k) + 2)]
        print(f"  {k}: '{val}'")
    else:
        print(f"  MISSING IN HI: {k}")
