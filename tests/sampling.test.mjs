import test from 'node:test'
import assert from 'node:assert/strict'
import { filterProbabilities, selectInterval } from '../docs/.vitepress/theme/utils/sampling.mjs'
const input = [.5, .25, .15, .1]
test('sampling temperature and ordered filters agree with hand calculation', () => {
  const squared = filterProbabilities(input, .5).final
  for (let i = 0; i < 4; i++) assert.ok(Math.abs(squared[i] - input[i] ** 2 / .345) < 1e-12)
  assert.deepEqual(filterProbabilities(input, 1, 2, .6).final, [1, 0, 0, 0])
  assert.deepEqual(filterProbabilities(input, 1, 0, .6).final, [2/3, 1/3, 0, 0])
  const tied = filterProbabilities([.4, .3, .3], 1, 2).final
  for (let i = 0; i < 3; i++) assert.ok(Math.abs(tied[i] - [.4, .3, .3][i]) < 1e-12)
  assert.equal(tied.filter(p => p > 0).length, 3)
})
test('sampling interval boundaries never select excluded candidates', () => {
  for (const [draw, expected] of [[0,0],[.5,1],[.62,1],[.75,2],[.99,3]]) assert.equal(selectInterval(input,draw),expected)
  assert.equal(selectInterval([0,.5,0,.5],0),1)
  assert.equal(selectInterval([0,.5,0,.5],.5),3)
  for (const bad of [-.1,1,NaN]) assert.throws(() => selectInterval(input,bad), RangeError)
})
test('all visible settings leave a finite probability distribution', () => {
  for (const t of [.5,1,2]) for (const k of [0,1,2,3,4]) for (const p of [1,.9,.75,.6,.5]) {
    const q = filterProbabilities(input,t,k,p).final
    assert.ok(Math.abs(q.reduce((a,b)=>a+b,0)-1)<1e-12)
    assert.ok(q.every(x=>Number.isFinite(x)&&x>=0))
    assert.ok(q[selectInterval(q,.62)]>0)
  }
})
