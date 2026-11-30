import { pn, useLang } from './i18n.jsx'
import { SIGNS, tr } from './labels.js'

// Shared helpers. The UI renders API output only; no astrology is computed here.
// VITE_API_BASE is the backend's address when the frontend is hosted elsewhere (Vercel); empty means the same host.
const BASE = (import.meta.env?.VITE_API_BASE ?? '').replace(/\/$/, '')
export const api = async (path, body) => {
  const r = await fetch(`${BASE}/api/${path}`, body ? { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) } : undefined)
  const d = await r.json().catch(() => ({}))
  if (!r.ok) throw new Error(Array.isArray(d.detail) ? d.detail.map((x) => x.msg ?? x).join('; ') : d.detail ?? r.status)
  return d
}
const loc = (lang) => (lang === 'hi' ? 'hi-IN' : 'en-IN')
export const when = (iso, lang) => new Date(iso).toLocaleString(loc(lang), { dateStyle: 'medium', timeStyle: 'short' })
export const day = (iso, lang) => new Date(iso).toLocaleDateString(loc(lang), { dateStyle: 'medium' })
export const month = (iso, lang) => new Date(iso).toLocaleDateString(loc(lang), { month: 'short', year: 'numeric' })

export const PLANET_COLOR = { Sun: '#f59e0b', Moon: '#94a3b8', Mars: '#ef4444', Mercury: '#22c55e', Jupiter: '#eab308', Venus: '#ec4899', Saturn: '#3b82f6', Rahu: '#8b5cf6', Ketu: '#a16207' }
export const TONE = { promised: 'good', mixed: 'mixed', denied: 'bad', not_promised: 'none' }  // display only: verdict code -> colour

export const Chip = ({ tone = 'none', children }) => <span className={`chip ${tone}`}>{children}</span>

export function PlanetTag({ planet, children }) {
  const { P } = useT()
  return <span><span className="dot" style={{ '--pc': PLANET_COLOR[planet] }} />{children ?? P(planet)}</span>
}

export function Logo() {
  return (
    <svg viewBox="0 0 48 48" aria-hidden="true">
      <defs><linearGradient id="jvg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#ffe3a0" /><stop offset="1" stopColor="#f0a030" /></linearGradient></defs>
      <circle cx="24" cy="24" r="22" fill="rgba(255,255,255,.12)" stroke="url(#jvg)" strokeWidth="1.6" />
      <path d="M24 7l3.7 10.3L38 21l-10.3 3.7L24 35l-3.7-10.3L10 21l10.3-3.7z" fill="url(#jvg)" />
      <circle cx="35.5" cy="12" r="2.2" fill="#fff" opacity=".9" />
    </svg>
  )
}

export function useT() {
  const { lang } = useLang()
  return { lang, T: (k, v) => tr(k, lang, v), sign: (n) => SIGNS[lang][n - 1], P: (p) => pn(p, lang) }
}

export function Table({ head, rows }) {
  return (
    <div className="tblwrap">
      <table className="tbl">
        <thead><tr>{head.map((h, i) => <th key={i}>{h}</th>)}</tr></thead>
        <tbody>{rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j}>{c}</td>)}</tr>)}</tbody>
      </table>
    </div>
  )
}
