// M17b gateway: the only public entry point. Serves the React build and /api/*; Python stays internal.
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, join, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';
import { route } from './routes.js';

const here = fileURLToPath(new URL('.', import.meta.url));
const PORT = Number(process.env.PORT ?? 3000);
const COMPUTE_URL = process.env.COMPUTE_URL ?? 'http://127.0.0.1:8001';
const CITY_DB = process.env.CITY_DB ?? join(here, '..', 'backend', 'data', 'geonames.sqlite3');
const STATIC = process.env.STATIC_DIR ?? join(here, '..', 'web', 'dist');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png' };

// ponytail: in-memory per-IP limit, one process only; use a shared store if the gateway is scaled out.
const hits = new Map();
function limited(ip) {
  const now = Date.now(), w = hits.get(ip)?.filter((t) => now - t < 60_000) ?? [];
  w.push(now); hits.set(ip, w);
  return w.length > 60;
}

const deps = {
  cityDb: CITY_DB,
  forward: async (endpoint, body) => {
    const r = await fetch(`${COMPUTE_URL}/${endpoint}`, { method: 'POST', headers: { 'content-type': 'application/json' }, body });
    return { status: r.status, body: await r.text() };
  },
};

createServer(async (req, res) => {
  if (limited(req.socket.remoteAddress)) { res.writeHead(429).end(); return; }
  const chunks = [];
  for await (const c of req) chunks.push(c);
  const out = await route(req.method, req.url, Buffer.concat(chunks).toString(), deps);
  if (out) { res.writeHead(out.status, out.headers).end(out.body); return; }
  const path = normalize(new URL(req.url, 'http://x').pathname).replace(/^(\.\.[/\\])+/, '');
  for (const f of [join(STATIC, path), join(STATIC, 'index.html')]) {
    try {
      const data = await readFile(f);
      res.writeHead(200, { 'content-type': TYPES[extname(f)] ?? 'application/octet-stream' }).end(data);
      return;
    } catch { /* try the SPA fallback */ }
  }
  res.writeHead(404).end();
}).listen(PORT, () => console.log(`gateway on :${PORT} -> ${COMPUTE_URL}`));
