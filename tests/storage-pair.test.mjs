import assert from 'node:assert/strict'
import test from 'node:test'
import { readFileSync } from 'node:fs'
import { storagePair } from '../docs/.vitepress/theme/utils/storage-pair.mjs'
const rows=JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/data/training-storage.json',import.meta.url)))

test('按阶段而非数组位置找另一轮，第一次更新之后两次记录的并集相同', () => {
  assert.equal(rows.length,11)
  for (const trace of [rows, [...rows].reverse()]) {
    trace.forEach((row,i) => {
      const r=storagePair(trace,i)
      if (!row.update) return assert.equal(r,null)
      assert.equal(r.other,3-row.update)
      assert.equal(trace[r.index].phase,row.phase)
      assert.equal(storagePair(trace,r.index).index,i)
      assert.equal(r.delta,['forward_and_loss','backward'].includes(row.phase) ? 31092 : 0)
    })
  }
})
test('缺记录时不补造另一轮的数值',()=>{
  assert.throws(()=>storagePair(rows.slice(0,6),1),RangeError)
  assert.throws(()=>storagePair(rows,11),RangeError)
})
