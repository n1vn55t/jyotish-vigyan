import { useState } from 'react'
import { api, useT } from './ui.jsx'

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
    <div className="card">
      <div className="chat">
        {msgs.map((m, i) => (
          <div key={i} className={`bubble ${m.who}`}>
            {m.summary.map((l, j) => <p key={j} style={{ margin: '4px 0' }}>{l}</p>)}
            {m.details?.length > 0 && (
              <details className="more">
                <summary>{T('details')}</summary>
                {m.details.map((l, j) => <p key={j} style={{ margin: '4px 0' }}>{l}</p>)}
              </details>
            )}
          </div>
        ))}
        {busy && <p className="sub">{T('working')}</p>}
      </div>
      <div className="chips">
        {chips.map((c) => <button key={c} type="button" className="chipbtn" onClick={() => send(T(c))} disabled={busy}>{T(c)}</button>)}
      </div>
      <form onSubmit={(e) => { e.preventDefault(); send(text) }} className="row field">
        <input value={text} onChange={(e) => setText(e.target.value)} placeholder={T('chat_hint')} maxLength={500} />
        <button type="submit" className="btn primary" disabled={busy || !text.trim()}>{T('send')}</button>
      </form>
      <p className="sub">{T('disclaimer')}</p>
    </div>
  )
}
