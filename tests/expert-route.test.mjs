import { expertRoute } from '../docs/.vitepress/theme/utils/expert-route.mjs'
import assert from 'node:assert/strict'
import test from 'node:test'

test('路径 2 回到来源块，不能把路径 4 寄给进程 0',()=>{
  const r=expertRoute(2)
  assert.deepEqual(r.stages.map(a=>a.indexOf(2)),[1,1,3,1,1])
  assert.deepEqual(r.stages[2],[0,4,6,2,5])
  assert.deepEqual(r.z,[-5,8])
  assert.deepEqual(r.weighted,[-2.5,4])
  assert.deepEqual(r.y,[0,4.5])
  assert.deepEqual(r.totalDx,[1.5,2])
})
test('五条跨端路径，同一输入的两份贡献合并到同一坐标',()=>{
  const rows=Array.from({length:8},(_,i)=>expertRoute(i))
  assert.deepEqual(rows.filter(r=>r.src!==r.dst).map(r=>r.id),[1,3,4,5,6])
  for(const r of rows){
    assert.equal(rows[r.other].other,r.id)
    assert.deepEqual(r.y,rows[r.other].y)
    assert.deepEqual(r.totalDx,rows[r.other].totalDx)
    assert.equal(r.gate+rows[r.other].gate,1)
  }
  for(const n of [-1,8,.5])assert.throws(()=>expertRoute(n),RangeError)
})
