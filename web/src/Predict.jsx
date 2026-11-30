import { useState } from 'react'
import { Chat } from './Chat.jsx'
import { api, day, month, useT, when } from './ui.jsx'

// The Prediction view: one tile per area of life, tap a tile for when, the past check and what to do.
// Renders /predict output only; the status words are translations of the API's verdict codes.
const ICON = { marriage: '💍', job: '💼', wealth: '💰', child_birth: '👶', property_purchase: '🏡', foreign_travel: '✈️',
  higher_education: '🎓', basic_education: '📚', litigation_success: '⚖️', good_health: '🩺' }
const ORDER = ['marriage', 'job', 'wealth', 'child_birth', 'property_purchase', 'foreign_travel', 'higher_education', 'basic_education', 'litigation_success', 'good_health']
const TONE = { promised: 'good', mixed: 'mixed', denied: 'bad', not_promised: 'none' }
const DO = ['act', 'donate']

// Display only: join periods that run back to back (Rahu runs through many bhuktis) into one range.
const merged = (pers) => {
  const out = []
  pers.map((p) => [new Date(p.antardasha.from).getTime(), new Date(p.antardasha.to).getTime()]).sort((a, b) => a[0] - b[0])
    .forEach(([a, b]) => (out.length && a <= out[out.length - 1][1] + 1000 ? (out[out.length - 1][1] = Math.max(out[out.length - 1][1], b)) : out.push([a, b])))
  return out.map(([a, b]) => [new Date(a).toISOString(), new Date(b).toISOString()])
}
const Chip = ({ tone, children }) => <span className={`chip ${tone}`}>{children}</span>

function Remedy({ pl }) {
  const { T, P, lang } = useT()
  const line = (r, i) => (
    <li key={i}>{r[lang]}{' '}
      <span className="chip none">{T(`when_${r.when}`)}{r.days ? ` · ${T('days_n', { n: r.days })}` : ''}</span></li>
  )
  const todo = pl.remedies.filter((r) => DO.includes(r.kind))
  const keep = pl.remedies.filter((r) => !DO.includes(r.kind))
  return (
    <div className="remedy">
      <b>{T('lk_remedy_for', { planet: P(pl.planet), house: pl.house, nature: T(`nature_${pl.nature}`) })}</b>
      {pl.source_conflict && <p className="warn">{T('source_conflict')}</p>}
      {todo.length > 0 && <><div className="sub">{T('remedy_todo')}</div><ul>{todo.map(line)}</ul></>}
      {keep.length > 0 && <><div className="sub">{T('remedy_keep')}</div><ul>{keep.map(line)}</ul></>}
    </div>
  )
}

function Fine({ ev, request }) {
  const { T, P, lang } = useT()
  const [st, setSt] = useState({ state: 'idle' })
  const run = async () => {
    setSt({ state: 'busy' })
    try { setSt({ state: 'done', out: (await api('timing', { ...request, event: ev, window_days: 1095 })).result }) } catch (e) { setSt({ state: 'err', msg: e.message }) }
  }
  if (!request.judgment_place) return <p className="sub">{T('need_place')}</p>
  return (
    <div style={{ marginTop: 10 }}>
      {st.state !== 'done' && <button type="button" className="btn" onClick={run} disabled={st.state === 'busy'}>{st.state === 'busy' ? T('working') : T('narrow_btn')}</button>}
      {st.state === 'err' && <p className="warn">{T('error')}: {st.msg}</p>}
      {st.state === 'done' && st.out.windows.map((w, i) => (
        <div key={i} className="win">
          <b>{day(w.from, lang)} – {day(w.to, lang)}</b> <span className="sub">({T('dasha_line', { d: P(w.dasha), b: P(w.bhukti), a: P(w.antara) })})</span>
          <div><Chip tone="good">{T(`narrow_${w.narrowed_to}`)}</Chip></div>
          {w.moon_transits.slice(0, 2).map((m, j) => <div key={j} className="sub">{T('strong_days', { from: when(m.from, lang), to: when(m.to, lang) })}</div>)}
        </div>
      ))}
      {st.state === 'done' && st.out.windows.length === 0 && <p>{T('no_window')}</p>}
    </div>
  )
}

export function Detail({ ev, r, request }) {
  const { T, P, lang } = useT()
  const e = r.events[ev]
  const t = e.timing
  const upcoming = [r.present, ...r.future]
  const past = [...r.past].filter((p) => p.matters.some((m) => m.event === ev && m.activates)).reverse().slice(0, 6)
  // planets whose period works against this area, with when they run (remedies follow these planets)
  const blockers = {}
  upcoming.forEach((per) => per.matters.filter((m) => m.event === ev).forEach((m) => m.negated_by.forEach((p) => {
    (blockers[p] ??= []).push(per)
  })))
  const planets = Object.keys(blockers)
  return (
    <div className="card detail">
      <h2 style={{ marginTop: 0 }}>{ICON[ev]} {T(ev)}</h2>

      <h3>1 · {T('step_says')}</h3>
      <p><Chip tone={TONE[e.promise]}>{T(`status_${e.promise}`)}</Chip> {T(`plain_${e.promise}`)}</p>
      {e.agreement === 'differ' && <p className="warn">{T('methods_differ_note')}</p>}
      {e.provisional && <p className="warn">{T('provisional_event')}</p>}

      <h3>2 · {T('step_when')}</h3>
      {!t && <p className="sub">{T(e.timing_reason === 'not_promised' ? 'no_date_not_promised' : e.timing_reason)}</p>}
      {t && t.windows.length === 0 && <p>{T(t.reason ?? 'no_window')}</p>}
      {t && t.windows.slice(0, 3).map((w, i) => (
        <div key={i} className="win">
          <b>{day(w.from, lang)} – {day(w.to, lang)}</b> <span className="sub">({T('dasha_line', { d: P(w.dasha), b: P(w.bhukti), a: P(w.antara) })})</span>
        </div>
      ))}
      {t && t.windows.length > 0 && <Fine ev={ev} request={request} />}
      <p className="sub">{T('narrow_note')}</p>

      <h3>3 · {T('step_past')}</h3>
      <p className="sub">{T('pred_past_hint')}</p>
      {past.length === 0 && <p>{T('pred_none')}</p>}
      {past.map((per) => {
        const w = per.antara_windows.filter((x) => x.events.includes(ev))
        return (
          <div key={per.antardasha.from} className="win">
            <b>{month(per.antardasha.from, lang)} – {month(per.antardasha.to, lang)}</b>{' '}
            <span className="sub">({T('pair_line', { d: P(per.mahadasha.lord), b: P(per.antardasha.lord) })})</span>
            {w.length > 0 && <div className="sub">{T('likely_months', { event: T(ev) })}: {[...new Set(w.map((x) => month(x.from, lang)))].slice(0, 4).join(', ')}</div>}
          </div>
        )
      })}

      <h3>4 · {T('step_do')}</h3>
      {planets.length === 0 && <p>{T('no_obstacle')}</p>}
      {planets.map((p) => (
        <div key={p}>
          <p className="sub" style={{ marginBottom: 0 }}>{T('remedy_because', { planet: P(p), when: merged(blockers[p]).map(([a, b]) => `${month(a, lang)} – ${month(b, lang)}`).join(', ') })}</p>
          <Remedy pl={r.lal_kitab.placements[p]} />
        </div>
      ))}
      {planets.length > 0 && <p className="sub">{T('one_at_a_time')}</p>}
    </div>
  )
}

export function Prediction({ pred, request, name, initialSel = null }) {
  const { T, P, lang } = useT()
  const r = pred.result
  const [sel, setSel] = useState(initialSel)
  const now = r.present
  const t0 = new Date(r.now).getTime()
  const active = new Set(now.antara_windows.filter((w) => new Date(w.from).getTime() <= t0 && t0 < new Date(w.to).getTime()).flatMap((w) => w.events))
  const events = ORDER.filter((ev) => r.events[ev])
  return (
    <>
      <div className="card hero">
        <div className="sub">{T('right_now')}</div>
        <p className="big">{T('hero_now', { md: P(now.mahadasha.lord), ad: P(now.antardasha.lord), until: day(now.antardasha.to, lang) })}</p>
        <p className="sub" style={{ marginBottom: 0 }}>{T('hero_hint')}</p>
      </div>

      <h2 className="sect">{T('pick_area')}</h2>
      <div className="grid">
        {events.map((ev) => {
          const e = r.events[ev]
          const w = e.timing?.windows?.[0]
          return (
            <button key={ev} type="button" className="tile" aria-pressed={sel === ev} onClick={() => setSel(sel === ev ? null : ev)}>
              <span className="ico" aria-hidden="true">{ICON[ev]}</span>
              <b>{T(ev)}</b>
              <Chip tone={TONE[e.promise]}>{T(`status_${e.promise}`)}</Chip>
              <span className="sub">
                {w ? T('likely_short', { from: month(w.from, lang), to: month(w.to, lang) })
                  : e.promise === 'denied' || e.promise === 'not_promised' ? T('no_date_short') : T('no_window_short')}
              </span>
              {active.has(ev) && <span className="sub" style={{ color: '#166534' }}>● {T('active_now')}</span>}
              {e.provisional && <span className="sub" style={{ color: '#92400e' }}>{T('single_source_tag')}</span>}
            </button>
          )
        })}
      </div>
      {sel && <Detail key={sel} ev={sel} r={r} request={request} />}

      <h2 className="sect">{T('ask_title')}</h2>
      <Chat request={request} name={name} />

      <details className="card more">
        <summary><b>{T('lk_years_title')}</b></summary>
        <ul>
          {r.lal_kitab.special_years.map((x) => (
            <li key={x.planet}>{T('lk_year_line', { planet: P(x.planet), house: x.house, nature: T(`nature_${x.nature}`), age: x.age, from: day(x.from, lang), to: day(x.to, lang) })}</li>
          ))}
          {r.lal_kitab.age_cautions.map((x, i) => (
            <li key={i}>{T('lk_caution_line', { planet: P(x.planet), house: x.house, text: x[lang], from: day(x.from, lang), to: day(x.to, lang) })}</li>
          ))}
        </ul>
      </details>
    </>
  )
}
