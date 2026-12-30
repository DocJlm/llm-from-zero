import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readInput,skippedInputs} from './support/sparse-inputs.mjs'
import {createHash} from 'node:crypto'

const sparse = skippedInputs([
  'labs/121-small-lm-project/results/ddp-cpu-v2',
  'docs/public/labs/121-small-lm-project/small-lm-project-v3.zip',
  'docs/public/labs/cpu-pair/cpu-pair.zip'
], path => path.endsWith('.pt') || path.endsWith('.zip'))
const read = file => readInput(file,sparse)
const json = file => JSON.parse(read(file))
const digest = file => createHash('sha256').update(read(file)).digest('hex')
const lab = 'labs/121-small-lm-project/'
const run = lab+'results/ddp-cpu-v2/'
const ev = 'research/first-edition-review/part17-lab121-'
const trace = json('docs/.vitepress/theme/data/cpu-pair.json')
const audit = json(run+'audit.json')

test('Lab121 checked inputs, complete archive membership and fixed V3 identity',()=>{
  const compare = json(ev+'compare.json')
  assert.equal(trace.comparison_sha256,digest(ev+'compare.json'))
  assert.equal(compare.controller,digest(lab+'run_cpu_pair.py'))
  assert.equal(compare.comparison,digest(ev+'compare.py'))
  for (const [name,sha] of Object.entries(compare.inputs)) assert.equal(digest(run+name),sha)
  const stage = json(run+'stage.json')
  const v3 = 'labs/121-small-lm-project/small-lm-project-v3.zip'
  const revision = json('research/first-edition-review/reader-paths-20261214.json').archives[v3]
  assert.equal(stage.v3,revision.original)
  assert.equal(revision.reader,digest('docs/public/'+v3))
  assert.notEqual(revision.reader,stage.v3)
  for (const name of Object.keys(stage.from_v3)) assert.ok(!revision.edited[lab+name])
  for (const [name,sha] of Object.entries(stage.from_v3)) assert.equal(digest(lab+name),sha)
  const index = json(ev+'bundle.json')
  assert.equal(index.sha256,digest(index.archive))
  assert.equal(Object.keys(index.members).length,41)
  for (const [name,sha] of Object.entries(index.members)) {
    assert.ok(!name.endsWith('.pt'))
    if(name!=='START.txt')assert.equal(digest(name),sha)
  }
  assert.deepEqual(trace,json(lab+'trace.json'))
})

test('Lab121 earned 512 target presentations across runs but only 256 per path',()=>{
  const rows = ['continuous','prefix','resumed'].map(name=>json(run+name+'/run.json'))
  assert.deepEqual(rows.map(r=>[r.start_update,r.new_updates,r.new_target_presentations]),[[0,4,256],[0,2,128],[2,2,128]])
  assert.equal(rows.reduce((n,r)=>n+r.new_target_presentations,0),512)
  for (const r of rows){
    assert.equal(r.identity.world_size,2)
    assert.equal(r.identity.backend,'gloo')
    assert.equal(r.identity.purpose,'engineering')
    assert.equal(r.GPU_used,false)
    assert.deepEqual(r.history,trace.history.slice(0,r.completed_updates))
  }
  assert.equal(audit.passed,true)
  assert.deepEqual(trace.gradient,audit.first_gradient_max_abs)
})

test('Lab121 sampler reset goes back to step one, restored samples continue by rank',()=>{
  assert.deepEqual(trace.records,json(ev+'compare.json').records)
  for(const [i,row] of trace.records.entries()){
    assert.equal(row.step,[2,4][i])
    assert.equal(row.continuous_sha256===row.other_sha256,i===0)
    assert.equal(row.changed_members.length,2*i)
    assert.equal(Object.keys(row.equal).length,9)
    assert.ok(Object.values(row.equal).every(Boolean))
    assert.deepEqual(row.samples.map(s=>s.rank),[0,1])
    for(const s of row.samples){
      assert.deepEqual(s.reset,trace.history[0].window_starts_by_rank[s.rank])
      assert.notDeepEqual(s.reset,s.restored)
      if(i===0)assert.deepEqual(s.restored,trace.history[2].window_starts_by_rank[s.rank])
      else assert.deepEqual(s.restored[0],audit.next_starts_by_rank[s.rank])
    }
  }
})
