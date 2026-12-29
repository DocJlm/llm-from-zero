import { test } from 'node:test'
import assert from 'node:assert/strict'
import { evidenceCoverage as show } from '../docs/.vitepress/theme/utils/evidence-coverage.mjs'

test('two subsets of size five can have different support and bounds', () => {
  const a=show([true,true,true,true,true,false])
  const b=show([true,true,true,false,true,true])
  assert.equal(a.coverage,b.coverage)
  assert.equal(a.range,'4 / 6 至 5 / 6')
  assert.equal(b.range,'3 / 6 至 4 / 6')
  assert.equal(a.support,'4 / 5')
  assert.equal(b.support,'3 / 5')
})
test('a completed negative decision is not pending', () => {
  const empty=show(Array(6).fill(false))
  assert.equal(empty.support,'未定义')
  assert.equal(empty.range,'0 / 6 至 6 / 6')
  const all=show(Array(6).fill(true))
  assert.equal(all.range,'4 / 6')
  assert.equal(all.pending,0)
  assert.equal(all.insufficient,2)
})
test('invalid flags and missing rows have no default grade', () => {
  for (const bad of [[],Array(6),Array(6).fill(0),null]) assert.throws(()=>show(bad),RangeError)
})
