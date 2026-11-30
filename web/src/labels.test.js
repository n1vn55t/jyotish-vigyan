// Every code the API emits must have a label in both languages (no orphan or missing text in the UI).
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { L, tr } from './labels.js'

const API_CODES = ['promised', 'denied', 'mixed', 'not_promised', 'marriage', 'job', 'child_birth',
  'favourable', 'unfavourable', 'favourable_cancelled_by_vedha', 'chandrashtama', 'lord_retrograde',
  'sign_owned_by', 'conjoined_with', 'aspected_by', 'in_pakka_ghar', 'casts_no_aspect', 'aspected_houses_empty',
  'aspects_occupied_house', 'exalted', 'debilitated', 'neutral', 'source_table_missing', 'source_text_missing',
  'no_fruitful_significator', 'star_lord_does_not_indicate', 'current_place_required', 'mahadasha', 'antardasha', 'pratyantardasha', 'sookshma', 'prana']

test('every API code has hi and en text', () => {
  for (const c of API_CODES) {
    assert.ok(L[c], c)
    assert.ok(L[c][0] && L[c][1], c)
  }
})

test('templates are filled only with given values', () => {
  assert.equal(tr('lord_retrograde', 'en', { lord: 'Saturn', position: 'sub' }), 'in sub of retrograde Saturn')
  assert.equal(tr('unknown_key', 'en'), 'unknown_key')
})
