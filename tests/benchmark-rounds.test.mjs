import { test } from 'node:test'
import assert from 'node:assert/strict'
import { benchmarkGroup as stats } from '../docs/.vitepress/theme/utils/benchmark-rounds.mjs'

test('R7 on pooled rows keeps both slow observations from the first round', () => {
  const a = stats(4,'first')
  assert.equal(a.n,12)
  assert.equal(a.p95.toFixed(3),'0.549')
  assert.equal(((stats(0,'first').p95+stats(3,'first').p95)/2).toFixed(3),'0.310')
  assert.equal(a.right, stats(0,'first').right)
  assert.equal(a.left, stats(0,'first').left)
})
test('the two B windows are shorter in total but median request duration is longer', () => {
  const [a,b] = [4,5].map(i => stats(i,'elapsed'))
  assert.ok(a.seconds>b.seconds && a.p50<b.p50)
  assert.equal(a.passed,3)
  assert.equal(b.passed,3)
  assert.ok(b.rate>a.rate)
})
test('changing the endpoint cannot change the number of useful answers per second', () => {
  for (let i=0;i<6;i++) {
    const row = stats(i,'first')
    assert.equal(row.passed,[1,2,1,2,3,3][i])
    assert.equal(row.rate,stats(i,'elapsed').rate)
    assert.equal(row.position,i<4?5.75:11.45)
  }
  assert.throws(()=>stats(6,'first'), RangeError)
  assert.throws(()=>stats(0,'headers'), RangeError)
})
