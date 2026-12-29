import test from 'node:test'
import assert from 'node:assert/strict'
import { cachePositions, schedules } from '../docs/.vitepress/theme/utils/cache-positions.mjs'

test('同一块里已经写入的未来位置必须遮住', () => {
  const a=cachePositions('3+2+1+1',3,false)
  const b=cachePositions('3+2+1+1',4,false)
  assert.deepEqual(a.returned,b.returned)
  assert.deepEqual(a.states.slice(3,6),['可见','未来','未写'])
  assert.equal(b.states[4],'可见')
  assert.equal(a.retainedBytes,1120)
  assert.deepEqual(a.visible,[0,1,2,3])
})

test('窗口四枚，末块两个查询各自能看四枚，返回五枚，留三枚', () => {
  const a=cachePositions('2+3+2',5,true)
  const b=cachePositions('2+3+2',6,true)
  assert.deepEqual(a.visible,[2,3,4,5])
  assert.deepEqual(b.visible,[3,4,5,6])
  for (const v of [a,b]) {
    assert.deepEqual(v.returned,[2,3,4,5,6])
    assert.deepEqual(v.kept,[4,5,6])
    assert.equal(v.retainedBytes,672)
    assert.equal(v.backingBytes,1120)
  }
})

test('分块不改变单个查询的可见范围，不能把未来位置当成空槽', () => {
  for (const plan of schedules) for(let q=0;q<7;q++) for(const windowed of [true,false]){
    const a=cachePositions(plan,q,windowed)
    assert.ok(a.start<=q && q<a.end)
    assert.deepEqual(a.visible,Array.from({length:q+1},(_,i)=>i).filter(i=>!windowed || q-i<4))
    assert.ok(a.visible.every(x=>a.returned.includes(x)))
    assert.equal(a.states.filter(s=>s==='未来').length,a.end-q-1)
    assert.equal(a.states.filter(s=>s==='未写').length,12-a.end)
  }
  for(const q of [-1,7,1.5]) assert.throws(()=>cachePositions(schedules[0],q,false),RangeError)
})
