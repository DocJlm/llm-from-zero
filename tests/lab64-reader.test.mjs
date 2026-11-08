import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const read = path => JSON.parse(readFileSync(new URL(path, import.meta.url), 'utf8'))
const pools = read('../docs/.vitepress/theme/data/lab64-choices.json')
const fixture = read('../labs/64-test-time-selection/fixture.json')
const reference = read('../labs/64-test-time-selection/outputs/formal-v1/report.json')

for (const [index, source] of fixture.pools.entries()) {
  test(`Lab64 reader replays every saved choice in ${source.id}`, () => {
    const pool = pools[index]
    assert.equal(pool.id, source.id)
    assert.equal(pool.prompt, source.prompt)
    assert.equal(pool.unit, source.unit)
    assert.deepEqual(pool.gold, fixture.evaluation_only.gold_answers[source.id].value)
    assert.deepEqual(pool.candidates, source.candidates.map(({ id, text, answer, outcome_score, step_scores }) =>
      ({ id, text, answer, outcome_score, step_scores })))
    assert.equal(pool.rows.length, 33)
    for (const [i, row] of reference.pools[source.id].rows.entries()) {
      const view = pool.rows[i]
      assert.deepEqual(view.ids, row.ids)
      assert.equal(view.coverage, Boolean(row.coverage))
      assert.deepEqual(Object.keys(view.choices).sort(), Object.keys(row.choices).sort())
      for (const [method, choice] of Object.entries(row.choices)) {
        assert.deepEqual(view.choices[method], { id: choice.id, scoringCalls: choice.cost.verifier_calls })
        if (choice.id !== null) assert.ok(view.ids.includes(choice.id))
      }
    }
  })
}
