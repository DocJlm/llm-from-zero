import { test } from 'node:test'
import assert from 'node:assert/strict'
import { maskSuffixes } from '../docs/.vitepress/theme/utils/suffix-mask.mjs'

test('normalization excludes banana but retains both legal values',()=>{
  const {mass,rows}=maskSuffixes('')
  assert.equal(mass,.5)
  assert.deepEqual(rows.map(r=>r.probability),[.6,.4,0])
})
test('a legal suffix is not a standalone field value',()=>{
  const {mass,rows}=maskSuffixes('un')
  assert.equal(mass,.2)
  assert.deepEqual(rows.map(r=>r.probability),[0,1,0])
  assert.equal(JSON.parse(rows[1].text).batch_status,'unknown')
})
test('an empty intersection cannot be sampled or silently normalized',()=>{
  for(const p of ['','un','k']) for(const filter of [true,false]){
    const {rows,mass}=maskSuffixes(p,filter)
    for(const row of rows) {
      const value=JSON.parse(row.text).batch_status
      assert.equal(row.grammatical,['known','unknown'].includes(value))
      assert.equal(row.accepted,row.grammatical && (!filter||row.prior===.5))
    }
    if(filter||p==='k'){
      assert.equal(mass,0)
      assert.ok(rows.every(r=>r.probability===null))
    } else assert.equal(rows.reduce((a,r)=>a+r.probability,0),1)
  }
  assert.throws(()=>maskSuffixes('other'),RangeError)
})
