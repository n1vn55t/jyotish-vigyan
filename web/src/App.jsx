import { useEffect, useState } from 'react'
import NorthChart from './NorthChart.jsx'
import { LanguageToggle, pn, useLang } from './i18n.jsx'
import { SIGNS, tr } from './labels.js'

// M18: renders API output only. No astrology is computed here.
const api = async (path, body) => {
  const r = await fetch(`/api/${path}`, body ? { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) } : undefined)
  const d = await r.json().catch(() => ({}))
  if (!r.ok) throw new Error(Array.isArray(d.detail) ? d.detail.map((x) => x.msg ?? x).join('; ') : d.detail ?? r.status)
  return d
}
const dms = (x) => { const d = x % 30, m = (d % 1) * 60; return `${Math.floor(d)}° ${String(Math.floor(m)).padStart(2, '0')}′ ${String(Math.floor((m % 1) * 60)).padStart(2, '0')}″` }
const when = (iso, lang) => new Date(iso).toLocaleString(lang === 'hi' ? 'hi-IN' : 'en-IN', { dateStyle: 'medium', timeStyle: 'short' })
const day = (iso, lang) => new Date(iso).toLocaleDateString(lang === 'hi' ? 'hi-IN' : 'en-IN', { dateStyle: 'medium' })
const card = { background: '#fff', border: '1px solid #e7e2d6', borderRadius: 12, padding: 16, marginBottom: 16 }
const th = { textAlign: 'left', padding: '6px 8px', borderBottom: '1px solid #e7e2d6', fontSize: 13, color: '#57534e' }
const td = { padding: '6px 8px', borderBottom: '1px solid #f1ede4', fontSize: 14 }

function useT() {
  const { lang } = useLang()
  return { lang, T: (k, v) => tr(k, lang, v), sign: (n) => SIGNS[lang][n - 1], P: (p) => pn(p, lang) }
}

function Table({ head, rows }) {
  return (
    <div style={{ overflowX: 'auto' }}>
      <table style={{ borderCollapse: 'collapse', width: '100%' }}>
        <thead><tr>{head.map((h) => <th key={h} style={th}>{h}</th>)}</tr></thead>
        <tbody>{rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j} style={td}>{c}</td>)}</tr>)}</tbody>
      </table>
    </div>
  )
}

function CitySearch({ label, onPick, extra }) {
  const { T } = useT()
  const [q, setQ] = useState('')
  const [rows, setRows] = useState([])
  const [picked, setPicked] = useState('')
  useEffect(() => {
    if (q.trim().length < 2 || q === picked) { setRows([]); return }
    const id = setTimeout(() => api(`cities?q=${encodeURIComponent(q)}`).then(setRows).catch(() => setRows([])), 250)
    return () => clearTimeout(id)
  }, [q, picked])
  return (
    <label style={{ display: 'block', position: 'relative' }}>
      <span style={{ fontSize: 13, color: '#57534e' }}>{label}</span>
      <div style={{ display: 'flex', gap: 8 }}>
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={T('search')} style={{ flex: 1 }} />
        {extra}
      </div>
      {rows.length > 0 && (
        <ul style={{ position: 'absolute', zIndex: 5, left: 0, right: 0, background: '#fff', border: '1px solid #e7e2d6', borderRadius: 8, listStyle: 'none', margin: 0, padding: 4 }}>
          {rows.map((r) => (
            <li key={`${r.lat},${r.lon}`}>
              <button type="button" style={{ width: '100%', textAlign: 'left', background: 'none', border: 0, padding: 8, cursor: 'pointer' }}
                onClick={() => { setPicked(r.display_name); setQ(r.display_name); setRows([]); onPick({ lat: r.lat, lon: r.lon, tz: r.tz, name: r.display_name }) }}>
                {r.display_name} <small style={{ color: '#78716c' }}>{r.tz}</small>
              </button>
            </li>
          ))}
        </ul>
      )}
    </label>
  )
}

function PlaceFields({ place, set }) {
  const { T } = useT()
  const f = (k, type = 'number') => (
    <label style={{ flex: 1 }}>
      <span style={{ fontSize: 12, color: '#78716c' }}>{T(k)}</span>
      <input type={type} step="any" value={place[k] ?? ''} onChange={(e) => set({ ...place, [k]: type === 'number' ? Number(e.target.value) : e.target.value })} style={{ width: '100%' }} />
    </label>
  )
  return <div style={{ display: 'flex', gap: 8, marginTop: 6 }}>{f('lat')}{f('lon')}{f('tz', 'text')}</div>
}

const SAVED = 'jv.birth'
const readSaved = () => { try { return JSON.parse(localStorage.getItem(SAVED)) ?? {} } catch { return {} } }

function BirthForm({ onSubmit, busy }) {
  const { T } = useT()
  const [saved] = useState(readSaved)  // kept only in this browser, never sent anywhere (docs/11 G24)
  const [hasSaved, setHasSaved] = useState(Boolean(saved.date))
  const [name, setName] = useState(saved.name ?? '')
  const [date, setDate] = useState(saved.date ?? '')
  const [time, setTime] = useState(saved.time ?? '')
  const [birth, setBirth] = useState(saved.birth ?? {})
  const [here, setHere] = useState(saved.here ?? {})
  const locate = () => navigator.geolocation?.getCurrentPosition((p) =>
    setHere({ lat: +p.coords.latitude.toFixed(4), lon: +p.coords.longitude.toFixed(4), tz: Intl.DateTimeFormat().resolvedOptions().timeZone }))
  const ready = date && time && birth.tz && Number.isFinite(birth.lat) && Number.isFinite(birth.lon)
  return (
    <form style={card} onSubmit={(e) => {
      e.preventDefault()
      try { localStorage.setItem(SAVED, JSON.stringify({ name, date, time, birth, here })); setHasSaved(true) } catch { /* storage blocked: fine */ }
      onSubmit({ date, time: time.length === 5 ? `${time}:00` : time, ...birth }, here, name.trim())
    }}>
      <h2 style={{ marginTop: 0 }}>{T('birth')}</h2>
      <label style={{ display: 'block', marginBottom: 12 }}>{T('name')}<br />
        <input value={name} maxLength={80} onChange={(e) => setName(e.target.value)} style={{ width: '100%' }} />
      </label>
      <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
        <label>{T('date')}<br /><input type="date" required value={date} onChange={(e) => setDate(e.target.value)} /></label>
        <label>{T('time')}<br /><input type="time" step="1" required value={time} onChange={(e) => setTime(e.target.value)} /></label>
      </div>
      <div style={{ marginTop: 12 }}>
        <CitySearch label={T('place')} onPick={(p) => setBirth({ lat: p.lat, lon: p.lon, tz: p.tz })} />
        <PlaceFields place={birth} set={setBirth} />
      </div>
      <div style={{ marginTop: 12 }}>
        <CitySearch label={T('now_place')} onPick={(p) => setHere({ lat: p.lat, lon: p.lon, tz: p.tz })}
          extra={<button type="button" onClick={locate}>{T('use_location')}</button>} />
        <PlaceFields place={here} set={setHere} />
      </div>
      <button type="submit" disabled={!ready || busy} style={{ marginTop: 16, padding: '10px 20px', fontWeight: 700 }}>
        {busy ? T('working') : T('submit')}
      </button>
      {hasSaved && (
        <button type="button" style={{ marginTop: 16, marginLeft: 8 }} onClick={() => {
          try { localStorage.removeItem(SAVED) } catch { /* ignore */ }
          setHasSaved(false); setName(''); setDate(''); setTime(''); setBirth({}); setHere({})
        }}>{T('forget_saved')}</button>
      )}
    </form>
  )
}

export function Kundli({ chart }) {
  const { T, sign, P, lang } = useT()
  const r = chart.result
  const occ = {}
  Object.entries(r.chart.grahas).forEach(([p, g]) => (occ[g.house] ??= []).push(p))
  const pan = r.panchang
  const g = r.chandra_gochar
  return (
    <>
      <div style={card}>
        <NorthChart lagnaSign={r.chart.ascendant.sign} occupants={occ} isRetro={(p) => r.chart.grahas[p].retrograde && !['Rahu', 'Ketu'].includes(p)} />
        <p style={{ textAlign: 'center' }}>{T('lagna')}: {sign(r.chart.ascendant.sign)} {dms(r.chart.ascendant.longitude)} · {r.chart.ascendant.nakshatra.name_en}</p>
      </div>
      <div style={card}>
        <Table head={[T('planet'), T('sign'), T('degree'), T('nakshatra'), T('pada'), T('house'), T('retro')]}
          rows={Object.entries(r.chart.grahas).map(([p, x]) => [P(p), sign(x.sign), dms(x.longitude), lang === 'hi' ? x.nakshatra.name_hi : x.nakshatra.name_en, x.nakshatra.pada, x.house, x.retrograde ? '✓' : ''])} />
      </div>
      <div style={card}>
        <h3>{T('panchang')}</h3>
        <Table head={['', '', T('ends')]} rows={[
          [T('tithi'), `${pan.tithi.name} (${pan.tithi.paksha})`, when(pan.tithi.ends, lang)],
          [T('nakshatra'), `${pan.nakshatra.name_en} ${pan.nakshatra.pada}`, when(pan.nakshatra.ends, lang)],
          [T('yoga'), pan.yoga.name, when(pan.yoga.ends, lang)],
          [T('karana'), pan.karana.name, when(pan.karana.ends, lang)],
          [T('vara'), P(pan.vara.lord), ''],
        ]} />
      </div>
      {r.dasha_at_query && (
        <div style={card}>
          <h3>{T('dasha_now')}</h3>
          <Table head={['', T('planet'), '', '']} rows={r.dasha_at_query.map((d) => [T(d.level), P(d.lord), day(d.start, lang), day(d.end, lang)])} />
        </div>
      )}
      {g && (
        <div style={card}>
          <h3>{T('gochar')}</h3>
          <p>{T('moon_house')} {g.moon_house} ({sign(g.moon_sign)}) · <b>{T(g.result)}</b> · {T('until')} {when(g.moon_in_sign_to, lang)}</p>
          {g.vedha?.cancelled && <p>{T('blocked_by')}: {g.vedha.blocked_by.map(P).join(', ')}</p>}
        </div>
      )}
    </>
  )
}

export function Vargas({ chart }) {
  const { T, sign } = useT()
  const v = chart.result.chart.vargas
  const [code, setCode] = useState('D9')
  const c = v[code]
  const occ = {}
  Object.entries(c.planets).forEach(([p, x]) => (occ[x.house] ??= []).push(p))
  return (
    <div style={card}>
      <select value={code} onChange={(e) => setCode(e.target.value)}>
        {Object.keys(v).map((k) => <option key={k} value={k}>{k} · {v[k].name}</option>)}
      </select>
      <NorthChart lagnaSign={c.lagna_sign} occupants={occ} />
      <p style={{ textAlign: 'center' }}>{T('lagna')}: {sign(c.lagna_sign)}</p>
    </div>
  )
}

export function KP({ kp }) {
  const { T, P, lang } = useT()
  const r = kp.result
  const rp = r.ruling_planets
  return (
    <>
      <div style={card}>
        <h3>{T('promise')}</h3>
        {Object.values(r.promise).map((p) => (
          <div key={p.event} style={{ borderTop: '1px solid #f1ede4', padding: '8px 0' }}>
            <b>{T(p.event)}: {T(p.verdict)}</b>
            <div style={{ fontSize: 13, color: '#57534e' }}>
              {T('cusp')} {p.deciding_cusp} · {T('csl')} {P(p.csl)} · {T('signifies')} {p.csl_houses.join(', ')} ·
              {' '}{T('group')} {p.group.join(', ')} ({T('matched')} {p.group_matched.join(', ') || '–'}) ·
              {' '}{T('negating')} {p.negating.join(', ')} ({T('matched')} {p.negating_matched.join(', ') || '–'})
            </div>
          </div>
        ))}
        <h3>{T('nadi')}</h3>
        {Object.values(r.nadi_promise).map((p) => (
          <div key={p.event} style={{ borderTop: '1px solid #f1ede4', padding: '8px 0' }}>
            <b>{T(p.event)}: {T(p.verdict)}</b>
            <div style={{ fontSize: 13, color: '#57534e' }}>
              {T('csl')} {P(p.csl)} · {T('star_lord')} {P(p.script.star_lord)} → {p.script.NL.join(', ')} ·
              {' '}{T('sub_lord')} {P(p.script.sub_lord)} → {p.script.SL.join(', ')}
              {p.reason && ` · ${T(p.reason)}`}
            </div>
          </div>
        ))}
        <p><b>{T('health')}:</b> {r.health_caution.caution ? T('caution_yes') : T('caution_no')}
          {r.health_caution.evidence.map((e) => ` · ${T('cusp')} ${e.cusp} ${P(e.csl)} → ${e.houses.join(', ')}`)}</p>
        <p style={{ fontSize: 12, color: '#78716c' }}>{r.events_not_served.map((e) => e.replace('_', ' ')).join(', ')}: {T('unapproved')}</p>
      </div>
      {rp && (
        <div style={card}>
          <h3>{T('rp')}</h3>
          <p>{rp.ruling_planets.map((x) => `${x.rank}. ${P(x.planet)}${x.added_by_node_rule ? ` (${x.added_by_node_rule.map((a) => T(a.code, { rp: P(a.rp) })).join(', ')})` : ''}`).join('  ')}</p>
          {rp.rejected.length > 0 && <p style={{ fontSize: 13 }}>{T('rejected')}: {rp.rejected.map((x) => `${P(x.planet)} – ${T(x.code, { lord: P(x.lord), position: T(x.position) })}`).join('; ')}</p>}
          <p style={{ fontSize: 13 }}>{T('day_lord')}: {P(rp.day_lord)} · {when(rp.moment, lang)}</p>
        </div>
      )}
      <div style={card}>
        <h3>{T('cusps')}</h3>
        <Table head={[T('cusp'), T('degree'), T('sign_lord'), T('star_lord'), T('sub_lord')]}
          rows={r.cusps.map((c) => [c.cusp, `${SIGNS[lang][c.sign - 1]} ${dms(c.longitude)}`, P(c.sign_lord), P(c.star_lord), P(c.sub_lord)])} />
      </div>
      <div style={card}>
        <Table head={[T('planet'), T('degree'), T('house'), T('star_lord'), T('sub_lord'), T('signifies')]}
          rows={Object.entries(r.planets).map(([p, x]) => [P(p), `${SIGNS[lang][x.sign - 1]} ${dms(x.longitude)}`, x.house, P(x.star_lord), P(x.sub_lord), x.houses_signified.join(', ')])} />
      </div>
    </>
  )
}

export function LalKitab({ lk }) {
  const { T, P } = useT()
  const r = lk.result
  const occ = {}
  Object.entries(r.teva.planets).forEach(([p, x]) => (occ[x.house] ??= []).push(p))
  const rel = r.relations.planets
  return (
    <>
      <div style={card}>
        <h3>{T('teva')}</h3>
        <NorthChart lagnaSign={1} occupants={occ} />
      </div>
      <div style={card}>
        <Table head={[T('planet'), T('house'), T('pakka'), T('status'), '']}
          rows={Object.entries(r.teva.planets).map(([p, x]) => [P(p), x.house, x.pakka_ghar.join(', ') + (x.in_pakka_ghar ? ' ✓' : ''), T(x.status),
            `${rel[p].sleeping ? T('sleeping') : T('awake')} – ${T(rel[p].reason, { houses: rel[p].aspected_occupied_houses.join(', ') })}`])} />
        <p>{T('sleeping_houses')}: {r.relations.sleeping_houses.join(', ') || '–'}</p>
        <p>{T('masnui')}: {r.relations.masnui.filter((m) => m.possible).map((m) => `${m.planets.map(P).join(' + ')} (${T('house')} ${m.house}) ${T('acts_as')} ${P(m.acts_as)}`).join('; ') || '–'}</p>
      </div>
      <div style={card}>
        <h3>{T('rin')}</h3>
        {r.rin.rins.length === 0 ? <p>{T('no_rin')}</p> : r.rin.rins.map((x) => (
          <p key={x.rin}><b>{x.name}</b> – {x.triggers.map((t) => `${P(t.planet)} ${T('house')} ${t.house}`).join(', ')} <small>({T('family')})</small></p>
        ))}
      </div>
      <Remedies rem={r.remedies} />
      <div style={{ ...card, background: '#fffbeb' }}>
        <p><b>{T('varshphal')}:</b> {T(r.varshphal.reason)}</p>
      </div>
    </>
  )
}

export function Remedies({ rem }) {
  const { T, P, lang } = useT()
  return (
    <div style={card}>
      <h3>{T('remedies')}</h3>
      <p style={{ fontSize: 13, color: '#92400e' }}>{T('provisional')} · {T('one_at_a_time')}</p>
      {rem.daytime ? <p>{T('daytime_today')}: {when(rem.daytime.from, lang)} – {when(rem.daytime.to, lang)}</p> : <p>{T(rem.daytime_reason)}</p>}
      {rem.personal.length > 0 && <h4>{T('personal_remedies')}</h4>}
      {rem.personal.map((x) => (
        <div key={x.rule_id}><b>{T('debilitated_in', { planet: P(x.planet), house: x.house })}</b>
          <ul>{x[lang].map((i) => <li key={i}>{i}</li>)}</ul></div>
      ))}
      {rem.family.length > 0 && <h4>{T('family_remedies')}</h4>}
      {rem.family.map((x) => <p key={x.rule_id}><b>{lang === 'hi' ? x.name_hi : x.name}:</b> {x[lang]}</p>)}
      {rem.personal.length + rem.family.length === 0 && <p>–</p>}
    </div>
  )
}

export function Chat({ request, name }) {
  const { T, lang } = useT()
  const [msgs, setMsgs] = useState([])
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [topics, setTopics] = useState([])  // last answered topics, sent back so "aur kab?" is understood
  const send = async (question) => {
    if (!question.trim() || busy) return
    setMsgs((m) => [...m, { who: 'you', summary: [question] }]); setText(''); setBusy(true)
    try {
      const d = await api('ask', { ...request, ...(name ? { name } : {}), question, lang, context_topics: topics })
      const keep = d.result.topics.filter((t) => t !== 'help')
      if (keep.length) setTopics(keep)
      setMsgs((m) => [...m, { who: 'bot', summary: d.result.answers.flatMap((a) => a.summary), details: d.result.answers.flatMap((a) => a.details) }])
    } catch (e) { setMsgs((m) => [...m, { who: 'bot', summary: [`${T('error')}: ${e.message}`] }]) }
    setBusy(false)
  }
  const chips = ['q_marriage', 'q_job', 'q_child', 'q_health', 'q_period', 'q_today', 'q_rin', 'q_remedy', 'q_kundli', 'q_panchang']
  return (
    <div style={card}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 10, minHeight: 200 }}>
        {msgs.map((m, i) => (
          <div key={i} style={{ alignSelf: m.who === 'you' ? 'flex-end' : 'flex-start', maxWidth: '85%',
            background: m.who === 'you' ? '#4f46e5' : '#f5f3ee', color: m.who === 'you' ? '#fff' : '#1c1917',
            borderRadius: 12, padding: '10px 14px' }}>
            {m.summary.map((l, j) => <p key={j} style={{ margin: '4px 0' }}>{l}</p>)}
            {m.details?.length > 0 && (
              <details style={{ marginTop: 6, fontSize: 13, color: '#57534e' }}>
                <summary>{T('details')}</summary>
                {m.details.map((l, j) => <p key={j} style={{ margin: '4px 0' }}>{l}</p>)}
              </details>
            )}
          </div>
        ))}
        {busy && <p style={{ color: '#78716c' }}>{T('working')}</p>}
      </div>
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', margin: '12px 0' }}>
        {chips.map((c) => <button key={c} type="button" onClick={() => send(T(c))} disabled={busy} style={{ borderRadius: 16, fontSize: 13 }}>{T(c)}</button>)}
      </div>
      <form onSubmit={(e) => { e.preventDefault(); send(text) }} style={{ display: 'flex', gap: 8 }}>
        <input value={text} onChange={(e) => setText(e.target.value)} placeholder={T('chat_hint')} maxLength={500} style={{ flex: 1 }} />
        <button type="submit" disabled={busy || !text.trim()}>{T('send')}</button>
      </form>
      <p style={{ fontSize: 12, color: '#78716c' }}>{T('disclaimer')}</p>
    </div>
  )
}

export function Timing({ request }) {
  const { T, P, lang } = useT()
  const [event, setEvent] = useState('marriage')
  const [days, setDays] = useState(365)
  const [out, setOut] = useState(null)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const run = async () => {
    setBusy(true); setErr(''); setOut(null)
    try { setOut((await api('timing', { ...request, event, window_days: days })).result) } catch (e) { setErr(e.message) }
    setBusy(false)
  }
  if (!request.judgment_place) return <div style={card}>{T('need_place')}</div>
  return (
    <div style={card}>
      <div style={{ display: 'flex', gap: 12, alignItems: 'end', flexWrap: 'wrap' }}>
        <label>{T('event')}<br />
          <select value={event} onChange={(e) => setEvent(e.target.value)}>
            {['marriage', 'job', 'child_birth'].map((e) => <option key={e} value={e}>{T(e)}</option>)}
          </select>
        </label>
        <label>{T('window_days')}<br /><input type="number" min="30" max="1095" value={days} onChange={(e) => setDays(Number(e.target.value))} /></label>
        <button type="button" onClick={run} disabled={busy}>{busy ? T('working') : T('run')}</button>
      </div>
      {err && <p style={{ color: '#b91c1c' }}>{T('error')}: {err}</p>}
      {out && (
        <>
          <p><b>{T(out.event)}: {T(out.promise)}</b> · {T('fruitful')}: {out.fruitful_significators.map(P).join(', ') || '–'}</p>
          {out.reason && <p>{T(out.reason === 'not_promised' ? 'no_date_not_promised' : out.reason)}</p>}
          {out.windows.length === 0 && !out.reason && <p>{T('no_windows')}</p>}
          {out.windows.map((w, i) => (
            <div key={i} style={{ borderTop: '1px solid #f1ede4', padding: '8px 0' }}>
              <b>{T('dba')}: {P(w.dasha)} – {P(w.bhukti)} – {P(w.antara)}</b> · {day(w.from, lang)} → {day(w.to, lang)} · {T('narrowed_to')}: {w.narrowed_to}
              {w.moon_transits.length > 0 && (
                <Table head={[T('moon_transits'), '', T('sign_lord'), T('star_lord'), T('sub_lord')]}
                  rows={w.moon_transits.slice(0, 5).map((m) => [when(m.from, lang), when(m.to, lang), P(m.sign_lord), P(m.star_lord), P(m.sub_lord)])} />
              )}
            </div>
          ))}
        </>
      )}
    </div>
  )
}

const DO = ['act', 'donate']

function PlacementRemedies({ pl }) {
  const { T, P, lang } = useT()
  if (!pl) return null
  const line = (r, i) => (
    <li key={i}>{r[lang]} <small style={{ color: '#78716c' }}>
      ({T(`when_${r.when}`)}{r.days ? `, ${T('days_n', { n: r.days })}` : ''})</small></li>
  )
  const todo = pl.remedies.filter((r) => DO.includes(r.kind))
  const keep = pl.remedies.filter((r) => !DO.includes(r.kind))
  return (
    <div style={{ borderTop: '1px solid #f1ede4', paddingTop: 8, marginTop: 8 }}>
      <b>{T('lk_remedy_for', { planet: P(pl.planet), house: pl.house, nature: T(`nature_${pl.nature}`) })}</b>
      {pl.source_conflict && <p style={{ color: '#b45309', margin: '4px 0' }}>{T('source_conflict')}</p>}
      {todo.length > 0 && <><div style={{ fontSize: 13, color: '#57534e' }}>{T('remedy_todo')}</div><ul style={{ margin: '4px 0' }}>{todo.map(line)}</ul></>}
      {keep.length > 0 && <><div style={{ fontSize: 13, color: '#57534e' }}>{T('remedy_keep')}</div><ul style={{ margin: '4px 0' }}>{keep.map(line)}</ul></>}
    </div>
  )
}

function Period({ per, placements, windows }) {
  const { T, P, lang } = useT()
  return (
    <div style={{ borderTop: '1px solid #f1ede4', padding: '10px 0' }}>
      <b>{T('period_line', { md: P(per.mahadasha.lord), ad: P(per.antardasha.lord), from: day(per.antardasha.from, lang), to: day(per.antardasha.to, lang) })}</b>
      {per.matters.map((m) => (
        <p key={m.event} style={{ margin: '4px 0' }}>
          {m.activates && <span style={{ color: '#166534' }}>{T('m_supports', { event: T(m.event) })}</span>}
          {m.activates && m.negated_by.length > 0 && ' · '}
          {m.negated_by.length > 0 && <span style={{ color: '#b45309' }}>{T('m_against', { event: T(m.event), planets: m.negated_by.map(P).join(', ') })}</span>}
        </p>
      ))}
      {windows && per.antara_windows.length > 0 && (
        <details style={{ fontSize: 13 }}>
          <summary>{T('likely_months', { event: [...new Set(per.antara_windows.flatMap((w) => w.events))].map(T).join(', ') })}</summary>
          <ul style={{ margin: '4px 0' }}>{per.antara_windows.map((w, i) => <li key={i}>{P(w.lord)}: {day(w.from, lang)} – {day(w.to, lang)}</li>)}</ul>
        </details>
      )}
      {per.matters.length > 0 && (
        <details style={{ fontSize: 13, color: '#57534e' }}>
          <summary>{T('why_period')}</summary>
          {[...new Set(per.matters.flatMap((m) => Object.keys(m.houses)))].map((l) => (
            <p key={l} style={{ margin: '2px 0' }}>{T('why_lord', { planet: P(l), houses: [...new Set(per.matters.flatMap((m) => m.houses[l] ?? []))].sort((x, y) => x - y).join(', ') })}</p>
          ))}
        </details>
      )}
      {per.remedy_planets?.map((p) => <PlacementRemedies key={p} pl={placements[p]} />)}
    </div>
  )
}

function EventCard({ ev, e }) {
  const { T, P, lang } = useT()
  const t = e.timing
  return (
    <div style={{ borderTop: '1px solid #f1ede4', padding: '10px 0' }}>
      <b>{T(ev)}: {T(`plain_${e.promise}`)}</b>
      {e.agreement === 'differ' && <p style={{ color: '#b45309', margin: '4px 0' }}>{T('methods_differ_note')}</p>}
      {t && t.windows.slice(0, 2).map((w, i) => (
        <div key={i} style={{ margin: '4px 0' }}>
          <div>{T('window_line', { from: day(w.from, lang), to: day(w.to, lang) })} <small style={{ color: '#78716c' }}>
            ({T('dasha_line', { d: P(w.dasha), b: P(w.bhukti), a: P(w.antara) })} · {T('narrowed_to')}: {T(`narrow_${w.narrowed_to}`)})</small></div>
          {w.moon_transits[0] && <small style={{ color: '#57534e' }}>{T('strong_days', { from: when(w.moon_transits[0].from, lang), to: when(w.moon_transits[0].to, lang) })}</small>}
        </div>
      ))}
      {t && t.windows.length === 0 && <p style={{ margin: '4px 0' }}>{T(t.reason ? t.reason : 'no_window')}</p>}
      {!t && <p style={{ margin: '4px 0', color: '#78716c' }}>{T(e.timing_reason === 'not_promised' ? 'no_date_not_promised' : e.timing_reason)}</p>}
    </div>
  )
}

export function Prediction({ pred, request, name }) {
  const { T, P, lang } = useT()
  const r = pred.result
  const pl = r.lal_kitab.placements
  const now = r.present
  return (
    <>
      <div style={card}>
        <h2 style={{ marginTop: 0 }}>{T('pred_events')}</h2>
        {Object.entries(r.events).map(([ev, e]) => <EventCard key={ev} ev={ev} e={e} />)}
        <p style={{ fontSize: 13, color: '#57534e' }}>{T('narrow_note')}</p>
      </div>
      <div style={card}>
        <h2 style={{ marginTop: 0 }}>{T('pred_now')}</h2>
        <p style={{ margin: '4px 0' }}>{T('now_line', { md: P(now.mahadasha.lord), ad: P(now.antardasha.lord), pd: P(now.pratyantar.lord), until: day(now.pratyantar.to, lang) })}</p>
        <Period per={now} placements={pl} windows />
      </div>
      <div style={card}>
        <h2 style={{ marginTop: 0 }}>{T('pred_coming')}</h2>
        <small style={{ color: '#78716c' }}>{T('pred_range', { n: r.years_ahead, m: r.past_years })}</small>
        {r.future.length === 0 && <p>{T('pred_none')}</p>}
        {r.future.map((per) => <Period key={per.antardasha.from} per={per} placements={pl} windows />)}
        <p style={{ fontSize: 13, color: '#57534e' }}>{T('one_at_a_time')}</p>
      </div>
      <div style={card}>
        <h2 style={{ marginTop: 0 }}>{T('lk_years_title')}</h2>
        <ul style={{ margin: 0, paddingLeft: 18 }}>
          {r.lal_kitab.special_years.map((x) => (
            <li key={x.planet}>{T('lk_year_line', { planet: P(x.planet), house: x.house, nature: T(`nature_${x.nature}`), age: x.age, from: day(x.from, lang), to: day(x.to, lang) })}</li>
          ))}
          {r.lal_kitab.age_cautions.map((x, i) => (
            <li key={i}>{T('lk_caution_line', { planet: P(x.planet), house: x.house, text: x[lang], from: day(x.from, lang), to: day(x.to, lang) })}</li>
          ))}
        </ul>
      </div>
      <div style={card}>
        <h2 style={{ marginTop: 0 }}>{T('pred_past')}</h2>
        <p style={{ margin: '4px 0', color: '#57534e' }}>{T('pred_past_hint')}</p>
        {r.past.length === 0 && <p>{T('pred_none')}</p>}
        {[...r.past].reverse().map((per) => <Period key={per.antardasha.from} per={per} placements={pl} windows />)}
      </div>
      <h2>{T('ask_title')}</h2>
      <Chat request={request} name={name} />
    </>
  )
}

export default function App() {
  const { T, lang } = useT()
  const [data, setData] = useState(null)
  const [request, setRequest] = useState(null)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const [view, setView] = useState('prediction')
  const [tab, setTab] = useState('kundli')
  const [name, setName] = useState('')

  const submit = async (birth, here, nm) => {
    setName(nm)
    const req = { birth, query_time: new Date().toISOString() }
    if (here.tz && Number.isFinite(here.lat)) req.judgment_place = { lat: here.lat, lon: here.lon, tz: here.tz }
    setBusy(true); setErr('')
    try {
      const [pred, chart, kp, lk] = await Promise.all([
        api('predict', { ...req, years_ahead: 5, past_years: 15 }), api('chart', req), api('kp', req), api('lal-kitab', req)])
      setData({ pred, chart, kp, lk }); setRequest(req)
    } catch (e) { setErr(e.message); setData(null) }
    setBusy(false)
  }

  const tabs = ['kundli', 'varga', 'kp', 'lk', 'timing']
  const top = (id, active, set) => (
    <button key={id} type="button" aria-pressed={active === id} onClick={() => set(id)}
      style={{ padding: '10px 18px', fontWeight: active === id ? 700 : 400, background: active === id ? '#4f46e5' : '#fff', color: active === id ? '#fff' : '#1c1917', border: '1px solid #cbd5e1', borderRadius: 8 }}>
      {T(`tab_${id}`)}
    </button>
  )
  return (
    <main style={{ maxWidth: 900, margin: '0 auto', padding: 16 }}>
      <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h1>{T('title')}{name ? ` · ${name}` : ''}</h1>
        <LanguageToggle />
      </header>
      <BirthForm onSubmit={submit} busy={busy} />
      {err && <p style={{ ...card, color: '#b91c1c' }}>{T('error')}: {err}</p>}
      {data && (
        <>
          <nav style={{ display: 'flex', gap: 8, marginBottom: 16, flexWrap: 'wrap' }}>
            {['prediction', 'fullkundli'].map((v) => top(v, view, setView))}
          </nav>
          {view === 'prediction' && <Prediction pred={data.pred} request={request} name={name} />}
          {view === 'fullkundli' && (
            <>
              <nav style={{ display: 'flex', gap: 8, marginBottom: 12, flexWrap: 'wrap' }}>
                {tabs.map((t) => <button key={t} type="button" aria-pressed={tab === t} onClick={() => setTab(t)} style={{ fontWeight: tab === t ? 700 : 400 }}>{T(`tab_${t}`)}</button>)}
              </nav>
              {tab === 'kundli' && <Kundli chart={data.chart} />}
              {tab === 'varga' && <Vargas chart={data.chart} />}
              {tab === 'kp' && <KP kp={data.kp} />}
              {tab === 'lk' && <LalKitab lk={data.lk} />}
              {tab === 'timing' && <Timing request={request} />}
            </>
          )}
          <footer style={{ fontSize: 12, color: '#78716c' }}>
            <p>{T('disclaimer')}</p>
            <p>{T('ephemeris')}: {data.chart.result.chart.ephemeris} · {T('rules')}: {[...new Set([...data.pred.rule_ids, ...data.chart.rule_ids, ...data.kp.rule_ids, ...data.lk.rule_ids])].join(', ')} · {data.chart.inputs_hash.slice(0, 12)} · {lang}</p>
          </footer>
        </>
      )}
    </main>
  )
}
