import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { updateMoment } from '../docs/.vitepress/theme/utils/update-moments.mjs'

const trace = JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/data/lab66-moments.json',import.meta.url)))
test('梯度和损失可分别松开，权重与已生成的损失各自保有原来的版本', () => {
  assert.equal(trace.length,11)
  const times=trace.map((_,i) => updateMoment(i,trace))
  assert.deepEqual(times.map(r => r.version), [0,0,0,1,1,1,1,1,2,2,2])
  assert.deepEqual(times.map(r => r.gradient), [0,0,29,29,0,0,0,29,29,0,0])
  assert.deepEqual(times.map(r => r.entries), [0,0,0,29,29,29,29,29,29,29,29])
  for (const [i,row] of times.entries()) {
    assert.equal(row.stale, [3,4,8,9].includes(i))
    assert.equal(row.shown, [0,5,10].includes(i) ? '未持有' : i<5 ? '1.900881（第 0 版）' : '1.857272（第 1 版）')
  }
})
test('没有第二次更新后的新损失读数', () => {
  for (const key of [-1,11,NaN,5.5]) assert.throws(()=>updateMoment(key,trace), RangeError)
})
