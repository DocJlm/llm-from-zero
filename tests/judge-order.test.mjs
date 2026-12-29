import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { compareOrder, makePlan } from '../docs/.vitepress/theme/utils/judge-order.mjs'
const data = JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/utils/judge-plan-source.json',import.meta.url),'utf8'))

test('compare identities, never raw display labels', () => {
  assert.equal(compareOrder(0,1).ratio,'1 / 1')
  assert.equal(compareOrder(0,0).ratio,'0 / 1')
  assert.equal(compareOrder(2,2).ratio,'1 / 1')
  assert.equal(compareOrder(0,2).ratio,'0 / 1')
  assert.equal(compareOrder(0,3).ratio,'未定义')
  assert.equal(compareOrder(4,4).ratio,'未定义')
  assert.throws(()=>compareOrder(5,1),RangeError)
})
test('single and pair slots remain unrun, independent and traceable', () => {
  const {slots,payloads,origins}=makePlan(data)
  assert.equal(new Set(slots.map(s=>s.id)).size,32)
  assert.equal(slots.filter(s=>s.mode==='pair').length,16)
  assert.equal(Object.keys(payloads).length,16)
  assert.equal(Object.keys(origins).length,8)
  for (const slot of slots) {
    assert.equal(slot.status,'not_run')
    assert.equal(slot.parsed,null)
    assert.equal(slot.raw_response,null)
    const p=payloads[slot.payload]
    assert.equal(p.criteria.length,3)
    assert.equal(p.original_messages.length,2)
    assert.doesNotMatch(JSON.stringify(p),/authored-0|quality_pass|review_state|chapter-1406/)
    if (slot.mode==='single') assert.equal(p.candidate_answer,data.answers[slot.mapping.answer].text)
    else for(const c of p.candidates) assert.equal(c.text,data.answers[slot.mapping[c.label]].text)
  }
  slots[0].status='example'
  assert.equal(makePlan(data).slots[0].status,'not_run')
})
test('a cross-question pair is rejected', () => {
  const other=structuredClone(data)
  other.answers.O05.item='E07'
  assert.throws(()=>makePlan(other),/Different questions/)
})
