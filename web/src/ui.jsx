import { pn, useLang } from './i18n.jsx'
import { SIGNS, tr } from './labels.js'

// Shared helpers. The UI renders API output only; no astrology is computed here.
export const api = async (path, body) => {
  const r = await fetch(`/api/${path}`, body ? { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) } : undefined)
  const d = await r.json().catch(() => ({}))
  if (!r.ok) throw new Error(Array.isArray(d.detail) ? d.detail.map((x) => x.msg ?? x).join('; ') : d.detail ?? r.status)
  return d
}
const loc = (lang) => (lang === 'hi' ? 'hi-IN' : 'en-IN')
export const when = (iso, lang) => new Date(iso).toLocaleString(loc(lang), { dateStyle: 'medium', timeStyle: 'short' })
export const day = (iso, lang) => new Date(iso).toLocaleDateString(loc(lang), { dateStyle: 'medium' })
export const month = (iso, lang) => new Date(iso).toLocaleDateString(loc(lang), { month: 'short', year: 'numeric' })
export const card = { background: '#fff', border: '1px solid #e7e2d6', borderRadius: 16, padding: 18, marginBottom: 16, boxShadow: '0 1px 2px rgba(36,35,35,.04)' }
export const th = { textAlign: 'left', padding: '6px 8px', borderBottom: '1px solid #e7e2d6', fontSize: 13, color: '#57534e' }
export const td = { padding: '6px 8px', borderBottom: '1px solid #f1ede4', fontSize: 14 }

export function useT() {
  const { lang } = useLang()
  return { lang, T: (k, v) => tr(k, lang, v), sign: (n) => SIGNS[lang][n - 1], P: (p) => pn(p, lang) }
}

export function Table({ head, rows }) {
  return (
    <div style={{ overflowX: 'auto' }}>
      <table style={{ borderCollapse: 'collapse', width: '100%' }}>
        <thead><tr>{head.map((h) => <th key={h} style={th}>{h}</th>)}</tr></thead>
        <tbody>{rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j} style={td}>{c}</td>)}</tr>)}</tbody>
      </table>
    </div>
  )
}
