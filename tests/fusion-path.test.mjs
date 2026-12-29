import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { examples, combine, trace } from '../docs/.vitepress/theme/utils/fusion-path.mjs'
const {questions,documents}=JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/data/fusion-path.json',import.meta.url)))
test('a third vote changes the exact total, while a repeated key in one route is invalid',()=>{
  assert.deepEqual(combine(examples,0,true).map(r=>r.sum),['7/3','7/6','1','1'])
  assert.deepEqual(combine(examples,0,true).map(r=>r.id),['T01','T03','T02','T05'])
  assert.throws(()=>combine({lexical:['A','A'],dense:[]},60),RangeError)
})
test('rank smoothing changes the order without changing either list',()=>{
  assert.equal(combine(examples,0)[1].id,'T05')
  assert.equal(combine(examples,1)[1].id,'T03')
  assert.equal(combine(examples,60)[0].sum,'124/3843')
})
test('tracing the same record distinguishes missed candidates and reranking',()=>{
  const {shallow,main}=questions.Q01.budgets
  assert.equal(trace(shallow,'T01').status,'两路都未召回')
  assert.equal(trace(main,'T01').status,'重排后未入选')
  assert.equal(trace(shallow,'T01').score,null)
  assert.equal(trace(questions.Q04.budgets.main,'T01').delivered,2)
})
test('all nine recorded budgets agree with recomputed ranks and final order',()=>{
  for(const q of Object.values(questions)) for(const b of Object.values(q.budgets)){
    assert.deepEqual(combine(b.routes,60).slice(0,b.limits[2]).map(r=>r.id),b.pool)
    assert.deepEqual(b.hits.slice(0,b.limits[3]).map(r=>r.id),b.final)
    for(const id of Object.keys(documents)){
      const row=trace(b,id)
      assert.equal(row.pool!==null,row.score!==null)
      assert.equal(row.delivered!==null,b.final.includes(id))
    }
  }
})
