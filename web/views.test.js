// Renders every screen against real API output (web/test-fixtures, made by scripts/fixtures.py) in both languages.
// A missing import or an unreadable field throws here instead of showing a blank tab to the user.
import { test, before, after } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { createServer } from 'vite'

const require = createRequire(import.meta.url)
const React = require('react')
const { renderToString } = require('react-dom/server')
const fx = (n) => JSON.parse(readFileSync(new URL(`./test-fixtures/${n}.json`, import.meta.url), 'utf8'))
let vite, m
before(async () => {
  vite = await createServer({ root: new URL('.', import.meta.url).pathname, server: { middlewareMode: true }, appType: 'custom', logLevel: 'error' })
  m = { app: await vite.ssrLoadModule('/src/App.jsx'), pred: await vite.ssrLoadModule('/src/Predict.jsx'),
    form: await vite.ssrLoadModule('/src/Form.jsx'), chat: await vite.ssrLoadModule('/src/Chat.jsx'), i18n: await vite.ssrLoadModule('/src/i18n.jsx') }
})
after(() => vite.close())

const clean = (html) => {
  const text = html.replace(/<[^>]+>/g, ' ')
  for (const re of [/undefined/, /NaN/, /\[object/, /\{\w+\}/]) assert.doesNotMatch(text, re)
  assert.ok(text.trim().length > 50)
}

for (const lang of ['hi', 'en']) {
  test(`every screen renders in ${lang}`, () => {
    globalThis.localStorage = { getItem: (k) => (k === 'jv-lang' ? lang : null), setItem() {} }
    const h = (C, props) => renderToString(React.createElement(m.i18n.LangProvider, null, React.createElement(C, props)))
    const chart = fx('chart'), kp = fx('kp'), lk = fx('lal-kitab'), pred = fx('predict')
    const request = { birth: {}, judgment_place: { lat: 28.6, lon: 77.2, tz: 'Asia/Kolkata' } }
    clean(h(m.app.Kundli, { chart }))
    clean(h(m.app.Vargas, { chart }))
    clean(h(m.app.KP, { kp }))
    clean(h(m.app.LalKitab, { lk }))
    clean(h(m.app.Timing, { request, events: Object.keys(kp.result.promise) }))
    clean(h(m.form.BirthForm, { onSubmit() {}, busy: false }))
    clean(h(m.chat.Chat, { request, name: 'Ravi' }))
    clean(h(m.pred.Prediction, { pred, request, name: 'Ravi' }))
    for (const ev of Object.keys(pred.result.events)) clean(h(m.pred.Detail, { ev, r: pred.result, request }))
  })
}

test('the whole app renders with data, every tab, both languages', () => {
  const data = { pred: fx('predict'), chart: fx('chart'), kp: fx('kp'), lk: fx('lal-kitab') }
  const request = { birth: {}, judgment_place: { lat: 28.6, lon: 77.2, tz: 'Asia/Kolkata' } }
  const who = { date: '1990-01-15', time: '10:30:00', place: 'Prayagraj' }
  for (const lang of ['hi', 'en']) {
    globalThis.localStorage = { getItem: (k) => (k === 'jv-lang' ? lang : null), setItem() {} }
    const shots = [{ view: 'prediction', sel: 'wealth' }, ...['kundli', 'varga', 'kp', 'lk', 'timing'].map((tab) => ({ view: 'fullkundli', tab }))]
    for (const o of shots) {
      const html = renderToString(React.createElement(m.i18n.LangProvider, null, React.createElement(m.app.default, { preload: { data, request, name: 'Ravi', who, ...o } })))
      clean(html)
      assert.match(html, /summarybar/)
    }
  }
})

test('the app shell renders before any data is entered', () => {
  globalThis.localStorage = { getItem: () => null, setItem() {} }
  clean(renderToString(React.createElement(m.i18n.LangProvider, null, React.createElement(m.app.default))))
})
