with open('frontend/dist/assets/index-Cv6k5Sef.js', 'r', encoding='utf-8') as f:
    code = f.read()

pos = code.find('function ce(')
print('function ce found at:', pos)
if pos != -1:
    print(code[pos:pos+500])
