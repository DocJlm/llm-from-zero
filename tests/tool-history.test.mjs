import assert from 'node:assert/strict'
import test from 'node:test'
import { readFileSync } from 'node:fs'
import { explainEvent, reasons } from '../docs/.vitepress/theme/utils/tool-history.mjs'
const runs=JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/data/tool-history.json', import.meta.url),'utf8'))
const events=runs.flatMap(run=>run.events)

test('every proposal, including skipped ones, is accounted for',()=>{
  assert.equal(runs.length,35)
  assert.equal(events.length,73)
  assert.deepEqual(new Set(events.map(e=>e.code)),new Set(Object.keys(reasons)))
  for (const e of events) assert.ok(explainEvent(e))
  assert.throws(()=>explainEvent({code:'missing'}))
  for (const r of runs) {
    let counts=[0,0,0,0,0,0,0]
    for(const e of r.events) {
      assert.deepEqual(e.before,counts)
      if (e.code==='not_processed') assert.deepEqual(e.after,e.before)
      e.after.forEach((v,i)=>assert.ok(v>=counts[i]))
      counts=e.after
    }
  }
})
test('replays use the earlier execution, with no new invocation',()=>{
  const reused=events.filter(e=>e.reuse!==null)
  assert.equal(reused.length,2)
  for(const r of runs) for(const e of r.events) if(e.reuse!==null){
    assert.equal(e.identity,r.events[e.reuse-1].identity)
    assert.equal(e.before[2],e.after[2])
    assert.match(explainEvent(e),/没有重新执行/)
  }
  assert.notEqual(runs.at(-1).events[0].identity,runs.at(-2).events[0].identity)
})
test('a normal tool return need not have become available to the app',()=>{
  const unknown=events.filter(e=>e.execution==='unknown')
  assert.equal(unknown.length,3)
  for(const e of unknown) {
    assert.equal(e.after[3]-e.before[3],1)
    assert.equal(e.after[4],e.before[4])
  }
  assert.deepEqual(runs.reduce((sum,r)=>sum.map((v,i)=>v+r.events.at(-1).after[i]),[0,0,0,0,0,0]),[60,32,31,29,26,2])
})
