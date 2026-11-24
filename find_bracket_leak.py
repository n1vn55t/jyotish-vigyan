with open('frontend/dist/assets/index-Cv6k5Sef.js', 'r', encoding='utf-8') as f:
    text = f.read()

start_pos = 0
end_pos = len(text)

stack = []
in_string = None
escape = False

i = start_pos
while i < end_pos:
    c = text[i]
    if in_string:
        if escape:
            escape = False
        elif c == '\\':
            escape = True
        elif c == in_string:
            in_string = None
    else:
        if c in ("'", '"', '`'):
            in_string = c
        elif c in '([{':
            stack.append((c, i))
        elif c in ')]}':
            if not stack:
                print(f"Empty stack! Encountered {c} at {i}: {repr(text[i-30:i+30])}")
                break
            top, pos = stack.pop()
            expected = {')': '(', ']': '[', '}': '{'}[c]
            if top != expected:
                print(f"MISMATCH at {i} (char '{c}'):")
                print(f"Expected to close {top} opened at {pos}:")
                print(repr(text[pos-20:pos+40]))
                print(f"Encountered {c} at {i}:")
                print(repr(text[i-30:i+30]))
                break
    i += 1

print(f"Finished at {i}. Stack length: {len(stack)}")
if stack:
    print("Top 5 unclosed items:")
    for top, pos in stack[-5:]:
        print(f"Unclosed {top} at {pos}: {repr(text[pos-20:pos+40])}")
