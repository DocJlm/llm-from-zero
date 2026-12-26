import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { queues, capacity, policies } from '../docs/.vitepress/theme/utils/tool-queues.mjs'

const data = JSON.parse(readFileSync(new URL('../labs/204-tool-queues/reference.json', import.meta.url)))

test('every minute, worker, and bound agrees with the independent event and queue solvers', () => {
  assert.equal(data.length, 108)
  assert.equal(new Set(data.map(row => row.slice(0,3).join('/'))).size, capacity.length * 9 * policies.length)
  for (const [slots, e, policy, work, span, lower, fastest, finish, plan] of data) {
    const r = queues(slots, policy, e)
    assert.deepEqual([r.work,r.span,r.lower,r.fastest,r.finish], [work,span,lower,fastest,finish])
    assert.deepEqual(r.rows.map(p => [p.slot,p.start,p.end]), plan)
    assert.ok(r.lower <= r.fastest && r.fastest <= r.finish)
  }
})

test('only waiting after the input is ready is counted as time in queue', () => {
  for (const [slots,e,p] of data) {
    const q = queues(slots,p,e)
    const [,b,c,d,a,f] = q.rows
    assert.equal(a.ready, c.end)
    assert.equal(f.ready, Math.max(b.end,d.end,a.end))
    for (const x of q.rows) {
      assert.equal(x.start - x.ready, x.queue)
      for (let t = x.ready; t < x.start; t++) {
        const active = q.rows.filter(y => y.start <= t && y.end > t)
        assert.equal(new Set(active.map(y => y.slot)).size, slots)
      }
    }
  }
})
test('a shorter recheck can reverse the preferred order', () => {
  assert.equal(queues(2, 'BCED', 5).finish,13)
  assert.equal(queues(2, 'BDCE', 5).finish,16)
  assert.equal(queues(2, 'BCDE', 5).finish,15)
  assert.equal(queues(2, 'BCDE', 1).fastest,11)
  assert.equal(queues(2, 'BCED', 1).finish,12)
  assert.equal(queues(2, 'BCED', 1).lower,10)
})
test('parameters cannot silently select a new policy', () => {
  for (const bad of [0,4,11,'2',null,1.25]) assert.throws(() => queues(bad,'BCED',5),RangeError)
  for (const bad of [0,10,1.25,NaN,'5',Infinity]) assert.throws(() => queues(2,'BCED',bad),RangeError)
  for (const bad of ['BC','DCBE','ACED','BCDD',null]) assert.throws(() => queues(2,bad,5),RangeError)
})
