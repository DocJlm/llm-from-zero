import test from 'node:test'
import assert from 'node:assert/strict'
import { compareSpeechErrors } from '../docs/.vitepress/theme/utils/speech-weights.mjs'

test('speech WER uses the same records and changes only the denominator convention', () => {
  for (let k = 1; k <= 5; k++) {
    const m = compareSpeechErrors(k, 'language')
    const w = compareSpeechErrors(k, 'word')
    assert.deepEqual(m.groups, w.groups)
    assert.deepEqual(m.a.rates, [3, 3, 0])
    assert.deepEqual(m.b.rates, [1, 1, 20])
    assert.equal(m.a.percent, 2)
    assert.equal(m.b.percent, 22 / 3)
    assert.equal(m.verdict, 'A 较低')
    assert.equal(w.words, 200 + k * 10)
    assert.equal(w.a.edits, 6)
    assert.equal(w.b.edits, 2 + k * 2)
    assert.equal(w.a.percent, 600 / w.words)
    assert.equal(w.b.percent, (200 + k * 200) / w.words)
    assert.equal(w.verdict, ['B 较低', '两者相同', 'A 较低', 'A 较低', 'A 较低'][k-1])
  }
})
test('speech WER rejects invalid copy counts and unspecified or unknown weights', () => {
  for (const n of [0,6,1.5,NaN,'1',null]) assert.throws(() => compareSpeechErrors(n, 'word'), RangeError)
  for (const b of ['sample', null, undefined]) assert.throws(() => compareSpeechErrors(1,b), RangeError)
})
