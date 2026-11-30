// M17b gateway routes (docs/02): shape checks, city search, proxy to the Python compute service.
// Node never computes an astrological value and never replaces a Python error with its own result.
import { DatabaseSync } from 'node:sqlite';

const COMPUTE = new Set(['chart', 'kp', 'lal-kitab', 'timing', 'ask', 'predict']);
const DATE = /^\d{4}-\d{2}-\d{2}$/;
const TIME = /^\d{2}:\d{2}(:\d{2})?$/;

export function checkShape(endpoint, body) {
  const errs = [];
  const b = body?.birth;
  if (!b || typeof b !== 'object') errs.push('birth is required');
  else {
    if (!DATE.test(b.date ?? '')) errs.push('birth.date must be YYYY-MM-DD');
    if (!TIME.test(b.time ?? '')) errs.push('birth.time must be HH:MM or HH:MM:SS');
    if (typeof b.tz !== 'string' || !b.tz) errs.push('birth.tz must be an IANA zone name');
    if (typeof b.lat !== 'number' || b.lat < -90 || b.lat > 90) errs.push('birth.lat must be -90..90');
    if (typeof b.lon !== 'number' || b.lon < -180 || b.lon > 180) errs.push('birth.lon must be -180..180');
  }
  if (body?.name !== undefined && (typeof body.name !== 'string' || body.name.length > 80)) errs.push('name must be text up to 80 characters');
  if (endpoint === 'ask') {
    if (typeof body?.question !== 'string' || !body.question.trim() || body.question.length > 500) errs.push('question is required (up to 500 characters)');
    if (body?.lang !== undefined && !['hi', 'en'].includes(body.lang)) errs.push("lang must be 'hi' or 'en'");
    const c = body?.context_topics;  // shape only; the compute service checks the topic names
    if (c !== undefined && (!Array.isArray(c) || c.length > 8 || c.some((t) => typeof t !== 'string' || !/^[a-z_]{1,20}$/.test(t))))
      errs.push('context_topics must be up to 8 topic names');
  }
  if (endpoint === 'predict') {
    for (const [k, max] of [['years_ahead', 10], ['past_years', 40]])
      if (body?.[k] !== undefined && (!Number.isInteger(body[k]) || body[k] < 0 || body[k] > max)) errs.push(`${k} must be a whole number up to ${max}`);
  }
  if (endpoint === 'timing') {
    if (typeof body?.event !== 'string') errs.push('event is required');
    const p = body?.judgment_place;
    if (!p || typeof p.lat !== 'number' || typeof p.lon !== 'number' || typeof p.tz !== 'string')
      errs.push('judgment_place {lat, lon, tz} is required for timing');
  }
  return errs;
}

let db;
function cities(q, dbPath, limit = 8) {
  const key = (q ?? '').normalize('NFKC').toLowerCase().trim();
  if (key.length < 2) return [];
  db ??= new DatabaseSync(dbPath, { readOnly: true });
  const rows = db.prepare(`
    SELECT name, state, district, country, latitude, longitude, timezone_name
    FROM places
    WHERE instr(name_key, ?1) > 0 OR instr(ascii_key, ?1) > 0 OR instr(aliases_key, ?1) > 0
       OR instr(state_key, ?1) > 0 OR instr(district_key, ?1) > 0 OR instr(country_key, ?1) > 0
    ORDER BY CASE WHEN name_key = ?1 OR ascii_key = ?1 THEN 0
                  WHEN name_key LIKE ?2 OR ascii_key LIKE ?2 THEN 1 ELSE 2 END,
             population DESC, name
    LIMIT ?3`).all(key, `${key}%`, limit);
  return rows.map((r) => ({
    display_name: [...new Set([r.name, r.district, r.state, r.country].filter(Boolean))].join(', '),
    lat: r.latitude, lon: r.longitude, tz: r.timezone_name,
  }));
}

const json = (status, body) => ({ status, headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });

// route(method, url, bodyText, deps) -> {status, headers, body}. deps.forward(endpoint, bodyText) calls Python.
export async function route(method, url, bodyText, deps) {
  const u = new URL(url, 'http://gateway');
  if (method === 'GET' && u.pathname === '/api/health') return json(200, { ok: true });
  if (method === 'GET' && u.pathname === '/api/cities') return json(200, cities(u.searchParams.get('q'), deps.cityDb));
  const m = u.pathname.match(/^\/api\/([a-z-]+)$/);
  if (m && COMPUTE.has(m[1])) {
    if (method !== 'POST') return json(405, { detail: 'POST only' });
    let body;
    try { body = JSON.parse(bodyText || ''); } catch { return json(400, { detail: 'body must be JSON' }); }
    const errs = checkShape(m[1], body);
    if (errs.length) return json(422, { detail: errs });
    try {
      const r = await deps.forward(m[1], JSON.stringify(body));
      return { status: r.status, headers: { 'content-type': 'application/json' }, body: r.body };
    } catch (e) {
      return json(503, { detail: 'compute service unavailable' });
    }
  }
  return null; // not an API route: caller serves static files
}
