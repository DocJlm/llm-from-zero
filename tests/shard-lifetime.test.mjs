import { shardLifetime } from '../docs/.vitepress/theme/utils/shard-lifetime.mjs'
import test from 'node:test'
import assert from 'node:assert/strict'
test('两边的参数片各八槽，三处补齐不分配历史状态',()=>{
  const a=shardLifetime(0), b=shardLifetime(1)
  assert.deepEqual(a.map(r=>r.total),[192,288,320,288,320,288,336,304,208,352,256,192])
  assert.ok(a.every((row,i)=>row.total-b[i].total===48))
  assert.deepEqual(b[0].slots.slice(0,3),[8,5,5])
  assert.deepEqual(a[9].slots,[8,8,8,0,2,12,6])
  assert.deepEqual(b[9].slots,[8,5,5,0,2,12,6])
})
test('完整参数和两种梯度片不在同一时点达到峰值',()=>{
  const rows=shardLifetime(0)
  assert.deepEqual(rows.filter(r=>r.slots[3]===16).map(r=>r.total),[320,320])
  assert.deepEqual(rows[6].bytes.slice(-4),[96,16,32,0])
  assert.deepEqual(rows.at(-1).bytes,rows[0].bytes)
  assert.throws(()=>shardLifetime(2),RangeError)
})
