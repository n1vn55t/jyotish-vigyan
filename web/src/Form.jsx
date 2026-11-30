import { useEffect, useState } from 'react'
import { api, useT } from './ui.jsx'

const SAVED = 'jv.birth'
export const readSaved = () => { try { return JSON.parse(localStorage.getItem(SAVED)) ?? {} } catch { return {} } }
const writeSaved = (v) => { try { localStorage.setItem(SAVED, JSON.stringify(v)) } catch { /* storage blocked: fine */ } }
const clearSaved = () => { try { localStorage.removeItem(SAVED) } catch { /* ignore */ } }

function CitySearch({ label, hint, initial = '', onPick, extra }) {
  const { T } = useT()
  const [q, setQ] = useState(initial)
  const [rows, setRows] = useState([])
  const [picked, setPicked] = useState(initial)
  useEffect(() => {
    if (q.trim().length < 2 || q === picked) { setRows([]); return }
    const id = setTimeout(() => api(`cities?q=${encodeURIComponent(q)}`).then(setRows).catch(() => setRows([])), 250)
    return () => clearTimeout(id)
  }, [q, picked])
  return (
    <div className="field" style={{ position: 'relative' }}>
      <label>{label}</label>
      <div className="row">
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={T('search')} autoComplete="off" />
        {extra}
      </div>
      {hint && <div className="sub">{hint}</div>}
      {rows.length > 0 && (
        <ul className="menu">
          {rows.map((r) => (
            <li key={`${r.lat},${r.lon}`}>
              <button type="button" onClick={() => { setPicked(r.display_name); setQ(r.display_name); setRows([]); onPick({ lat: r.lat, lon: r.lon, tz: r.tz, name: r.display_name }) }}>
                {r.display_name} <small>{r.tz}</small>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

function PlaceFields({ place, set }) {
  const { T } = useT()
  const f = (k, type = 'number') => (
    <div className="field" style={{ flex: 1, minWidth: 110 }}>
      <label>{T(k)}</label>
      <input type={type} step="any" value={place[k] ?? ''} onChange={(e) => set({ ...place, [k]: type === 'number' ? Number(e.target.value) : e.target.value })} />
    </div>
  )
  return <div className="row" style={{ flexWrap: 'wrap' }}>{f('lat')}{f('lon')}{f('tz', 'text')}</div>
}

export function BirthForm({ onSubmit, busy }) {
  const { T } = useT()
  const [saved] = useState(readSaved)  // kept only in this browser, never sent anywhere (docs/11 G24)
  const [hasSaved, setHasSaved] = useState(Boolean(saved.date))
  const [name, setName] = useState(saved.name ?? '')
  const [date, setDate] = useState(saved.date ?? '')
  const [time, setTime] = useState(saved.time ?? '')
  const [birth, setBirth] = useState(saved.birth ?? {})
  const [here, setHere] = useState(saved.here ?? {})
  const [birthName, setBirthName] = useState(saved.birthName ?? '')
  const [hereName, setHereName] = useState(saved.hereName ?? '')
  const [epoch, setEpoch] = useState(0)  // remounts the city boxes after "forget"
  const locate = () => navigator.geolocation?.getCurrentPosition((p) => {
    setHere({ lat: +p.coords.latitude.toFixed(4), lon: +p.coords.longitude.toFixed(4), tz: Intl.DateTimeFormat().resolvedOptions().timeZone })
    setHereName(T('my_location'))
  })
  const ready = date && time && birth.tz && Number.isFinite(birth.lat) && Number.isFinite(birth.lon)
  const submit = (e) => {
    e.preventDefault()
    writeSaved({ name, date, time, birth, here, birthName, hereName }); setHasSaved(true)
    onSubmit({ date, time: time.length === 5 ? `${time}:00` : time, ...birth }, here, name.trim(), { date, time, place: birthName })
  }
  return (
    <form className="card" onSubmit={submit}>
      <div className="fsec">{T('sec_about')}</div>
      <div className="field"><label>{T('name')}</label><input value={name} maxLength={80} onChange={(e) => setName(e.target.value)} autoComplete="name" /></div>
      <div className="fsec">{T('sec_birth')}</div>
      <p className="sub" style={{ marginTop: 0 }}>{T('form_intro')}</p>
      <div className="row" style={{ flexWrap: 'wrap' }}>
        <div className="field" style={{ flex: 1, minWidth: 150 }}><label>{T('dob')}</label><input type="date" required value={date} onChange={(e) => setDate(e.target.value)} /></div>
        <div className="field" style={{ flex: 1, minWidth: 150 }}><label>{T('tob')}</label><input type="time" step="1" required value={time} onChange={(e) => setTime(e.target.value)} /></div>
      </div>
      <CitySearch key={`b${epoch}`} label={T('place')} hint={T('place_hint')} initial={birthName} onPick={(p) => { setBirth({ lat: p.lat, lon: p.lon, tz: p.tz }); setBirthName(p.name) }} />
      <details className="more"><summary>{T('edit_coords')}</summary><PlaceFields place={birth} set={setBirth} /></details>
      <div className="fsec">{T('sec_now')}</div>
      <CitySearch key={`h${epoch}`} label={T('now_place')} hint={T('now_place_hint')} initial={hereName}
        onPick={(p) => { setHere({ lat: p.lat, lon: p.lon, tz: p.tz }); setHereName(p.name) }}
        extra={<button type="button" className="btn" onClick={locate}>{T('use_location')}</button>} />
      <div className="row" style={{ marginTop: 16, flexWrap: 'wrap' }}>
        <button type="submit" className="btn primary" disabled={!ready || busy}>{busy ? T('working') : T('submit')}</button>
        {hasSaved && (
          <button type="button" className="btn" onClick={() => { clearSaved(); setHasSaved(false); setName(''); setDate(''); setTime(''); setBirth({}); setHere({}); setBirthName(''); setHereName(''); setEpoch((n) => n + 1) }}>
            {T('forget_saved')}
          </button>
        )}
      </div>
      <p className="sub" style={{ margin: '16px 0 0' }}>🔒 {T('privacy_note')}</p>
    </form>
  )
}
