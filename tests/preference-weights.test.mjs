import { readFileSync } from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'
import { inspectPair } from '../docs/.vitepress/theme/utils/preference-weights.mjs'

const read = p => JSON.parse(readFileSync(p, 'utf8'))
const result = read('research/first-edition-review/part10c-goals-20261229-labs.json')
const data = read('docs/.vitepress/theme/data/preference-weights.json')
const close = (x,y) => assert.ok(Math.abs(x-y)<1e-12)

test('The two pages reuse the measured weights with four distinct contributions', () => {
  assert.deepEqual(data, result.cases)
  for (const task of [data.rm,data.dpo]) {
    for (let mode=0;mode<2;mode++) {
      const rows = [0,1,2,3].map(i => inspectPair(task,mode,i))
      const row = rows[0].row
      assert.deepEqual(row.weights, mode ? [1/6,1/6,1/6,1/2] : [1/4,1/4,1/4,1/4])
      close(rows.reduce((s,r)=>s+r.partial,0), row.loss)
      assert.ok(row.loss > row.after)
    }
  }
})
test('The reward-head gradient and its update distinguish groups from pairs',()=>{
  for (const [mode,row] of data.rm.results.entries()) {
    assert.equal(result.central[mode].length,13)
    assert.ok(Math.max(...result.central[mode])<2e-10)
    close(row.updated[1],.1-.1*row.gradient[1])
  }
  assert.ok(data.rm.results[1].updated[1]>data.rm.results[0].updated[1])
})
test('One comparison worsens after regrouping although overall loss drops',()=>{
  const a = inspectPair(data.dpo,0,1), b = inspectPair(data.dpo,1,1)
  assert.ok(a.final>0 && b.final<0 && b.row.pairs[1]>b.term)
  for (const row of data.dpo.results) {
    close(row.after, row.margins.reduce((sum,m,i)=>sum+row.weights[i]*Math.log1p(Math.exp(-m)),0))
  }
  assert.notEqual(a.row.hash,b.row.hash)
})
test('Both weightings survive every ordering and contiguous batch partition',()=>{
  assert.deepEqual(result.checks.map(c=>c.count),[24*8,24*8])
  assert.ok(result.checks.every(c=>c.gradientError<2e-14))
  assert.throws(()=>inspectPair(data.rm,2,0), RangeError)
  assert.throws(()=>inspectPair(data.dpo,0,4), RangeError)
})
