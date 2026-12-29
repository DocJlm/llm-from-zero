import { test } from 'node:test'
import assert from 'node:assert/strict'
import { filterCoverage as count } from '../docs/.vitepress/theme/utils/filter-coverage.mjs'

test('one element can reveal a missing zero but cannot reveal a sorting bug', () => {
  assert.deepEqual(count(0),{legal:1,noZero:1,increasing:1})
  assert.deepEqual(count(1),{legal:7,noZero:6,increasing:7})
  assert.deepEqual(count(2),{legal:49,noZero:36,increasing:39})
})
test('lengths zero through eight cover the finite contract', () => {
  const choose = (n,k) => k===0 ? 1 : choose(n-1,k-1)*n/k
  let sum=0
  for(let n=0;n<=8;n++) {
    const row=count(n)
    sum+=row.legal
    let good=0
    for(let k=0;k<=Math.min(n,4);k++) good+=choose(n,k)*choose(4,k)*3**(n-k)
    assert.equal(row.increasing,good)
    assert.equal(row.noZero,6**n)
  }
  assert.equal(sum,6725601)
})
test('unlisted lengths stay outside the task', () => {
  for(const n of [false,-1,1.5,9,'2']) assert.throws(()=>count(n),RangeError)
})
