with open('frontend/dist/assets/index-Cv6k5Sef.js', 'r', encoding='utf-8') as f:
    text = f.read()

import re

hi_start = 246128
# Find the end of this object
hi_text = text[hi_start:hi_start + 25000]
end_match = re.search(r'\n\}\;|\}\;\n|\}\;const|\}\;function', hi_text)
if end_match:
    hi_text = hi_text[:end_match.start()]

print(f"Length of main hi dictionary: {len(hi_text)}")

lines = hi_text.split(',')
suspicious = []
for line in lines:
    m = re.search(r'([a-zA-Z0-9_]+):`([^`]+)`', line)
    if m:
        k, v = m.group(1), m.group(2)
        # Check if v contains ASCII english words > 3 letters that are not in parentheses
        clean_v = re.sub(r'\([^\)]*\)', '', v)
        words = re.findall(r'[a-zA-Z]{4,}', clean_v)
        if words:
            suspicious.append((k, v, words))

print(f"Suspicious keys in main hi dict: {len(suspicious)}")
for k, v, w in suspicious:
    print(f"Key: {k}")
    print(f"  Val: {v}")
    print(f"  English words: {w}")
