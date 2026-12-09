import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { versions, compare, change } from '../docs/.vitepress/theme/utils/git-versions.mjs'

const receipt = new URL('../research/first-edition-review/part02-git.json', import.meta.url)
const { cases } = JSON.parse(readFileSync(receipt, 'utf8'))
const signature = ({head, staged, work}) => [head, staged, work]

test('all 8 single-file combinations are covered by local Git observations', () => {
  assert.equal(cases.length, 8)
  assert.equal(new Set(cases.map(row => row.values.join())).size, 8)
  assert.deepEqual(signature(versions()), [10,12,10])
  assert.deepEqual(signature(change(versions(), 'restart')), [10,10,10])
  assert.deepEqual(change(versions(12,10,12), 'puzzle'), versions())
  for (const x of [0, 9, true, '10', NaN, null, 11, 13]) {
    assert.throws(() => versions(10,x,12), RangeError)
  }
  assert.throws(() => change(versions(),'unknown'), RangeError)
})

for (const row of cases) {
  test('staging, diffs and both report rates match Git ' + row.values.join('/'), () => {
    const state = Object.freeze(versions(...row.values))
    const result = compare(state)
    assert.equal(result.status, row.status)
    assert.equal(result.canCommit, row.commit_exit === 0)
    assert.equal(result.localRate, row.local_rate)
    assert.equal(result.savedRate, row.saved_rate)
    assert.deepEqual(result.diffs, row.diffs)
    for (const action of ['edit','stage','unstage','commit']) {
      const next = change(state, action)
      assert.deepEqual(signature(next), row.actions[action])
      if (action === 'commit') assert.equal(compare(next).status, row.post_commit_status)
    }
    assert.deepEqual(signature(state), row.values)
  })
}
