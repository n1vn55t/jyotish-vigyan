// No ports are opened: route() is called directly with a stubbed Python forwarder.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import { route, checkShape } from './routes.js';

const cityDb = fileURLToPath(new URL('../backend/data/geonames.sqlite3', import.meta.url));
const birth = { date: '1990-01-15', time: '10:30:00', tz: 'Asia/Kolkata', lat: 25.4358, lon: 81.8463 };
const calls = [];
const deps = { cityDb, forward: async (ep, body) => { calls.push([ep, body]); return { status: 200, body: '{"kind":"stub"}' }; } };

test('valid request is forwarded unchanged and the Python body is returned as is', async () => {
  const body = JSON.stringify({ birth, query_time: '2026-11-30T10:00:00+05:30' });
  const r = await route('POST', '/api/chart', body, deps);
  assert.equal(r.status, 200);
  assert.equal(r.body, '{"kind":"stub"}');
  assert.deepEqual(JSON.parse(calls.at(-1)[1]), JSON.parse(body));
  assert.equal(calls.at(-1)[0], 'chart');
});

test('Python errors pass through unchanged (no Node fallback)', async () => {
  const d = { ...deps, forward: async () => ({ status: 422, body: '{"detail":"Placidus is undefined"}' }) };
  const r = await route('POST', '/api/kp', JSON.stringify({ birth }), d);
  assert.equal(r.status, 422);
  assert.equal(r.body, '{"detail":"Placidus is undefined"}');
});

test('compute service down gives 503, never a substitute result', async () => {
  const d = { ...deps, forward: async () => { throw new Error('ECONNREFUSED'); } };
  const r = await route('POST', '/api/chart', JSON.stringify({ birth }), d);
  assert.equal(r.status, 503);
  assert.equal(JSON.parse(r.body).kind, undefined);
});

test('shape checks', async () => {
  assert.deepEqual(checkShape('chart', { birth }), []);
  assert.ok(checkShape('chart', { birth: { ...birth, lat: 99 } }).length);
  assert.ok(checkShape('timing', { birth, event: 'marriage' }).some((e) => e.includes('judgment_place')));
  assert.equal((await route('POST', '/api/chart', 'not json', deps)).status, 400);
  assert.equal((await route('GET', '/api/chart', '', deps)).status, 405);
  assert.equal(await route('GET', '/index.html', '', deps), null);
});

test('city search returns places with IANA tz from the database', async () => {
  const r = await route('GET', '/api/cities?q=prayagraj', '', deps);
  const rows = JSON.parse(r.body);
  assert.ok(rows.length > 0);
  assert.equal(rows[0].tz, 'Asia/Kolkata');
  assert.equal(typeof rows[0].lat, 'number');
  assert.deepEqual(JSON.parse((await route('GET', '/api/cities?q=a', '', deps)).body), []);
});

test('Node adds no astrological field to the request', async () => {
  const body = { birth, judgment_place: { lat: 28.6, lon: 77.2, tz: 'Asia/Kolkata' }, event: 'marriage' };
  await route('POST', '/api/timing', JSON.stringify(body), deps);
  assert.deepEqual(Object.keys(JSON.parse(calls.at(-1)[1])).sort(), Object.keys(body).sort());
});

test('ask needs a question; name is optional text', async () => {
  assert.deepEqual(checkShape('ask', { birth, question: 'shaadi kab', name: 'Ravi', lang: 'hi' }), []);
  assert.ok(checkShape('ask', { birth }).some((e) => e.includes('question')));
  assert.ok(checkShape('ask', { birth, question: 'x', lang: 'fr' }).some((e) => e.includes('lang')));
  assert.deepEqual(checkShape('ask', { birth, question: 'kab', context_topics: ['marriage'] }), []);
  for (const bad of ['marriage', Array(9).fill('job'), [1], ['Bad Topic']])
    assert.ok(checkShape('ask', { birth, question: 'kab', context_topics: bad }).some((e) => e.includes('context_topics')));
  assert.ok(checkShape('chart', { birth, name: 7 }).some((e) => e.includes('name')));
  const r = await route('POST', '/api/ask', JSON.stringify({ birth, question: 'job' }), deps);
  assert.equal(calls.at(-1)[0], 'ask');
  assert.equal(r.status, 200);
});

test('predict accepts bounded year counts only', async () => {
  assert.deepEqual(checkShape('predict', { birth, years_ahead: 5, past_years: 15 }), []);
  assert.ok(checkShape('predict', { birth, years_ahead: 11 }).some((e) => e.includes('years_ahead')));
  assert.ok(checkShape('predict', { birth, past_years: -1 }).some((e) => e.includes('past_years')));
  assert.ok(checkShape('predict', { birth, years_ahead: 2.5 }).some((e) => e.includes('years_ahead')));
  const r = await route('POST', '/api/predict', JSON.stringify({ birth, years_ahead: 3 }), deps);
  assert.equal(calls.at(-1)[0], 'predict');
});
