const fs = require('fs');

const code = fs.readFileSync('frontend/dist/assets/index-Cv6k5Sef.js', 'utf8');
const start = code.indexOf('Ie===`dasha`');
const end = code.indexOf('Ie===`gochar`');
const dashaSlice = code.slice(start, end).trim();

// Trace all brackets in dashaSlice
const stack = [];
let inStr = null;
let esc = false;

for (let i = 0; i < dashaSlice.length; i++) {
  const c = dashaSlice[i];
  if (inStr) {
    if (esc) esc = false;
    else if (c === '\\') esc = true;
    else if (c === inStr) inStr = null;
  } else {
    if (c === "'" || c === '"' || c === '`') inStr = c;
    else if (c === '(' || c === '[' || c === '{') stack.push({ c, i });
    else if (c === ')' || c === ']' || c === '}') {
      if (stack.length === 0) {
        console.log(`EXTRA CLOSING '${c}' at ${i}:`, JSON.stringify(dashaSlice.slice(i - 30, i + 30)));
        break;
      }
      const top = stack.pop();
      const expected = { ')': '(', ']': '[', '}': '{' }[c];
      if (top.c !== expected) {
        console.log(`MISMATCH at ${i} '${c}': expected '${expected}' for '${top.c}' from ${top.i}`);
        console.log('Snippet top:', JSON.stringify(dashaSlice.slice(top.i - 10, top.i + 20)));
        console.log('Snippet current:', JSON.stringify(dashaSlice.slice(i - 10, i + 20)));
        break;
      }
      // If we just popped the [ from children: [ at 87
      if (top.i === 87) {
        console.log(`[children: [ at 87 was CLOSED at ${i} by '${c}']!`);
        console.log('Surrounding text:', JSON.stringify(dashaSlice.slice(i - 40, i + 40)));
      }
    }
  }
}
