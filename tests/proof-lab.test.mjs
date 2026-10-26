import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import { budgetRun, budgetRuns, budgetView, proofCases, proofTrace, proofView } from '../docs/.vitepress/theme/utils/proof-lab.mjs'
const oracle=JSON.parse(fs.readFileSync(new URL('../research/seed-prover-formal-v1/python-oracles.json',import.meta.url)))
test('seven proof paths agree with the independent Python evidence checker',()=>{
 for(const expected of oracle.proof_cases){
  const actual=proofTrace(expected.id)
  assert.deepEqual(actual.verdict,expected.verdict)
  assert.deepEqual(actual.trace.map(({stage,code,status,known})=>({stage,code,status,known})),expected.trace)
 }
})
test('all 26 proof states withhold a final verdict until the actual last check',()=>{
 let count=0
 for(const expected of oracle.proof_cases)for(let cursor=0;cursor<=expected.trace.length;cursor++){
  const view=proofView(expected.id,cursor);count++
  assert.equal(view.status,cursor===expected.trace.length?expected.verdict.status:'pending')
  assert.deepEqual(view.known,cursor?expected.trace[cursor-1].known:['A'])
 }
 assert.equal(count,26)
})
test('a rehashed target conceptually still needs the right conclusion; caches cannot cycle or rewrite proved prefixes',()=>{
 assert.equal(proofTrace('wrong-target').verdict.code,'wrong_target')
 assert.equal(proofTrace('cycle').verdict.code,'unproved_or_cyclic_lemma')
 assert.equal(proofTrace('changed-prefix').verdict.code,'changed_proven_prefix')
 assert.equal(proofTrace('cache').verdict.accepted,true)
 assert.equal(proofTrace('countermodel').verdict.status,'countermodel')
})
test('all 412 prefixes of 48 actual search ledgers agree with Python totals and phase accounts',()=>{
 assert.equal(budgetRuns.length,48);assert.equal(oracle.budget_prefixes.length,412)
 for(const expected of oracle.budget_prefixes){
  const [target,strategy,preset]=expected.id.split('/'),run=budgetRun(target,strategy,preset)
  const view=budgetView(run,expected.cursor)
  assert.deepEqual(view.spent,expected.spent);assert.deepEqual(view.phases,expected.phases)
  assert.equal(view.status,expected.status)
  for(const key of Object.keys(view.remaining))assert.equal(view.remaining[key],run.ledger.limits[key]-expected.spent[key])
 }
})
test('late verifier exhaustion retains the submitted candidate cost and returns unknown',()=>{
 const run=budgetRun('D','forward','no-verifier'),view=budgetView(run,run.ledger.events.length)
 assert.equal(view.spent.candidates,1);assert.equal(view.spent.verifier_calls,0)
 assert.equal(view.status,'unknown');assert.equal(view.current.accepted,false)
 const decomposed=budgetRun('D','lemmas','standard'),last=budgetView(decomposed,decomposed.ledger.events.length)
 assert.equal(last.phase,'final-root');assert(last.spent.candidates>last.phaseSpent.candidates)
 assert.equal(last.status,'proof')
})
test('invalid selectors, cursors and tampered ledger arithmetic are rejected',()=>{
 assert.throws(()=>proofTrace('invented'),RangeError)
 assert.throws(()=>budgetRun('D','invented','standard'),RangeError)
 for(const cursor of [-1,1000,0.5,NaN,true,'1']){
  assert.throws(()=>proofView('direct',cursor),RangeError)
  assert.throws(()=>budgetView(budgetRun('D','forward','standard'),cursor),RangeError)
 }
 for(const mutate of [
  r=>{r.ledger.limits.candidates=true},
  r=>{r.ledger.spent.candidates++},
  r=>{r.ledger.events[0].seq=99},
  r=>{r.ledger.events[0].delta.node_expansions=true},
  r=>{r.ledger.events[0].phase='__proto__'},
  r=>{r.ledger.events[0].delta.node_expansions=10000},
 ]){
  const row=structuredClone(budgetRun('D','forward','standard'));mutate(row)
  assert.throws(()=>budgetView(row,row.ledger.events.length))
 }
})
test('views preserve the fixed proof fixtures and run records',()=>{
 const before=JSON.stringify({proofCases,budgetRuns})
 for(const c of proofCases){const trace=proofTrace(c.id);proofView(c.id,trace.trace.length)}
 for(const run of budgetRuns)budgetView(run,run.ledger.events.length)
 assert.equal(JSON.stringify({proofCases,budgetRuns}),before)
})
