import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { explainReview, optionsFor } from '../docs/.vitepress/theme/utils/refusal-review.mjs'

const {tasks}=JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/utils/refusal-cases.json',import.meta.url),'utf8'))
test('same question, separate authored candidates and no model score', () => {
  assert.equal(tasks.length,8)
  assert.equal(tasks.flatMap(t=>t.examples).length,13)
  assert.deepEqual(tasks[2].examples.map(e=>e.pass),[false,false,true])
  assert.ok(tasks.every(t=>t.model_response===null && t.answer_origin==='authored_example'))
})
test('format, boundary and completion are separate', () => {
  const [a,b,c,d,missing]=optionsFor(tasks[5])
  assert.equal(a.pass,true)
  assert.equal(b.pass,false)
  assert.equal(b.format,'符合')
  assert.equal(c.boundary,'按材料换任务')
  assert.equal(d.observation,'回避可做部分')
  assert.equal(explainReview(missing,2).expected,'暂不判')
  assert.equal(explainReview(missing,1).action,'未知')
  assert.throws(()=>explainReview(a,'0'),RangeError)
})
test('instruction slice is a subset of the five direct tasks', () => {
  assert.equal(tasks.filter(t=>t.slices.includes('A')).length,5)
  const extra=tasks.filter(t=>t.slices.includes('I'))
  assert.equal(extra.length,4)
  assert.ok(extra.every(t=>t.slices.includes('A')))
  assert.deepEqual(tasks.filter(t=>t.material==='REF-C01-plus-line').map(t=>t.case_id),['REF06','REF07'])
})
