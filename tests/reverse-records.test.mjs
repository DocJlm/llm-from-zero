import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { examples, loops, traceRecords } from '../docs/.vitepress/theme/utils/reverse-records.mjs'

const read = path => readFileSync(path, 'utf8')
const saved = JSON.parse(read('research/first-edition-review/reverse-records-20261227.json'))

test('Every index, value, total and first failed read matches the Python example', () => {
  assert.equal(saved.basic.length, 12)
  for (const [n, [, input]] of examples.entries()) {
    for (const [k, [, expr]] of loops.entries()) {
      const r = saved.basic[n * loops.length + k]
      assert.deepEqual(input, r.input)
      assert.equal(r.arguments, expr)
      const run = traceRecords(n, k)
      assert.equal(run.start, input.length - (k === 2 ? 0 : 1))
      assert.equal(run.stop, k === 0 ? -1 : 0)
      const expected = r.printed.map(([index, value, total]) => ({ index, value, total, error: false }))
      if (r.indexError !== null) expected.push({ index: r.indexError, value: null, total: 0, error: true })
      assert.deepEqual(run.visits, expected)
    }
  }
})

test('Equal sums can conceal a missing record and a changed denominator', () => {
  const full = traceRecords(1, 0).visits
  const short = traceRecords(1, 1).visits
  assert.equal(full.at(-1).total, short.at(-1).total)
  assert.equal(full.at(-1).total / (10 * full.length), 0.6)
  assert.equal(short.at(-1).total / (10 * short.length), 0.8)
  assert.deepEqual(traceRecords(2, 1).visits, [])
  for (const mode of [0,1,2]) assert.deepEqual(traceRecords(3, mode).visits, [])
})

test('GAE variants agree on the last column only and fail the two full-matrix checks', () => {
  assert.deepEqual(saved.advanced.map(row => row.order), [[1,0], [1], [0,1]])
  assert.deepEqual(saved.advanced.map(row => row.originalAssertionPassed), [true,false,false])
  assert.deepEqual(saved.advanced.map(r => r.advantage.map(pair => pair.map(x => Number(x.toFixed(6))))), [
    [[1.03,1.5],[3.622,5.1]], [[0,1.5],[0,5.1]], [[-0.05,1.5],[-0.05,5.1]]
  ])
  const basic = read('docs/zh-cn/course/02-computer-python/variables-branches-loops.md')
  const math = read('docs/zh-cn/course/11-reinforcement/baselines-values-advantages.md')
  assert.match(basic, /<ReverseRecords \/>/)
  assert.match(basic, /#reverse-advantage\)/)
  assert.match(math, /#read-backwards\)/)
  assert.match(math, /for t in range\(reward.shape\[1\] - 1, -1, -1\):/)
})
