const fs = require('fs');
const { parseAst } = require('./frontend/node_modules/rolldown/dist/parse-ast-index.mjs');

const code = fs.readFileSync('frontend/dist/assets/index-Cv6k5Sef.js', 'utf8');
const start = code.indexOf('Ie===`dasha`');
const end = code.indexOf('Ie===`gochar`');
const dashaSlice = code.slice(start, end).trim();

// Inside dashaSlice:
// Ie===`dasha`&&kt&&At&&(0,f.jsxs)(`div`,{className:`tab-content dasha-content`,children:[ ... ]})
// Let's find children of the main div
const childrenStart = dashaSlice.indexOf('children:[');
const inner = dashaSlice.slice(childrenStart + 'children:['.length, -3); // remove ]}) at end

console.log('Testing each child of dasha tab...');
// Let's split by top-level items or test prefixes
for (let len = 100; len < inner.length; len += 100) {
  const sub = inner.slice(0, len);
  // try closing it with ]})
  try {
    parseAst('(0,f.jsxs)(`div`,{children:[' + sub + ']})');
    console.log(`Valid prefix up to length ${len}`);
  } catch (e) {
    // it will usually be incomplete, but let's see where the error type changes
  }
}
