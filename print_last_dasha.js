const fs = require('fs');

const code = fs.readFileSync('frontend/dist/assets/index-Cv6k5Sef.js', 'utf8');
const start = code.indexOf('Ie===`dasha`');
const end = code.indexOf('Ie===`gochar`');
const dashaSlice = code.slice(start, end).trim();

console.log('Last 50 chars of dashaSlice:');
console.log(JSON.stringify(dashaSlice.slice(-50)));
