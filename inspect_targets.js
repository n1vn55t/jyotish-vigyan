const fs = require('fs');

const code = fs.readFileSync('frontend/dist/assets/index-Cv6k5Sef.js', 'utf8');

const targets = [
  { name: 'kundali', start: 'Ie===`kundali`', next: 'Ie===`varshphal`' },
  { name: 'dasha', start: 'Ie===`dasha`', next: 'Ie===`gochar`' },
  { name: 'gochar', start: 'Ie===`gochar`', next: 'Ie===`santana`' },
  { name: 'planets', start: 'Ie===`planets`', next: 'Ie===`dasha`' },
  { name: 'forecast', start: 'Ie===`forecast`', next: 'Ie===`rins`' },
  { name: 'remedies', start: 'Ie===`remedies`', next: 'safety-banner' }
];

for (const t of targets) {
  const p1 = code.indexOf(t.start);
  const p2 = code.indexOf(t.next, p1);
  console.log(`=== TAB: ${t.name} === (pos ${p1} to ${p2})`);
  console.log('Snippet before end:', JSON.stringify(code.slice(p2 - 120, p2)));
}
