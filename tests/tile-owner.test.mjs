import test from 'node:test'
import assert from 'node:assert/strict'
import { tileOwner } from '../docs/.vitepress/theme/utils/tile-owner.mjs'

test('最后一组只有一个行块，13 个逻辑位置不写回',()=>{
  const counts=Array(35).fill(0)
  let skipped=0
  for(let p=0;p<6;p++){
    const tile=tileOwner(p)
    assert.deepEqual([tile.row,tile.col],[[0,0],[1,0],[0,1],[1,1],[2,0],[2,1]][p])
    for(const r of tile.lanes){
      assert.ok(r.a>=0 && r.a<5 && r.b>=0 && r.b<7)
      assert.equal(r.value,14*(r.a+1)*(r.b-3))
      if(r.write) counts[7*r.i+r.j]++
      else skipped++
    }
  }
  assert.deepEqual(counts,Array(35).fill(1))
  assert.equal(skipped,13)
})
test('K 环绕多算第一项，零列会掩盖这个错误',()=>{
  const end=tileOwner(5).lanes
  assert.deepEqual(end[2].terms,[15,60,135])
  assert.deepEqual([end[2].value,end[2].wrong],[210,225])
  assert.deepEqual([end[7].a,end[7].b,end[7].write],[0,0,false])
  const zero=tileOwner(0).lanes[3]
  assert.equal(zero.value,zero.wrong)
  for(const p of [-1,6,0.5])assert.throws(()=>tileOwner(p),RangeError)
})
