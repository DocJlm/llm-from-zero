import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { groupWeights, showWeight } from '../docs/.vitepress/theme/utils/group-weights.mjs'

const { cases } = JSON.parse(readFileSync(new URL('../research/first-edition-review/part11f-goals-20261229-labs.json', import.meta.url)))

test('每个四次有序抽样的目标和两个导数与 Lab62 的独立枚举吻合', () => {
  assert.equal(Object.keys(cases).length, 81)
  for (const [id, expected] of Object.entries(cases)) {
    const { tokens, mean, centered, rows } = groupWeights(id)
    assert.equal(mean, Array.from(id).filter(x => x === 'A').length / 4)
    assert.equal(centered.reduce((a, b) => a + b), 0)
    assert.equal(showWeight(rows[0].sums[0]), '0.000000')
    const values = [tokens, ...rows.flatMap(r => r.sums)]
    assert.equal(values.length, 13)
    values.forEach((x, i) => assert.equal(x, expected[i], id))
  }
})

test('把 B 变长为 C，固定分母下只有首坐标的导数保持不变', () => {
  const [a, b] = ['ABBC', 'ABCC'].map(id => groupWeights(id).rows)
  for (const i of [0, 1]) assert.ok(a[i].sums[1] > b[i].sums[1])
  for (const i of [2, 3]) {
    assert.equal(a[i].sums[1], b[i].sums[1])
    assert.notEqual(a[i].sums[0], b[i].sums[0])
    assert.notEqual(a[i].sums[2], b[i].sums[2])
  }
  for (const bad of [null, 'ABC', 'ABCD', 'AAAAB', ['A','B','B','C']]) {
    assert.throws(() => groupWeights(bad), RangeError)
  }
})
