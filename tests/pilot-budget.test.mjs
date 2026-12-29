import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { pilotBudget, proportion } from '../docs/.vitepress/theme/utils/pilot-budget.mjs'

const { cases } = JSON.parse(readFileSync(new URL('../research/first-edition-review/part11j-goals-20261229-labs.json', import.meta.url)))
test('同一预算下的平分、按提示和错分都与独立无放回枚举一致', () => {
  assert.equal(cases.length, 6)
  for (const [total, mode, ...expected] of cases) {
    const r = pilotBudget(total, mode)
    assert.equal(r.pilots + r.cards + r.tables, total)
    assert.deepEqual([r.pilots, r.cards, r.tables, proportion(r.cardWins, 6),
      proportion(r.tableWins, 6), proportion(r.wins, 12)], expected)
  }
})
test('不支持的预算和模式需要另立规则', () => {
  for (const args of [[4,'even'], [7,'hint'], [8,'other'], ['8','even']]) {
    assert.throws(() => pilotBudget(...args), RangeError)
  }
})
