import { test } from 'node:test';
import assert from 'node:assert/strict';
import { clientIp, corsHeaders } from './http.js';

test('cors: only listed origins are allowed, trailing slashes ignored', () => {
  const allowed = 'https://app.vercel.app/, https://jyotish.example.com';
  assert.equal(corsHeaders('https://app.vercel.app', allowed)['access-control-allow-origin'], 'https://app.vercel.app');
  assert.equal(corsHeaders('https://jyotish.example.com', allowed)['access-control-allow-origin'], 'https://jyotish.example.com');
  assert.deepEqual(corsHeaders('https://evil.example', allowed), {});
  assert.deepEqual(corsHeaders(undefined, allowed), {});
  assert.deepEqual(corsHeaders('https://app.vercel.app', undefined), {});  // not configured: same-origin only
  assert.equal(corsHeaders('https://anything.example', '*')['access-control-allow-origin'], '*');
  assert.equal(corsHeaders('https://app.vercel.app', allowed).vary, 'origin');
});

test('client address: proxy header only when trusted', () => {
  const req = { headers: { 'x-forwarded-for': '203.0.113.7, 10.0.0.2' }, socket: { remoteAddress: '10.0.0.2' } };
  assert.equal(clientIp(req, true), '203.0.113.7');
  assert.equal(clientIp(req, false), '10.0.0.2');
  assert.equal(clientIp({ headers: {}, socket: { remoteAddress: '10.0.0.2' } }, true), '10.0.0.2');
  assert.equal(clientIp({ headers: {}, socket: {} }, false), 'unknown');
});
