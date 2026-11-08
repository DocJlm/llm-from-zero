import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { rewardGroups, compareGroup, clipContribution, scoreCandidate } from '../docs/.vitepress/theme/utils/magistral.mjs'

const reference = JSON.parse(readFileSync(new URL('../labs/163-operation-order/reference-run/mechanisms.json', import.meta.url)))

test('reader reward presets reproduce the independently verified Lab163 groups', () => {
  for (const [name, candidates] of Object.entries(rewardGroups)) {
    const expected = reference.reward_groups.find(group => group.kind === name)
    const result = compareGroup(candidates)
    assert.deepEqual(result.scores.map(score => score.total), expected.reward_units)
    assert.equal(result.filtered, expected.filtered_zero_advantage)
    result.advantages.forEach((value, index) => {
      const expectedAdvantage = expected.centered_advantage_numerators[index] / expected.centered_advantage_denominator
      assert.ok(Math.abs(value / 10000 - expectedAdvantage) < 1e-12)
    })
  }
  assert.deepEqual(scoreCandidate({ outcome: 'missing_eos', language: true, notes: 0 }), { length: 13, total: 0, parts: null })
  assert.equal(scoreCandidate({ outcome: 'correct', language: true, notes: 3 }).total, 10750)
})

test('both signs at both clip bounds match all saved scalar cases', () => {
  assert.equal(reference.clipping_cases.length, 28)
  for (const row of reference.clipping_cases) {
    assert.equal(clipContribution(row.ratio, row.advantage, row.epsilon_high), row.value)
  }
})
