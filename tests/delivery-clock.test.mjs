import test from 'node:test'
import assert from 'node:assert/strict'
import { replayDelivery } from '../docs/.vitepress/theme/utils/delivery-clock.mjs'

test('the example clock does not restart when a new attempt begins',()=>{
  const rows=replayDelivery(0,0)
  assert.deepEqual(rows.map(r=>r.left),[12,10,9,7,5,3,2.5])
  assert.deepEqual(rows.map(r=>r.attempt),[1,1,2,2,2,2,2])
  assert.equal(rows[5].protocol,'正常结束')
  assert.equal(rows[5].state,'进行中')
  assert.equal(rows[6].state,'已交付')
})
test('a late cancellation and a late success cannot replace a terminal state',()=>{
  for(const [mode,t,state] of [[3,8,'已取消'],[4,9.5,'已取消'],[5,9.5,'已交付'],[6,12,'已超时'],[7,13,'已超时']]){
    const rows=replayDelivery(0,mode)
    assert.equal(rows.at(-1).content,'通过')
    for(const row of rows.filter(r=>r.t>=t)) {
      assert.equal(row.decided,t)
      assert.equal(row.state,state)
    }
  }
})
test('check the finish reason and the mathematical content independently',()=>{
  assert.equal(replayDelivery(0,1).at(-1).protocol,'正常结束')
  assert.equal(replayDelivery(0,2).at(-1).content,'通过')
  for (const k of [1,2]) assert.equal(replayDelivery(0,k).at(-1).state,'未通过')
})
test('lack of proof, bad response, cancellation and unsupported options prevent retry',()=>{
  for (const i of [1,2,3,4]) {
    const rows=replayDelivery(i,0)
    assert.equal(rows.at(-1).attempt,i===4?0:1)
    assert.equal(rows.at(-1).content,'未检查')
    assert.equal(rows.at(-1).state,i===3?'已取消':'未通过')
  }
  assert.throws(()=>replayDelivery(0,8),RangeError)
  assert.throws(()=>replayDelivery(1.5,0),RangeError)
})
