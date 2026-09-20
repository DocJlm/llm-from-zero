import test from 'node:test'
import assert from 'node:assert/strict'
import { attentionExample } from '../docs/.vitepress/theme/utils/attention.mjs'

test('teaching attention matches independent two- and three-key closed forms', () => {
  const run = attentionExample()
  const ratio = Math.exp(1 / Math.sqrt(2))
  const close = (a, b) => assert.ok(Math.abs(a - b) < 1e-12)
  assert.deepEqual(run.output[0], [2, 0])
  close(run.output[1][0], 2 / (1 + ratio))
  close(run.output[1][1], 4 * ratio / (1 + ratio))
  close(run.output[2][0], 2 * (1 + ratio) / (2 + ratio))
  close(run.output[2][1], 4 * (1 + ratio) / (2 + ratio))
})
test('future-input intervention respects causal paths and exposes upstream leakage', () => {
  const original = attentionExample('causal')
  const changed = attentionExample('causal', true)
  assert.deepEqual(original.output.slice(0, 2), changed.output.slice(0, 2))
  assert.notDeepEqual(original.output[2], changed.output[2])
  for (const mode of ['unmasked', 'leak']) {
    assert.notDeepEqual(attentionExample(mode).output[1], attentionExample(mode, true).output[1])
  }
})
test('every supported UI state has finite normalized weights with exact forbidden zeros', () => {
  for (const mode of ['causal', 'unmasked', 'leak']) for (const changed of [false, true]) {
    const run = attentionExample(mode, changed)
    run.weights.forEach((row, i) => {
      assert.ok(Math.abs(row.reduce((a, b) => a + b, 0) - 1) < 1e-12)
      row.forEach((w, j) => {
        assert.ok(Number.isFinite(w) && w >= 0)
        if (!run.allowed[i][j]) assert.equal(w, 0)
      })
    })
    assert.ok(run.output.flat().every(Number.isFinite))
  }
})
