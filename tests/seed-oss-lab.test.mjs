import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import crypto from 'node:crypto'
import { structures, shapeLedger, selectBudgetCase } from '../docs/.vitepress/theme/utils/seed-oss-lab.mjs'
const read = path => JSON.parse(fs.readFileSync(path, 'utf8'))
const examples = read('docs/.vitepress/theme/data/seed-oss-budget-examples.json')
const observed = read('docs/.vitepress/theme/data/seed-oss-observation.json')
test('SeedOSS explicit query expansion and complete BF16 KV size', () => {
  const x = shapeLedger('official',524288)
  assert.deepEqual([x.q,x.kv,x.sharedQueries,x.wrongHeadDim,x.cacheBytes],[10240,1024,10,64,137438953472])
  assert.equal(shapeLedger('official',131072,4).cacheBytes,x.cacheBytes)
  const small=shapeLedger('teaching',512)
  assert.deepEqual([small.q,small.kv,small.cacheBytes],[64,16,131072])
  assert.throws(()=>shapeLedger('official',512));assert.throws(()=>shapeLedger('official',524288,3))
  assert.ok(Object.isFrozen(structures.official))
})
test('48 scripted cases retain provenance, kind counts and generation caps', () => {
  assert.match(examples.provenance,/scripted_fixture/);assert.equal(examples.cases.length,48)
  for(const c of examples.cases){
    assert.equal(selectBudgetCase(examples.cases,c.mode,c.budget,c.reflection),c)
    assert.equal(c.prefixes.length,c.events.length+1)
    const n=c.prefixes.at(-1).counts
    for(const kind of ['generated','prefill','forced']) assert.equal(n[kind+'_tokens'],c.events.filter(e=>e.kind===kind).length)
    assert.ok(n.generated_tokens<=c.policy.max_new_tokens)
    assert.equal(n.generated_tokens,n.thinking_tokens+n.answer_tokens+n.eos_tokens+n.other_tokens)
    assert.ok(n.reflection_tokens<=n.thinking_tokens)
    if(c.mode==='F')assert.ok(n.thinking_tokens<=c.budget)
    if(c.mode==='H' && c.budget===0){assert.equal(c.events.length,0);assert.equal(c.success,false)}
  }
  assert.throws(()=>selectBudgetCase(examples.cases,'S',5,false))
})
test('zero budget distinguishes prompt prefill and forced answer', () => {
  const s=selectBudgetCase(examples.cases,'S',0,false),f=selectBudgetCase(examples.cases,'F',0,false)
  assert.deepEqual(s.events.slice(0,2).map(e=>[e.token,e.kind]),[['THINK','prefill'],['ENDTHINK','prefill']])
  assert.deepEqual([f.events[0].token,f.events[0].kind],['ANSWER','forced'])
  assert.equal(s.prefixes.at(-1).counts.generated_tokens,5);assert.equal(f.prefixes.at(-1).counts.generated_tokens,4)
  assert.ok(s.success&&f.success)
})
test('script ignores positive soft budget while force preserves unfinished state', () => {
  const soft=selectBudgetCase(examples.cases,'S',3,false),forced=selectBudgetCase(examples.cases,'F',3,false)
  assert.equal(soft.prefixes.at(-1).counts.thinking_tokens,14)
  assert.equal(forced.prefixes.at(-1).counts.thinking_tokens,3)
  assert.equal(forced.prefixes.at(-1).trace_fragment,true);assert.equal(forced.success,true)
  assert.equal(soft.prefixes.at(-1).counts.generated_tokens,19)
})
test('self report is absent or wrong, not silently zero', () => {
  const no=selectBudgetCase(examples.cases,'U',16,false),yes=selectBudgetCase(examples.cases,'U',16,true)
  assert.equal(no.prefixes.at(-1).self_report_max_abs_error,null)
  assert.equal(yes.prefixes.at(-1).self_report_max_abs_error,3)
  assert.equal(yes.prefixes.at(-1).counts.reflection_tokens,3)
  assert.deepEqual(yes.prefixes.at(-1).self_reports,[{claimed_used:2,actual_before_reflect:5,error:-3}])
})
test('H16 truncation preserves failure whereas F16 finishes script answer', () => {
  const h=selectBudgetCase(examples.cases,'H',16,false),f=selectBudgetCase(examples.cases,'F',16,false)
  assert.equal(h.success,false);assert.equal(h.events.at(-1).token,'9');assert.equal(f.success,true)
})
test('actual records remain identical to locked evidence', () => {
  for(const [file,hash] of Object.entries(observed.source_hashes))assert.equal(crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex'),hash)
  assert.deepEqual(observed.conditions,read('labs/158-two-counter/neural-outputs/core-v1/summary.json').conditions)
  assert.equal(observed.conditions.length,13)
  for(const row of observed.conditions)assert.deepEqual([row.successes,row.format_successes,row.denominator],[0,0,16])
})
test('recovery includes the uncommitted forward separately from prefix positions', () => {
  assert.deepEqual(observed.logical_cost,{generated_tokens:528,forced_tokens:3,prefill_tokens:2})
  assert.equal(observed.transactions,529)
  assert.deepEqual(observed.recovery.map(r=>[r.actual_forward_calls,r.actual_input_token_positions,r.prefix_recompute_positions]),[[528,643,0],[528,669,26],[529,790,146]])
})
