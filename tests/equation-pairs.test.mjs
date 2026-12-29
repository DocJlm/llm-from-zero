import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { equationPair } from '../docs/.vitepress/theme/utils/equation-pairs.mjs'

const get = path => JSON.parse(readFileSync(new URL('../' + path, import.meta.url)))
const records = get('docs/.vitepress/theme/data/lab65-equations.json')
const { cases } = get('research/first-edition-review/part11l-goals-20261229-labs.json')

test('逐条按标准字符的负对数概率还原 64 个读数', () => {
  assert.equal(new Set(records.map(r => r.id)).size, 16)
  cases.forEach((expected, i) => {
    const r = equationPair(records, i)
    assert.deepEqual([r.prompt,r.gold,r.chosen,...r.points.map(p => p.probability)], expected)
    assert.deepEqual(r.points.map(p => p.batch), [0,4,8,12])
    const other = records[i ^ 1]
    assert.equal(r.prompt.split('=')[0], other.prompt.split('=')[0])
    assert.notEqual(r.gold, other.gold)
  })
  assert.equal(records.filter(r => r.gold === r.chosen).length, 6)
  assert.equal(records.filter(r => r.values[3] < r.values[0]).length, 8)
})

test('拒绝缺题与缺测，避免显示虚构读数', () => {
  for (const i of [-1,16,1.5]) assert.throws(() => equationPair(records, i),RangeError)
  for (const values of [[1,1], [0,0,NaN,0], [0,0,-1,0]]) {
    assert.throws(() => equationPair([{values}],0), RangeError)
  }
})
