const fs = require('fs');

const code = fs.readFileSync('frontend/dist/assets/index-Cv6k5Sef.js', 'utf8');
const start = code.indexOf('Ie===`dasha`');
const end = code.indexOf('Ie===`gochar`');

console.log('start:', start, 'end:', end);
console.log('Snippet at end - 100 to end + 40:');
console.log(JSON.stringify(code.slice(end - 100, end + 40)));
