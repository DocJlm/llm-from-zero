import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { nf4Budget } from '../docs/.vitepress/theme/utils/nf4-costs.mjs'

const read = f => JSON.parse(readFileSync(f,'utf8'))
const runs = read('docs/.vitepress/theme/data/nf4-costs.json')
const lab = read('research/first-edition-review/part10b-goals-20261229-labs.json')

test('Seventeen sizes and both layouts match the packed CPU records', () => {
  assert.deepEqual(runs, lab.cases)
  assert.equal(new Set(runs.records.map(row => row.n)).size,17)
  for (const row of runs.records) for (const split of [false,true]) {
    const {codes,first,second,plain,double,perMatrix} = nf4Budget(row.n,split)
    assert.deepEqual([codes,first,second,plain,double], split ? row.split : row.single)
    assert.equal(perMatrix.reduce((n,m) => n + m.size,0),row.n)
  }
})
test('The first saving occurs at 129 elements for one matrix with this format', () => {
  for (let n=1;n<=32769;n++) {
    const r = nf4Budget(n)
    assert.equal(r.saved>0, n>=129)
    assert.equal(r.saved,3*r.first-4*r.second-4)
  }
  assert.deepEqual([16,128,129,16384,16385].map(n=>nf4Budget(n).saved),[-5,-2,1,760,759])
})
test('Splitting changes both offset and tail costs', () => {
  assert.equal(nf4Budget(129,true).saved,-7)
  assert.equal(nf4Budget(130,true).codes,66)
  assert.equal(nf4Budget(130).codes,65)
  assert.equal(nf4Budget(16449,true).double,8499)
})
test('Equal forward scores need not imply equal gradients', () => {
  for (const {path:[connected,cut],steps} of lab.updates) {
    assert.ok(connected.every(n=>n>0))
    assert.deepEqual(cut,[0,0,connected[2]])
    for (const run of steps) {
      assert.equal(run.first,steps[0].first)
      assert.deepEqual(run.delta,steps[0].delta.map(n=>n*run.ratio**2))
      assert.ok(run.nextA.every(n=>n>0))
    }
  }
  assert.ok(lab.cancellation.total_mse<lab.cancellation.nf4_mse)
})
test('Reject impossible counts and an empty second matrix', () => {
  for (const n of [0,-1,Math.PI,Infinity,'16',2**53]) assert.throws(()=>nf4Budget(n),RangeError)
  assert.throws(()=>nf4Budget(1,true))
})
