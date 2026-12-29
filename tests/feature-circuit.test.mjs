import { test } from 'node:test'
import assert from 'node:assert/strict'
import { clampThird, tracePaths, inputs, settings } from '../docs/.vitepress/theme/utils/feature-circuit.mjs'

test('CIR-A retains the residual only on request, including the unchanged coefficient', () => {
  assert.deepEqual(clampThird(10,true), { written:[1,0], change:[0,0], encoded:[.5,0,.1] })
  assert.deepEqual(clampThird(10,false).written,[.56,.08])
  for (const c of settings) {
    const keep = clampThird(c,true)
    const drop = clampThird(c,false)
    assert.deepEqual(keep.written.map((v,i)=>Math.round(100*(v-drop.written[i]))),[44,-8])
  }
})
test('CIR-A re-encodes all three rows after writing', () => {
  assert.deepEqual(clampThird(60,true), { written:[1.3,.4], change:[.3,.4], encoded:[.8,0,.6] })
  assert.deepEqual(clampThird(-40,true).encoded,[.2,0,0])
  assert.deepEqual(clampThird(110,true).encoded,[1.1,.3,1.1])
})
test('CIR-B separates two incoming edges from resetting the source', () => {
  assert.deepEqual([0,1,2,3].map(a=>tracePaths(100,a).y),[0,1,-1,0])
  for (const v of inputs) {
    const original = tracePaths(v,0)
    assert.equal(tracePaths(v,2).b,original.b)
    assert.equal(tracePaths(v,1).y + tracePaths(v,2).y, original.y)
    assert.deepEqual(tracePaths(v,3),tracePaths(0,0))
  }
})
test('CIR-B compensation agrees at just the reference input', () => {
  for (const v of inputs) {
    const { y, compensated } = tracePaths(v,0)
    assert.equal(y, Math.abs(v/100-.5)-.5)
    assert.equal(compensated-y,v/100-1)
  }
  assert.throws(()=>tracePaths(-1,0),RangeError)
  assert.throws(()=>tracePaths(50,4),RangeError)
  assert.throws(()=>clampThird(0,false),RangeError)
  assert.throws(()=>clampThird(10,'false'),RangeError)
})
