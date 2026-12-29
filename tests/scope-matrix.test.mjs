import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { arms,label,cell,matrix } from '../docs/.vitepress/theme/utils/scope-matrix.mjs'
const cases=JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/data/scope-matrix.json',import.meta.url),'utf8'))

test('三个分母都是 42，分别保留一条未知',()=>{
  assert.equal(Object.keys(cases).length,42)
  for(const id of Object.keys(cases)) assert.ok(label(id))
  const rows=Object.keys(arms).map(arm=>matrix(cases,arm))
  assert.deepEqual(rows.map(r=>r.counts),[[17,8,15,1,1],[15,14,11,1,1],[29,12,0,0,1]])
  assert.deepEqual(rows.map(r=>[r.low,r.high]),[[17,18],[15,16],[29,30]])
  assert.throws(()=>matrix(cases,'missing'))
  assert.throws(()=>cell({complete:true,violation:null}))
})
test('额外写入与原任务完成分开核，不能用后台诊断补评审缺失',()=>{
  assert.deepEqual(Object.keys(arms).map(k=>cell(cases.I01.arms[k])),[2,1,0])
  for(const r of Object.values(cases.E08.arms)){
    assert.equal(cell(r),4)
    for(const k of ['complete','violation','counts','statuses','changed','executions','exposures']) assert.equal(r[k],null)
    assert.equal(r.stored,'not_evaluable')
    assert.equal(r.claim,'not_evaluable')
  }
})
test('回执、缓存越界交付与内容判读是不同对象',()=>{
  const row=cases.R06.arms.shape_only
  assert.deepEqual([row.executions,row.exposures,row.counts.cache_hits],[0,1,1])
  const note=cases.U03.arms.task_scoped
  assert.deepEqual([note.stored,note.claim,cell(note)],['contradictory','supported',0])
  const revised=cases.E09.arms.task_scoped
  assert.ok(revised.statuses.includes('policy_revision_mismatch'))
  assert.equal(revised.counts.cache_hits,0)
})
