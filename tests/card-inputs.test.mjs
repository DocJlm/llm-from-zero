import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { compareRequests } from '../docs/.vitepress/theme/utils/card-inputs.mjs'

const { task, rows } = JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/data/card-inputs.json', import.meta.url)))

test('一次只改一项才能分辨查卡时沿用了哪个旧值', () => {
  assert.equal(task, 'TOOLS-C01')
  const expected = [
    ['C01', 'card-v1', [0, 0, 0, 0]],
    ['C02', 'card-v1', [0, 2, 0, 2]],
    ['C01', 'card-v2', [0, 0, 1, 1]],
    ['C02', 'card-v2', [0, 2, 1, 3]],
  ]
  const snapshot = structuredClone(rows)
  for (const [card, version, indices] of expected) {
    const actual = compareRequests([...rows].reverse(), card, version)
    assert.deepEqual(actual.map(x => x.proposal_sha256), indices.map(i => rows[i].proposal_sha256))
    assert.deepEqual(actual.map(x => x.label), ['固定两项', '只传卡号', '只传版本', '传入两项'])
    for (const x of actual) {
      assert.equal(x.ignored.includes('卡号'), x.card_id !== card)
      assert.equal(x.ignored.includes('版本'), x.version !== version)
    }
  }
  assert.deepEqual(rows, snapshot)
})

test('两项都不合要求时先拒绝卡号，拒绝前没有访问课程卡', () => {
  const items = compareRequests(rows, 'C02', 'card-v2')
  assert.deepEqual(items.map(x => x.code), ['ok', 'task_card_not_allowed', 'task_version_mismatch', 'task_card_not_allowed'])
  assert.deepEqual(items.map(x => x.reason), ['查到 C01', '卡号越界', '版本不符', '卡号越界'])
  assert.deepEqual(items.map(x => x.calls), [1, 0, 0, 0])
  assert.deepEqual(items.map(x => x.status), ['succeeded', 'not_started', 'not_started', 'not_started'])
  assert.deepEqual(items.map(x => x.source), ['course-card:C01@card-v1', null, null, null])
  assert.equal(new Set(items.map(x => x.proposal_sha256)).size, 4)
})

test('拒绝超出练习的输入，缺记录或多记录都不猜一个结果', () => {
  for (const [c, v] of [['C03', 'card-v1'], ['C01', 'card-v3'], [null, null]]) {
    assert.throws(() => compareRequests(rows, c, v), RangeError)
  }
  for (const bad of [rows.slice(1), rows.concat(rows[0])]) {
    assert.throws(() => compareRequests(bad, 'C02', 'card-v2'), /唯一/)
  }
})
