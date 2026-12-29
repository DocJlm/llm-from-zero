import test from 'node:test'
import assert from 'node:assert/strict'
import { smallUpdates } from '../docs/.vitepress/theme/utils/small-updates.mjs'

test('1 下方的两个中点分别取偶数格 0 和 2', () => {
  const { rows, gap } = smallUpdates('FP16',-1,1)
  assert.equal(gap,4)
  assert.deepEqual(rows.map(row=>row.copy),[0,0,0,-4,-4,-4,-8,-8,-8])
  assert.deepEqual(rows.filter(r=>r.tie).map(r=>r.step),[2,6])
  assert.ok(rows.every(r=>r.direct===0 && r.master===(r.step===0 ? 0 : -r.step)))
})

test('1 两边的间距和 BF16 的边界', () => {
  assert.equal(smallUpdates('FP16',1,1).gap,8)
  assert.equal(smallUpdates('FP16',1,1).rows[4].copy,0)
  assert.equal(smallUpdates('FP16',1,1).rows[5].copy,8)
  assert.equal(smallUpdates('FP16',-1,4).rows[8].direct,-32)
  assert.equal(smallUpdates('BF16',-1,4).rows[5].copy,-32)
  assert.equal(smallUpdates('BF16',1,4).rows[8].copy,0)
  assert.equal(smallUpdates('BF16',1,4).rows[8].tie,true)
  for(const args of [['FP32',1,4],['FP16',0,1],['BF16',-1,2]])
    assert.throws(()=>smallUpdates(...args),RangeError)
})
