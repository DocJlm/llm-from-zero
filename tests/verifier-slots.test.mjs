import test from 'node:test'
import assert from 'node:assert/strict'
import { selectionCounts } from '../docs/.vitepress/theme/utils/verifier-slots.mjs'

test('覆盖、选对、错选和空抽分别满足不放回抽样计数', () => {
  for (let n = 1; n <= 4; n++) {
    const both = 2 * n * (n - 1)
    for (let score = 1; score <= 3; score++) {
      const r = selectionCounts(n, score)
      assert.equal(r.total, 24)
      assert.equal(r.seen, n * 6)
      assert.equal(r.lost, both * (score - 1) / 2)
      assert.equal(r.won + r.lost, r.seen)
      assert.equal(r.empty, [12, 4, 0, 0][n - 1])
      if (r.lost) {
        assert.ok(r.example.includes('甲') && r.example.includes('乙'))
        assert.equal(r.example.split('、').length, n)
        if (score === 2) assert.ok(r.example.indexOf('乙') < r.example.indexOf('甲'))
      } else assert.equal(r.example, '')
    }
  }
})

test('不接受超出练习范围的输入', () => {
  for (const args of [[0, 1], [5, 3], [2.5, 2], [1, 4], [1, null]]) {
    assert.throws(() => selectionCounts(...args), RangeError)
  }
})
