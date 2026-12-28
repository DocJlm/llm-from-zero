import { test } from 'node:test'
import assert from 'node:assert/strict'
import { experiments, overlapRange, pairedCounts } from '../docs/.vitepress/theme/utils/phi-pairing.mjs'

// Table 3 in arXiv:2306.11644v2. Percentages in tenths, in the order
// original/pruned for similar, non-similar and all tasks.
const printed = [
  ['0.95', 71, 817,746,269,323,506,506],
  ['0.90', 93, 634,516,338,366,506,451],
  ['0.85',106, 623,528,293,345,506,463],
  ['0.80',116, 595,526,292,271,506,451]
]
test('both partitions and totals reproduce the printed Phi pass rates', () => {
  assert.equal(experiments.length,printed.length)
  for (const [i,{threshold,groups}] of experiments.entries()) {
    const [tau,similar,...rates]=printed[i]
    assert.equal(tau,threshold)
    assert.deepEqual(groups.map(g=>g[0]),[similar,164-similar])
    const totals = groups[0].map((a,k)=>a+groups[1][k])
    for (const [n,a,b] of [...groups,totals]) {
      for (const value of [a,b]) {
        const target = rates.shift()
        const fits = Array.from({length:n+1},(_,k)=>k).filter(k=>2*Math.abs(k*1000-n*target)<=n)
        assert.deepEqual(fits,[value])
      }
    }
    assert.equal(rates.length,0)
  }
})

function feasible(group) {
  const [n,a,b]=group
  const allowed=[]
  for (let lost=0;lost<=a;lost++) {
    const both=a-lost
    const gained=b-both
    const neither=n-a-gained
    if (gained<0||neither<0) continue
    const expected={both,lost,gained,neither,changes:lost+gained}
    assert.deepEqual(pairedCounts(group,both),expected)
    allowed.push(expected)
  }
  const {min,max}=overlapRange(group)
  assert.deepEqual(allowed.map(r=>r.both),Array.from({length:max-min+1},(_,k)=>max-k))
  for (const v of [min-1,max+1,min+0.5,NaN]) assert.throws(()=>pairedCounts(group,v),RangeError)
  return allowed
}

test('two group sliders cover all feasible pass/fail tables with no fictitious overlap', () => {
  for (const {threshold,groups} of experiments) {
    const [near,other]=groups.map(feasible)
    const totals=new Set()
    for (const a of near) for(const b of other) {
      assert.equal(a.lost+b.lost-a.gained-b.gained,groups.reduce((s,g)=>s+g[1]-g[2],0))
      totals.add(a.changes+b.changes)
    }
    if(threshold==='0.95') {
      assert.equal(near.length*other.length,364)
      assert.deepEqual([...totals].sort((a,b)=>a-b),Array.from({length:39},(_,i)=>10+i*2))
    }
  }
})

test('zero and full overlap also work for empty or unanimous groups',()=>{
  for(const group of [[0,0,0],[8,8,8],[8,0,7],[8,8,0],[8,4,4]]) feasible(group)
})
