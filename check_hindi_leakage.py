with open('frontend/dist/assets/index-Cv6k5Sef.js', 'r', encoding='utf-8') as f:
    text = f.read()

# Let's locate the Hindi dictionary
hi_idx = text.find('hi:{chartMode:')
if hi_idx == -1:
    hi_idx = text.find('hi:{')

print("Found hi:{ at", hi_idx)
# Let's extract 15000 characters from hi:{
hi_dict_text = text[hi_idx:hi_idx + 18000]

# Search for any raw English patterns like " [A-Za-z]{4,} " in Hindi strings
import re
lines = hi_dict_text.split(',')
suspicious = []
for line in lines:
    # Look for key: "val" where val has substantial English words not in parentheses
    m = re.search(r'([a-zA-Z0-9_]+):`([^`]+)`', line)
    if m:
        k, v = m.group(1), m.group(2)
        # Check if v contains ASCII english words > 3 letters that are not in parentheses
        clean_v = re.sub(r'\([^\)]*\)', '', v)
        words = re.findall(r'[a-zA-Z]{4,}', clean_v)
        if words:
            suspicious.append((k, v, words))

print(f"Total suspicious Hindi keys found: {len(suspicious)}")
for k, v, w in suspicious[:20]:
    print(f"Key: {k}")
    print(f"  Val: {v}")
    print(f"  English words: {w}")
