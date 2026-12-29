import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { summarizeAnswers } from '../docs/.vitepress/theme/utils/sft-answers.mjs'

const read = path => JSON.parse(readFileSync(path, 'utf8'))
const board = read('docs/.vitepress/theme/data/sft-answers.json')
const { scores, cases } = read('research/first-edition-review/part10a-goals-20261229-labs.json')
const { answers } = board

test('Every scored position and greedy response comes from the Lab54 comparison', () => {
  assert.deepEqual(board, cases)
  assert.equal(answers.length, 12)
  assert.equal(new Set(answers.map(r => r.question)).size, 12)
  const vocabulary = read('labs/54-small-sft/vocabulary.json')
  for (const r of answers) {
    const chars = Array.from(r.reference)
    assert.equal(r.missing, chars.filter(c => !vocabulary.includes(c)).join(''))
    assert.deepEqual(r.targets, [...chars.map(c => vocabulary.includes(c) ? vocabulary.indexOf(c) : 1), 285])
    for (const m of r.models) {
      assert.notEqual(m.text, r.reference)
      assert.equal(m.nll.length, r.targets.length)
      assert.ok(m.nll.every(n => n >= 0))
    }
  }
})
test('Nine combinations use token denominators and match the recomputed CPU losses', () => {
  assert.equal(scores.length, 9)
  for (const [g, part, n, expected] of scores) {
    const out = summarizeAnswers(answers, g, part)
    assert.equal(out.count, n)
    assert.deepEqual(out.scores.map(s => s.toFixed(6)), expected)
    assert.ok(out.scores.every(s => s >= 0 && s <= 7))
    assert.equal(out.rows.length, g === 'all' ? 12 : 6)
  }
})
test('Stopping, content and validity remain different measurements', () => {
  const at = key => summarizeAnswers(answers, 'all', key)
  assert.deepEqual(['all','content','end'].map(k => at(k).count), [45,33,12])
  assert.ok(at('all').scores[1] < at('all').scores[2])
  assert.ok(at('content').scores[1] > at('content').scores[2])
  assert.deepEqual([0,1,2].map(i => answers.filter(r => r.models[i].stop).length), [0,12,12])
  assert.deepEqual([1,2].map(i => answers.filter(r => r.models[i].invalid).length), [5,0])
  assert.equal(answers[11].models[1].text, '')
})
test('Coverage tests only the reference, including questions with unknown words', () => {
  const known = summarizeAnswers(answers, 'known','content')
  assert.equal(known.count, 13)
  assert.equal(answers[0].missing, '八')
  assert.equal(known.rows[0].question, '转置把行变成什么？')
  assert.equal(known.rows[1].reference, '行。')
  assert.deepEqual(known.rows[1].models.slice(1).map(s => s.text), ['素','不练。'])
  assert.equal(summarizeAnswers(answers, 'missing','content').count, 20)
})
test('Reject an invalid selector, empty group or misaligned target sequence', () => {
  assert.throws(() => summarizeAnswers(answers, 'raw', 'all'))
  assert.throws(() => summarizeAnswers([], 'all', 'all'))
  const sample = structuredClone(answers)
  sample[0].models[1].nll.pop()
  assert.throws(() => summarizeAnswers(sample, 'all','end'))
})
