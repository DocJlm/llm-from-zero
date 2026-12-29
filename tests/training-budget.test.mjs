import test from 'node:test'
import assert from 'node:assert/strict'
import { trainingBudget, formatBytes } from '../docs/.vitepress/theme/utils/training-budget.mjs'

test('逐字节比较容量，恰好等于限制时可用', () => {
  const c = (i) => trainingBudget(i,0).rows[2]
  assert.equal(c(0).margin,-64)
  assert.equal(c(0).fits,false)
  assert.equal(c(1).margin,0)
  assert.equal(c(1).fits,true)
  assert.equal(formatBytes(0),'0 B')
  assert.equal(formatBytes(64),'64 B')
  assert.equal(formatBytes(2 * 2**20 - 64),'2 MiB − 64 B')
  assert.equal(formatBytes(15 * 2**20 + 64),'15 MiB + 64 B')
  assert.equal(trainingBudget(2,0).rows[1].margin,-64)
  assert.equal(trainingBudget(1,3).fastest,'C')
})

test('四种上限和五种容量的全部可行集合，按实际结束先后选最快者', () => {
  const feasible = [
    ['', '', '', ''],
    ['C', '', '', 'C'],
    ['C', '', '', 'C'],
    ['BC', '', 'B', 'BC'],
    ['BC', 'A', 'AB', 'ABC']
  ]
  feasible.forEach((row,i) => row.forEach((names,j) => {
    const {rows, fastest} = trainingBudget(i,j)
    assert.deepEqual(rows.map(r => r.time),j === 0 ? [12,8,10] : [12,16,20])
    assert.equal(rows.filter(r => r.fits).map(r => r.name).join(''),names)
    assert.equal(fastest,['B','C','A'].find(x => names.includes(x)) ?? null)
  }))
})

test('超出选项范围时不作推断', () => {
  for (const args of [[5,0],[1,4],[0,-1],[0.5,1],['2',0]]) {
    assert.throws(() => trainingBudget(...args), RangeError)
  }
})
