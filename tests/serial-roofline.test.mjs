import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { capacities, bandwidths, serialRoofline, ms } from '../docs/.vitepress/theme/utils/serial-roofline.mjs'

const { cases } = JSON.parse(readFileSync(new URL('../research/first-edition-review/part12c-goals-20261229-labs.json', import.meta.url)))
test('四项执行时间与分段和合并的两条下界均吻合独立分数计算', () => {
  assert.equal(cases.length, capacities.length * bandwidths.length)
  for (const [p,b,...expected] of cases) {
    const result = serialRoofline(p,b)
    const [a,z] = result.rows
    assert.deepEqual([a.compute,a.transfer,z.compute,z.transfer,result.serial,result.pooled,result.gap],expected)
    const difference = Math.min(Math.max(0,a.transfer - a.compute),Math.max(0,z.compute - z.transfer))
    assert.equal(result.gap,difference)
  }
})
test('两段受同一类约束时，合并不会损失下界', () => {
  assert.equal(ms(serialRoofline(2,100).gap), '0.9 ms')
  for (const [p,b] of [[8,25],[0.5,400]]) assert.equal(serialRoofline(p,b).gap,0)
  for (const [p,b] of [[0,100],[1,NaN],['2',100]]) assert.throws(()=>serialRoofline(p,b),RangeError)
})
