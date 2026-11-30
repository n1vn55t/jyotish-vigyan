import { useState } from 'react'
import { Chat } from './Chat.jsx'
import { Chip, PlanetTag, TONE, api, day, month, useT, when, PLANET_COLOR } from './ui.jsx'

// The Prediction view: one tile per area of life, tap a tile for when, the past check and what to do.
// Renders /predict output only; the status words are translations of the API's verdict codes.
const ICON = { marriage: '💍', job: '💼', wealth: '💰', child_birth: '👶', property_purchase: '🏡', foreign_travel: '✈️',
  higher_education: '🎓', basic_education: '📚', litigation_success: '⚖️', good_health: '🩺' }
const ORDER = ['marriage', 'job', 'wealth', 'child_birth', 'property_purchase', 'foreign_travel', 'higher_education', 'basic_education', 'litigation_success', 'good_health']
const DO = ['act', 'donate']

// Display only: join periods that run back to back (Rahu runs through many bhuktis) into one range.
const merged = (pers) => {
  const out = []
  pers.map((p) => [new Date(p.antardasha.from).getTime(), new Date(p.antardasha.to).getTime()]).sort((a, b) => a[0] - b[0])
    .forEach(([a, b]) => (out.length && a <= out[out.length - 1][1] + 1000 ? (out[out.length - 1][1] = Math.max(out[out.length - 1][1], b)) : out.push([a, b])))
  return out.map(([a, b]) => [new Date(a).toISOString(), new Date(b).toISOString()])
}

export function Remedy({ pl }) {
  const { T, P, lang } = useT()
  const line = (r, i) => (
    <li key={i}>{r[lang]}{' '}
      <span className="chip none">{T(`when_${r.when}`)}{r.days ? ` · ${T('days_n', { n: r.days })}` : ''}</span></li>
  )
  const todo = pl.remedies.filter((r) => DO.includes(r.kind))
  const keep = pl.remedies.filter((r) => !DO.includes(r.kind))
  return (
    <div className="remedy" style={{ '--pc': PLANET_COLOR[pl.planet] }}>
      <b><PlanetTag planet={pl.planet} /> <span className="sub">{T('remedy_in_house', { house: pl.house, nature: T(`nature_${pl.nature}`) })}</span></b>
      {pl.source_conflict && <p className="warn">{T('source_conflict')}</p>}
      {todo.length > 0 && <><div className="lab">{T('remedy_todo')}</div><ul>{todo.map(line)}</ul></>}
      {keep.length > 0 && <><div className="lab">{T('remedy_keep')}</div><ul className="keep">{keep.map(line)}</ul></>}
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
        <Win key={i} sub={<><PlanetTag planet={w.dasha} /> › <PlanetTag planet={w.bhukti} /> › <PlanetTag planet={w.antara} /></>}>
          {day(w.from, lang)} – {day(w.to, lang)} <Chip tone="good">{T(`narrow_${w.narrowed_to}`)}</Chip>
          {w.moon_transits.slice(0, 2).map((m, j) => <div key={j} className="sub" style={{ fontWeight: 400 }}>⏱ {T('strong_days', { from: when(m.from, lang), to: when(m.to, lang) })}</div>)}
        </Win>
      ))}
      {st.state === 'done' && st.out.windows.length === 0 && <p>{T('no_window')}</p>}
    </div>
  )
}

// Practices for an area: the planet that decides it in KP, the planets that support it and the ones that work against it.
export function Guidance({ ev, r }) {
  const { T, P, lang } = useT()
  const e = r.events[ev]
  const g = e.guide
  const upcoming = [r.present, ...r.future]
  const when = (p) => merged(upcoming.filter((per) => per.matters.some((m) => m.event === ev && m.negated_by.includes(p))))
    .map(([a, b]) => `${month(a, lang)} – ${month(b, lang)}`).join(', ')
  // one card per planet; a planet that is both decider and obstacle shows once under the strongest role
  const roles = []
  const add = (p, role) => { if (!roles.some((x) => x.p === p)) roles.push({ p, role }) }
  add(g.decider, 'decider'); g.obstructing.forEach((p) => add(p, 'obstruct')); g.supporting.forEach((p) => add(p, 'support'))
  return (
    <div>
      <p className="note">{T(`guide_head_${e.promise}`)}</p>
      {roles.map(({ p, role }) => (
        <div key={p}>
          <p className="sub" style={{ marginBottom: 0 }}>
            <Chip tone={role === 'obstruct' ? 'mixed' : role === 'support' ? 'good' : 'gold'}>
              {role === 'obstruct' ? T('role_obstruct', { when: when(p) }) : T(`role_${role}`)}
            </Chip>
          </p>
          <Remedy pl={r.lal_kitab.placements[p]} />
        </div>
      ))}
      <p className="sub">{T('one_at_a_time')}</p>
      <p className="sub">{T('guide_basis')}</p>
    </div>
  )
}

const Step = ({ n, title, children }) => (
  <section className="step"><h3><i>{n}</i>{title}</h3>{children}</section>
)

const Win = ({ children, sub }) => <div className="win"><div className="when">{children}</div>{sub && <div className="sub">{sub}</div>}</div>

export function Detail({ ev, r, request }) {
  const { T, P, lang } = useT()
  const e = r.events[ev]
  const t = e.timing
  const upcoming = [r.present, ...r.future]
  const past = [...r.past].filter((p) => p.matters.some((m) => m.event === ev && m.activates)).reverse().slice(0, 6)
  return (
    <div className={`card detail a-${ev}`}>
      <div className="detail-head">
        <span className="badge" aria-hidden="true">{ICON[ev]}</span>
        <h2>{T(ev)}</h2>
        <Chip tone={TONE[e.promise]}>{T(`status_${e.promise}`)}</Chip>
      </div>

      <Step n="1" title={T('step_says')}>
        <p className="cap" style={{ marginBottom: 0 }}>{T(`plain_${e.promise}`)}</p>
        {e.agreement === 'differ' && <p className="warn">{T('methods_differ_note')}</p>}
        {e.provisional && <p className="warn">{T('provisional_event')}</p>}
      </Step>

      <Step n="2" title={T('step_when')}>
        {!t && <p className="note">{T(e.timing_reason === 'not_promised' ? 'no_date_denied' : e.timing_reason)}</p>}
        {t && t.windows.length === 0 && <p className="note">{t.reason ? T(t.reason) : T('no_window_years', { n: r.years_ahead })} {T('rp_hint')}</p>}
        {t && t.windows.slice(0, 3).map((w, i) => (
          <Win key={i} sub={<><PlanetTag planet={w.dasha} /> › <PlanetTag planet={w.bhukti} /> › <PlanetTag planet={w.antara} /></>}>
            {day(w.from, lang)} – {day(w.to, lang)}
          </Win>
        ))}
        {t && t.windows.length > 0 && <Fine ev={ev} request={request} />}
        <p className="sub" style={{ marginTop: 12, marginBottom: 0 }}>{T('narrow_note')}</p>
      </Step>

      <Step n="3" title={T('step_past')}>
        <p className="sub">{T('pred_past_hint')}</p>
        {past.length === 0 && <p className="note">{T('pred_none')}</p>}
        {past.map((per) => {
          const w = per.antara_windows.filter((x) => x.events.includes(ev))
          return (
            <Win key={per.antardasha.from}
              sub={<><PlanetTag planet={per.mahadasha.lord} /> › <PlanetTag planet={per.antardasha.lord} />
                {w.length > 0 && <> · {[...new Set(w.map((x) => month(x.from, lang)))].slice(0, 4).join(', ')}</>}</>}>
              {month(per.antardasha.from, lang)} – {month(per.antardasha.to, lang)}
            </Win>
          )
        })}
      </Step>

      <Step n="4" title={T(`step_do_${e.promise}`)}>
        <Guidance ev={ev} r={r} />
      </Step>
    </div>
  )
}

const pct = (from, to, now) => Math.max(0, Math.min(100, ((now - new Date(from)) / (new Date(to) - new Date(from))) * 100))

function Now({ r }) {
  const { T, P, lang } = useT()
  const p = r.present
  const now = new Date(r.now)
  const rows = [['level_mahadasha', p.mahadasha], ['level_antardasha', p.antardasha], ['level_pratyantar', p.pratyantar]]
  return (
    <div className="card now">
      <div className="eyebrow">{T('right_now')}</div>
      <p className="big">{T('hero_now', { md: P(p.mahadasha.lord), ad: P(p.antardasha.lord), until: day(p.antardasha.to, lang) })}</p>
      {rows.map(([k, x]) => (
        <div className="lvl" key={k}>
          <div className="lvl-top"><span><PlanetTag planet={x.lord} /> · {T(k)}</span><span>{T('until_date', { date: day(x.to, lang) })}</span></div>
          <div className="bar"><i style={{ width: `${pct(x.from, x.to, now)}%` }} /></div>
        </div>
      ))}
      <p className="tip">{T('hero_hint')}</p>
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
      <Now r={r} />

      <h2 className="sect">{T('pick_area')}</h2>
      <div className="grid">
        {events.map((ev) => {
          const e = r.events[ev]
          const w = e.timing?.windows?.[0]
          return (
            <button key={ev} type="button" className={`tile a-${ev}`} aria-pressed={sel === ev} onClick={() => setSel(sel === ev ? null : ev)}>
              <span className="badge" aria-hidden="true">{ICON[ev]}</span>
              <b>{T(ev)}</b>
              <Chip tone={TONE[e.promise]}>{T(`status_${e.promise}`)}</Chip>
              <span className="sub">
                {w ? T('likely_short', { from: month(w.from, lang), to: month(w.to, lang) })
                  : e.promise === 'denied' || e.promise === 'not_promised' ? T('no_date_short') : T('no_window_short')}
              </span>
              {active.has(ev) && <span className="live">{T('active_now')}</span>}
              {e.provisional && <span className="tag">{T('single_source_tag')}</span>}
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
