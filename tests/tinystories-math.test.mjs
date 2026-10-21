import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import {parameterLedger,normalizedScore,overlapCounts,words} from '../docs/.vitepress/theme/utils/tinystories-math.mjs'
const facts=JSON.parse(fs.readFileSync('labs/125-tinystories-audit/facts-v1.json'))
const actual=JSON.parse(fs.readFileSync('labs/125-tinystories-audit/results/cpu-v1/report.json'))
test('all 14 published configurations agree with saved Python component sums',()=>{
  for(const row of facts.models){
    const ui=parameterLedger(row),py=actual.models.find(r=>r.repository===row.repository)
    assert.equal(ui.total,py.total_unique_parameters)
    assert.equal(ui.fp32Bytes,py.fp32_parameter_payload_bytes)
    assert.equal(ui.maskBytes,py.configured_bool_attention_mask_bytes)
  }
  assert.equal(parameterLedger(facts.models[0],'teaching').total,1071232)
  assert.equal(parameterLedger(facts.models[0]).headDim,4)
  assert.throws(()=>parameterLedger(facts.models[0],'actual-weights'))
})
test('normalization changes comparison position, with empty and zero denominators explicit',()=>{
  assert.equal(normalizedScore(7,3,8).value,.8)
  assert.equal(normalizedScore(7,3,10).value,4/7)
  for(const args of [[7,3,3],[7,4,3],['',3,8],[true,3,8],[NaN,3,8],[Infinity,3,8],[1e308,-1e308,1e308]])assert.equal(normalizedScore(...args).value,null)
  assert.equal(normalizedScore(7,3,6).outside,true)
})
test('membership uses candidate positions while clipped matches spend each reference occurrence',()=>{
  const r=overlapCounts('red boat red boat','red boat',2)
  assert.deepEqual([r.membership,r.clipped,r.denominator],[2,1,3])
  assert.deepEqual(r.rows.map(x=>[x.member,x.clipped]),[[true,true],[false,false],[true,false]])
  assert.deepEqual([overlapCounts('red boat red boat','red boat red boat',2).clipped,overlapCounts('red boat','',2).clipped],[3,0])
})
test('overlap distinguishes no denominator from no matches and respects case and punctuation',()=>{
  assert.equal(overlapCounts('one','one',2).clippedValue,null)
  assert.equal(overlapCounts('red boat','',2).clippedValue,0)
  assert.equal(overlapCounts('Red boat','red boat',2).membership,0)
  assert.equal(overlapCounts('red boat.','red boat',2).membership,0)
  assert.throws(()=>overlapCounts('a','a',0));assert.throws(()=>overlapCounts('a','a',5))
})
test('whitespace definition matches documented Python split edge cases',()=>{
  assert.deepEqual(words(' red\u0085boat\u001c red\u3000boat '),['red','boat','red','boat'])
  assert.deepEqual(words('\ufeffred boat'),['\ufeffred','boat'])
})
