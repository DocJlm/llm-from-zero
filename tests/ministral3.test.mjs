import test from 'node:test'
import assert from 'node:assert/strict'
import { layerOrderState, cascadeState } from '../docs/.vitepress/theme/utils/ministral3.mjs'
test('layer selection preserves network order across 294 finite inputs', () => {
  let checked = 0
  for (let x = -3; x <= 3; x++) for (let y = -3; y <= 3; y++) for (const inverse of [false, true]) for (const keep of [1, 2, 3]) {
    const s = layerOrderState(x, y, keep, inverse)
    const expected = inverse ? [[2*x,y],[2*x+4*y,y],[2*x+4*y,x+3*y]][keep-1] : [[x,x+y],[x+2*y,x+3*y],[2*x+4*y,x+3*y]][keep-1]
    assert.deepEqual(s.correct.output, expected); checked++
  }
  assert.equal(checked, 294)
})
test('importance order changes functions, including coincident outputs', () => {
  assert.deepEqual(layerOrderState().wrong.output,[7,3])
  assert.deepEqual(layerOrderState().correct.output,[5,7])
  assert.deepEqual(layerOrderState(1,2,3,true).wrong.output,[6,8])
  assert.equal(layerOrderState(0,0).sameOutput,true)
  assert.equal(layerOrderState(0,0).sameOrder,false)
  assert.equal(layerOrderState(1,2,1).sameOrder,true)
  assert.notDeepEqual(layerOrderState(0,1).wrong.output,layerOrderState(0,1).correct.output)
})
test('cascade source is distinct from frozen teacher and budgets include prior stage', () => {
  for (const target of ['medium','small']) for (const path of ['cascade','direct']) for (const wrong of [false,true]) {
    const s=cascadeState(target,path,wrong), cascaded=target==='small'&&path==='cascade'
    assert.equal(s.source,cascaded?'medium-recovered':'teacher-fixed')
    assert.equal(s.teacher,wrong&&cascaded?'medium-recovered':'teacher-fixed')
    assert.equal(s.studentSteps,cascaded?4000:2000)
    assert.equal(s.teacherSteps,5000)
  }
})
test('controls reject non-finite, fractional, boolean and unknown states', () => {
  for (const x of [NaN,Infinity,4,-4,1.5,true]) assert.throws(()=>layerOrderState(x,0))
  assert.throws(()=>layerOrderState(1,2,0));assert.throws(()=>layerOrderState(1,2,2,'false'))
  assert.throws(()=>cascadeState('tiny'));assert.throws(()=>cascadeState('small','next'));assert.throws(()=>cascadeState('small','direct',1))
})
