import test from 'node:test'
import assert from 'node:assert/strict'
import { draftMass } from '../docs/.vitepress/theme/utils/draft-mass.mjs'

test('有两条纠正路径能回到 C',()=>{
  const a=draftMass(0,false,2)
  assert.deepEqual([a.accepted,a.rejected,a.kept,a.conditional],['7/12','5/12','0','2/5'])
  assert.deepEqual(a.from,['0','1/15','0','1/10'])
  assert.deepEqual(a.rows.map(row=>row[3]),['1/2','1/3','1/6','0'])
})
test('改为直接重抽会给 B 额外的机会',()=>{
  const b=draftMass(0,true,1)
  assert.deepEqual(b.rows.map(row=>row[3]),['11/24','17/36','5/72','0'])
  assert.deepEqual(b.from,['0','1/18','0','1/12'])
  assert.equal(b.matches,false)
})
test('两种规则在两个退化例子中都恰好给回目标',()=>{
  for (const wrong of [true,false]) for (let i=0;i<4;i++){
    const a=draftMass(1,wrong,i), b=draftMass(2,wrong,i)
    assert.equal(a.conditional,null)
    assert.deepEqual(a.from,['0','0','0','0'])
    assert.equal(b.rejected,'1')
    assert.equal(b.conditional,b.rows[i][2])
    assert.ok(a.matches && b.matches)
  }
  assert.throws(()=>draftMass(0,true,4),RangeError)
})
