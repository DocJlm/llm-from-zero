import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import crypto from 'node:crypto'
import {factorialRecord,randomStateRecord} from '../docs/.vitepress/theme/utils/controlled-comparisons.mjs'
const data=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/controlled-comparisons-examples.json'))
const report=JSON.parse(fs.readFileSync('labs/118-controlled-comparisons/results/reference-v1/execution/report.json'))
test('controlled-comparison viewer keeps recorded arithmetic, RNG paths and input identities',()=>{
  for(const k of ['question','parent','rng'])assert.deepEqual(data[k],report[k])
  assert.deepEqual(data.fixture,JSON.parse(fs.readFileSync(data.sources[0].path)))
  for(const source of data.sources){const b=fs.readFileSync(source.path);assert.equal(b.length,source.bytes);assert.equal(crypto.createHash('sha256').update(b).digest('hex'),source.sha256)}
})
for(const weighting of ['question','parent'])test('factorial viewer preserves '+weighting+' weights and factor-specific contrasts',()=>{
  for(const factor of ['a','b']){
    const r=factorialRecord(data,{weighting,factor}),other=factor==='a'?'b':'a'
    assert.deepEqual(r.cells.map(c=>c.mean),['00','10','01','11'].map(k=>report[weighting].means[k]))
    assert.deepEqual(r.conditional,[0,1].map(i=>report[weighting].contrasts[`${factor}_at_${other}${i}`]))
    assert.equal(r.average,report[weighting].contrasts[`${factor}_balanced_average`])
    assert.equal(r.rows.length,8);assert.deepEqual(r.rows.find(r=>r.id==='Q6').scores,[1,0,1,1])
    assert.equal(r.rows.find(r=>r.id==='Q6').weight,weighting==='question'?'1/8':'1/12')
    assert.equal(r.interaction,weighting==='question'?'1/8':'1/12')
  }
})
for(const organization of ['shared','separate'])test('RNG viewer retains '+organization+' paths without generating values',()=>{
  for(const draws of [2,3]){
    const r=randomStateRecord(data,{organization,draws})
    assert.deepEqual(r.current,report.rng[`${organization}_${draws===2?'two':'three'}_draws`])
    assert.equal(r.same,draws===2||organization==='separate')
    assert.equal(r.independence_claim,false)
    assert.equal(r.current.initialization_draws.length,draws)
  }
})
test('comparison controls return independent copies',()=>{
  const before=JSON.stringify(data)
  factorialRecord(data).result.weights.Q1='99';factorialRecord(data).rows[0].scores[0]=99
  randomStateRecord(data).current.augmentation_draws[0]=99
  assert.equal(JSON.stringify(data),before)
})
test('comparison viewer rejects unrecorded choices',()=>{
  assert.throws(()=>factorialRecord(data,{factor:'c'}),/unsupported_factor/)
  assert.throws(()=>factorialRecord(data,{weighting:'best'}),/unsupported_weighting/)
  assert.throws(()=>randomStateRecord(data,{organization:'global'}),/unsupported_state/)
  assert.throws(()=>randomStateRecord(data,{draws:'3'}),/unsupported_draw_count/)
  assert.throws(()=>randomStateRecord(data,{draws:4}),/unsupported_draw_count/)
})
