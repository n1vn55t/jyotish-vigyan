// Deployment helpers for the gateway (docs/13): cross-origin access for a separately hosted frontend, and the client
// address behind a proxy. Pure functions so they can be tested without opening a port.

/** CORS headers for `origin` when it is in the comma-separated `allowed` list ('*' allows any). Empty when not allowed. */
export function corsHeaders(origin, allowed) {
  if (!allowed || !origin) return {};
  const list = allowed.split(',').map((s) => s.trim().replace(/\/$/, '')).filter(Boolean);
  const any = list.includes('*');
  if (!any && !list.includes(origin)) return {};
  return {
    'access-control-allow-origin': any ? '*' : origin,
    'access-control-allow-methods': 'GET,POST,OPTIONS',
    'access-control-allow-headers': 'content-type',
    'access-control-max-age': '86400',
    vary: 'origin',
  };
}

/** The caller's address. Behind a proxy (TRUST_PROXY=1) the socket address is the proxy's, so use X-Forwarded-For. */
export function clientIp(req, trustProxy) {
  // ponytail: the first X-Forwarded-For entry can be set by the caller; a stricter limiter needs the proxy's guarantee.
  const xff = trustProxy ? req.headers['x-forwarded-for'] : undefined;
  return (xff ? String(xff).split(',')[0].trim() : req.socket.remoteAddress) || 'unknown';
}
