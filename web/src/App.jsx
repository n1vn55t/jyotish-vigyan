import { useState } from 'react'
import NorthChart from './NorthChart.jsx'
import { BirthForm } from './Form.jsx'
import { LanguageToggle } from './i18n.jsx'
import { SIGNS } from './labels.js'
import { Guidance, Prediction } from './Predict.jsx'
import { Chip, Logo, TONE, Table, api, day, useT, when } from './ui.jsx'

const dms = (x) => { const d = x % 30, m = (d % 1) * 60; return `${Math.floor(d)}° ${String(Math.floor(m)).padStart(2, '0')}′ ${String(Math.floor((m % 1) * 60)).padStart(2, '0')}″` }
export function Kundli({ chart }) {
  const { T, sign, P, lang } = useT()
  const r = chart.result
  const occ = {}
  Object.entries(r.chart.grahas).forEach(([p, g]) => (occ[g.house] ??= []).push(p))
  const pan = r.panchang
  const g = r.chandra_gochar
  return (
    <>
      <div className="card">
        <NorthChart lagnaSign={r.chart.ascendant.sign} occupants={occ} isRetro={(p) => r.chart.grahas[p].retrograde && !['Rahu', 'Ketu'].includes(p)} />
        <p className="chartcap">{T('lagna')}: {sign(r.chart.ascendant.sign)} {dms(r.chart.ascendant.longitude)} · {r.chart.ascendant.nakshatra.name_en}</p>
      </div>
      <div className="card">
        <Table head={[T('planet'), T('sign'), T('degree'), T('nakshatra'), T('pada'), T('house'), T('retro')]}
          rows={Object.entries(r.chart.grahas).map(([p, x]) => [P(p), sign(x.sign), dms(x.longitude), lang === 'hi' ? x.nakshatra.name_hi : x.nakshatra.name_en, x.nakshatra.pada, x.house, x.retrograde ? '✓' : ''])} />
      </div>
      <div className="card">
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
        <div className="card">
          <h3>{T('dasha_now')}</h3>
          <Table head={['', T('planet'), '', '']} rows={r.dasha_at_query.map((d) => [T(d.level), P(d.lord), day(d.start, lang), day(d.end, lang)])} />
        </div>
      )}
      {g && (
        <div className="card">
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
    <div className="card">
      <select value={code} onChange={(e) => setCode(e.target.value)}>
        {Object.keys(v).map((k) => <option key={k} value={k}>{k} · {v[k].name}</option>)}
      </select>
      <NorthChart lagnaSign={c.lagna_sign} occupants={occ} />
      <p className="chartcap">{T('lagna')}: {sign(c.lagna_sign)}</p>
    </div>
  )
}

export function KP({ kp }) {
  const { T, P, lang } = useT()
  const r = kp.result
  const rp = r.ruling_planets
  return (
    <>
      <div className="card">
        <h3>{T('promise')}</h3>
        {Object.values(r.promise).map((p) => (
          <div key={p.event} className="kp-row">
            <div className="head"><b>{T(p.event)}</b><Chip tone={TONE[p.verdict]}>{T(p.verdict)}</Chip>{p.provisional && <span className="tag">{T('single_source_tag')}</span>}</div>
            <div className="sub">
              {T('cusp')} {p.deciding_cusp} · {T('csl')} {P(p.csl)} · {T('signifies')} {p.csl_houses.join(', ')} ·
              {' '}{T('group')} {p.group.join(', ')} ({T('matched')} {p.group_matched.join(', ') || '–'}) ·
              {' '}{T('negating')} {p.negating.join(', ')} ({T('matched')} {p.negating_matched.join(', ') || '–'})
            </div>
          </div>
        ))}
        <h3 style={{ marginTop: 20 }}>{T('nadi')}</h3>
        {Object.values(r.nadi_promise).map((p) => (
          <div key={p.event} className="kp-row">
            <div className="head"><b>{T(p.event)}</b><Chip tone={TONE[p.verdict]}>{T(p.verdict)}</Chip></div>
            <div className="sub">
              {T('csl')} {P(p.csl)} · {T('star_lord')} {P(p.script.star_lord)} → {p.script.NL.join(', ')} ·
              {' '}{T('sub_lord')} {P(p.script.sub_lord)} → {p.script.SL.join(', ')}
              {p.reason && ` · ${T(p.reason)}`}
            </div>
          </div>
        ))}
        <p><b>{T('health')}:</b> {r.health_caution.caution ? T('caution_yes') : T('caution_no')}
          {r.health_caution.evidence.map((e) => ` · ${T('cusp')} ${e.cusp} ${P(e.csl)} → ${e.houses.join(', ')}`)}</p>
        {r.events_provisional.length > 0 && <p className="warn">{r.events_provisional.map((e) => T(e)).join(', ')}: {T('single_source_tag')}</p>}
      </div>
      {rp && (
        <div className="card">
          <h3>{T('rp')}</h3>
          <p>{rp.ruling_planets.map((x) => `${x.rank}. ${P(x.planet)}${x.added_by_node_rule ? ` (${x.added_by_node_rule.map((a) => T(a.code, { rp: P(a.rp) })).join(', ')})` : ''}`).join('  ')}</p>
          {rp.rejected.length > 0 && <p className="sub">{T('rejected')}: {rp.rejected.map((x) => `${P(x.planet)} – ${T(x.code, { lord: P(x.lord), position: T(x.position) })}`).join('; ')}</p>}
          <p className="sub">{T('day_lord')}: {P(rp.day_lord)} · {when(rp.moment, lang)}</p>
        </div>
      )}
      <div className="card">
        <h3>{T('cusps')}</h3>
        <Table head={[T('cusp'), T('degree'), T('sign_lord'), T('star_lord'), T('sub_lord')]}
          rows={r.cusps.map((c) => [c.cusp, `${SIGNS[lang][c.sign - 1]} ${dms(c.longitude)}`, P(c.sign_lord), P(c.star_lord), P(c.sub_lord)])} />
      </div>
      <div className="card">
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
      <div className="card">
        <h3>{T('teva')}</h3>
        <NorthChart lagnaSign={1} occupants={occ} />
      </div>
      <div className="card">
        <Table head={[T('planet'), T('house'), T('pakka'), T('status'), '']}
          rows={Object.entries(r.teva.planets).map(([p, x]) => [P(p), x.house, x.pakka_ghar.join(', ') + (x.in_pakka_ghar ? ' ✓' : ''), T(x.status),
            `${rel[p].sleeping ? T('sleeping') : T('awake')} – ${T(rel[p].reason, { houses: rel[p].aspected_occupied_houses.join(', ') })}`])} />
        <p>{T('sleeping_houses')}: {r.relations.sleeping_houses.join(', ') || '–'}</p>
        <p>{T('masnui')}: {r.relations.masnui.filter((m) => m.possible).map((m) => `${m.planets.map(P).join(' + ')} (${T('house')} ${m.house}) ${T('acts_as')} ${P(m.acts_as)}`).join('; ') || '–'}</p>
      </div>
      <div className="card">
        <h3>{T('rin')}</h3>
        {r.rin.rins.length === 0 ? <p>{T('no_rin')}</p> : r.rin.rins.map((x) => (
          <p key={x.rin}><b>{x.name}</b> – {x.triggers.map((t) => `${P(t.planet)} ${T('house')} ${t.house}`).join(', ')} <small>({T('family')})</small></p>
        ))}
      </div>
      <Remedies rem={r.remedies} />
      <div className="card note">
        <p style={{ margin: 0 }}><b>{T('varshphal')}:</b> {T(r.varshphal.reason)}</p>
      </div>
    </>
  )
}

export function Remedies({ rem }) {
  const { T, P, lang } = useT()
  return (
    <div className="card">
      <h3>{T('remedies')}</h3>
      <p className="warn">{T('provisional')} · {T('one_at_a_time')}</p>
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

export function Timing({ request, events, pred, initialEvent = 'marriage', initialOut = null }) {  // initial*: tests only
  const { T, P, lang } = useT()
  const [event, setEvent] = useState(initialEvent)
  const [days, setDays] = useState(365)
  const [out, setOut] = useState(initialOut)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const run = async () => {
    setBusy(true); setErr(''); setOut(null)
    try { setOut((await api('timing', { ...request, event, window_days: days })).result) } catch (e) { setErr(e.message) }
    setBusy(false)
  }
  if (!request.judgment_place) return <div className="card">{T('need_place')}</div>
  return (
    <div className="card">
      <div className="row field" style={{ alignItems: 'end', flexWrap: 'wrap' }}>
        <div style={{ flex: 1, minWidth: 180 }}><label>{T('event')}</label>
          <select value={event} onChange={(e) => setEvent(e.target.value)}>
            {events.map((e) => <option key={e} value={e}>{T(e)}</option>)}
          </select>
        </div>
        <div style={{ flex: 1, minWidth: 140 }}><label>{T('window_days')}</label><input type="number" min="30" max="1095" value={days} onChange={(e) => setDays(Number(e.target.value))} /></div>
        <button type="button" className="btn primary" onClick={run} disabled={busy}>{busy ? T('working') : T('run')}</button>
      </div>
      {err && <p className="warn err">{T('error')}: {err}</p>}
      {out && (
        <>
          <p><b>{T(out.event)}</b> <Chip tone={TONE[out.promise]}>{T(`status_${out.promise}`)}</Chip> · {T('fruitful')}: {out.fruitful_significators.map(P).join(', ') || '–'}</p>
          <p className="cap">{T(`plain_${out.promise}`)}</p>
          {out.reason === 'not_promised' && <p className="note">{T('no_date_denied')}</p>}
          {out.reason === 'no_fruitful_significator' && <p className="note">{T('no_fruitful_significator')}. {T('rp_hint')}</p>}
          {!out.reason && out.windows.length === 0 && <p className="note">{T('no_window_in_range', { days })} {T('rp_hint')}</p>}
          {out.windows.map((w, i) => (
            <div key={i} className="kp-row">
              <b>{T('dba')}: {P(w.dasha)} – {P(w.bhukti)} – {P(w.antara)}</b> · {day(w.from, lang)} → {day(w.to, lang)} · {T('narrowed_to')}: {T(`narrow_${w.narrowed_to}`)}
              {w.moon_transits.length > 0 && (
                <Table head={[T('moon_transits'), '', T('sign_lord'), T('star_lord'), T('sub_lord')]}
                  rows={w.moon_transits.slice(0, 5).map((m) => [when(m.from, lang), when(m.to, lang), P(m.sign_lord), P(m.star_lord), P(m.sub_lord)])} />
              )}
            </div>
          ))}
        </>
      )}
      {pred?.events[event] && (
        <>
          <h3 style={{ marginTop: 20 }}>{T(`step_do_${pred.events[event].promise}`)}</h3>
          <Guidance ev={event} r={pred} />
        </>
      )}
    </div>
  )
}

export default function App({ preload = null }) {  // preload: ready-made data for tests and screenshots only
  const { T, lang } = useT()
  const [data, setData] = useState(preload?.data ?? null)
  const [request, setRequest] = useState(preload?.request ?? null)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const [view, setView] = useState(preload?.view ?? 'prediction')
  const [tab, setTab] = useState(preload?.tab ?? 'kundli')
  const [name, setName] = useState(preload?.name ?? '')
  const [who, setWho] = useState(preload?.who ?? null)       // what the summary bar shows
  const [formOpen, setFormOpen] = useState(!preload)

  const submit = async (birth, here, nm, about) => {
    setName(nm); setWho(about)
    const req = { birth, query_time: new Date().toISOString() }
    if (here.tz && Number.isFinite(here.lat)) req.judgment_place = { lat: here.lat, lon: here.lon, tz: here.tz }
    setBusy(true); setErr('')
    try {
      const [pred, chart, kp, lk] = await Promise.all([
        api('predict', { ...req, years_ahead: 5, past_years: 15 }), api('chart', req), api('kp', req), api('lal-kitab', req)])
      setData({ pred, chart, kp, lk }); setRequest(req); setFormOpen(false)
    } catch (e) { setErr(e.message); setData(null) }
    setBusy(false)
  }

  const tabs = ['kundli', 'varga', 'kp', 'lk', 'timing']
  const icon = { prediction: '✨', fullkundli: '🪐' }
  return (
    <>
      <div className={`banner${data && !formOpen ? ' compact' : ''}`}>
        <div className="banner-in">
          <div className="brand">
            <Logo />
            <div><h1>{T('title')}</h1><small>{T('tagline')}</small></div>
          </div>
          <LanguageToggle />
        </div>
        {!data && formOpen && <p className="banner-lead">{T('intro')}</p>}
      </div>
      <main className="wrap">
        {data && !formOpen && (
          <div className="summarybar">
            <div className="avatar" aria-hidden="true">{(name || T('you')).trim().slice(0, 1).toUpperCase()}</div>
            <div className="who"><b>{name || T('you')}</b><div className="sub">{who && `${day(who.date, lang)}, ${who.time.slice(0, 5)}${who.place ? ` · ${who.place}` : ''}`}</div></div>
            <button type="button" className="btn" onClick={() => setFormOpen(true)}>{T('change_details')}</button>
          </div>
        )}
        {formOpen && <BirthForm onSubmit={submit} busy={busy} />}
        {err && <p className="warn err">{T('error')}: {err}</p>}
        {data && !formOpen && (
          <>
            <nav className="seg" aria-label="view">
              {['prediction', 'fullkundli'].map((v) => <button key={v} type="button" aria-pressed={view === v} onClick={() => setView(v)}><span aria-hidden="true">{icon[v]}</span> {T(`tab_${v}`)}</button>)}
            </nav>
            {view === 'prediction' && <Prediction pred={data.pred} request={request} name={name} initialSel={preload?.sel ?? null} />}
            {view === 'fullkundli' && (
              <>
                <nav className="subtabs">
                  {tabs.map((t) => <button key={t} type="button" aria-pressed={tab === t} onClick={() => setTab(t)}>{T(`tab_${t}`)}</button>)}
                </nav>
                {tab === 'kundli' && <Kundli chart={data.chart} />}
                {tab === 'varga' && <Vargas chart={data.chart} />}
                {tab === 'kp' && <KP kp={data.kp} />}
                {tab === 'lk' && <LalKitab lk={data.lk} />}
                {tab === 'timing' && <Timing request={request} events={Object.keys(data.kp.result.promise)} pred={data.pred.result} />}
              </>
            )}
            <footer className="sub">
              <p>{T('disclaimer')}</p>
              <details className="more"><summary>{T('evidence')}</summary>
                <p>{T('ephemeris')}: {data.chart.result.chart.ephemeris} · {T('rules')}: {[...new Set([...data.pred.rule_ids, ...data.chart.rule_ids, ...data.kp.rule_ids, ...data.lk.rule_ids])].join(', ')} · {data.chart.inputs_hash.slice(0, 12)} · {lang}</p>
              </details>
            </footer>
          </>
        )}
      </main>
    </>
  )
}
