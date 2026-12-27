import test from 'node:test'
import assert from 'node:assert/strict'
import { scoreLayers, nodes, questions } from '../docs/.vitepress/theme/utils/graph-layers.mjs'

test('从 A 出发，只取最短路径在指定层的节点', () => {
  const next = { A: 'BC', B: 'D', C: 'DE', D: '', E: 'A' }
  assert.deepEqual(nodes, Object.keys(next))
  const distances = new Map([['A', 0]])
  for (const [source, depth] of distances) {
    for (const target of next[source]) {
      if (!distances.has(target)) distances.set(target, depth + 1)
    }
  }
  assert.deepEqual(questions.map(q => q.gold),
    [2, 1].map(d => nodes.filter(n => distances.get(n) === d)))
})

test('同一逐题平均，整题和汇总分可不同。重复写同题的节点只算一次', () => {
  const a = scoreLayers([['D', 'E', 'D'], ['D']])
  const b = scoreLayers([['B', 'D'], ['C', 'E']])
  assert.deepEqual([a.mean, a.exact, a.pooled], [0.5, 1, 4 / 7])
  assert.deepEqual([b.mean, b.exact, b.pooled], [0.5, 0, 0.5])
  assert.deepEqual(b.rows[0].extra, ['B'])
  assert.deepEqual(b.rows[0].missed, ['E'])
  assert.throws(() => scoreLayers([['X'], []]), TypeError)
  assert.throws(() => scoreLayers([[]]), TypeError)
})

test('逐一核验 1024 份答卷，包括两题都空白的情况', () => {
  for (let mask = 0; mask < 1024; mask++) {
    const answers = [0, 5].map(start => nodes.filter((_, i) => mask & (1 << (i + start))))
    const got = scoreLayers(answers)
    const counts = [0b11000, 0b00110].map((key, i) => {
      const submitted = (mask >> (5 * i)) & 31
      const count = bits => bits.toString(2).split('1').length - 1
      return [count(key & submitted), count(key ^ submitted)]
    })
    const f1 = ([tp, errors]) => (2 * tp) / (2 * tp + errors)
    assert.equal(got.exact, counts.filter(([, errors]) => errors === 0).length)
    assert.deepEqual(got.rows.map(r => r.f1), counts.map(f1))
    assert.equal(got.mean, (f1(counts[0]) + f1(counts[1])) / 2)
    assert.equal(got.pooled, f1(counts[0].map((v, i) => v + counts[1][i])))
    got.rows.forEach((r, i) => {
      assert.equal(r.missed.length + r.extra.length, counts[i][1])
      assert.equal(r.hits, counts[i][0])
    })
  }
})
