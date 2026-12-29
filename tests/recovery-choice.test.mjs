import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { choose, explain, boundaries } from '../docs/.vitepress/theme/utils/recovery-choice.mjs'

const cases=JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/data/recovery-choice.json',import.meta.url),'utf8'))
test('先根据应用状态选动作，不能偷看工具结果',()=>{
  const expected = ['admit','dispatch','query','query','query','query','query','finish','finish','return','query','query','stop']
  assert.deepEqual(Object.values(cases).map(choose),expected)
  for(const row of Object.values(cases)){
    const {phase,profile}=row
    assert.equal(choose({phase,profile}),choose(row))
    assert.ok(explain(row)&&boundaries[row.boundary])
  }
  assert.throws(()=>choose({phase:'unknown',profile:'receipted'}))
  assert.throws(()=>choose({phase:'dispatched',profile:'unknown'}))
})
test('应用看见同样的预留，事后工具入口数和回执不同',()=>{
  const {C03:a,C04:b,C05:c,B01:d,U01:e,O02:f}=cases
  for(const r of [b,c,d,e,f])assert.deepEqual(r.before,a.before)
  assert.deepEqual([a.entries,b.entries,c.entries],[1,2,1])
  assert.deepEqual([a.after[1],c.after[1],d.after[1]],[2,1,1])
  assert.ok(d.tail.includes('receipt_absent')&&!e.tail.includes('receipt_absent'))
  assert.deepEqual([e.cards,f.cards,e.receipts,f.receipts],[1,1,1,0])
  assert.deepEqual([e.after[4],f.after[4],e.after[3],f.after[3]],[0,0,1,0])
  assert.deepEqual(cases.C10.before,cases.C10.after)
})
