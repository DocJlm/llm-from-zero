import test from 'node:test'
import assert from 'node:assert/strict'
import { variants, attentionBudget as budget } from '../docs/.vitepress/theme/utils/attention-budget.mjs'

test('六层编码、六层解码，十八份注意力与十二份前馈矩阵', () => {
  const base = budget('heads', 8)
  assert.deepEqual(base, { heads: 8, key: 64, val: 64, hidden: 2048,
    projection: 1048576, feedForward: 2097152, matrices: 44040192, scores: 1776, legal: 1488 })
  for (const [axis, spec] of Object.entries(variants)) assert.deepEqual(budget(axis, spec.base), base)
})

test('A 组改变分数表的张数，固定四种投影的总宽度', () => {
  for (const h of [1, 4, 8, 16, 32]) {
    const row = budget('heads', h)
    assert.equal(row.key * h, 512)
    assert.equal(row.val * h, 512)
    assert.equal(row.matrices, 44040192)
    assert.equal(row.scores, 222 * h)
    assert.equal(row.legal, 186 * h)
  }
})

test('B 组同时收窄查询和键，值和输出投影不变', () => {
  const row = budget('key', 16)
  assert.equal(row.val, 64)
  assert.equal(row.projection, 655360)
  assert.equal(budget('key', 32).projection, 786432)
  assert.equal(44040192 - row.matrices, 7077888)
  assert.equal(row.scores, 1776)
})

test('C 组只改前馈内宽，分别比基线少或多十二份矩阵差额', () => {
  const row = budget('hidden', 1024)
  assert.equal(row.projection, 1048576)
  assert.equal(44040192 - row.matrices, 12582912)
  assert.equal(budget('hidden', 4096).matrices - 44040192, 25165824)
  assert.equal(row.legal, 1488)
})

test('拒绝不存在的变体、越界和错误类型', () => {
  for (const args of [['toString', 8], ['heads', 2], ['key', '16'], ['hidden', 512], ['heads', NaN]])
    assert.throws(() => budget(...args), RangeError)
})
