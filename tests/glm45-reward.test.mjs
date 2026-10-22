import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import {CASES,rewardAccount,decimal,direction} from '../docs/.vitepress/theme/utils/glm45-reward.mjs'
const reference=JSON.parse(fs.readFileSync(new URL('../research/glm45-formal-v1/ui-reference-v1.json',import.meta.url)))
test('GLM45 browser arithmetic matches 56 real CPU autograd evaluations',()=>{
  assert.equal(reference.states.length,28)
  for(const state of reference.states){
    const actual=rewardAccount(state.id,String(state.theta),state.includeEnvironment)
    assert.equal(actual.valid,true);assert.equal(actual.rewardMean,state.rewardMean);assert.equal(actual.total,state.total)
    for(const mode of ['sequence','token']){
      const cpu=state.cpu[mode]
      for(const [key,field] of [['Gradient','autograd_gradient'],['Objective','objective_before'],['After','theta_after']])
        assert.ok(Math.abs(actual[mode+key]-cpu[field])<1e-12,JSON.stringify({state:state.id,theta:state.theta,mode,key}))
    }
    for(let i=0;i<state.rows.length;i++)for(const key of Object.keys(state.rows[i]))assert.ok(Math.abs(actual.rows[i][key]-state.rows[i][key])<1e-12,key)
  }
})
test('GLM45 unequal lengths can reverse gradients even at zero objective',()=>{
  const a=rewardAccount('length_conflict');assert.equal(a.sequenceObjective,0);assert.ok(Math.abs(a.tokenObjective-Math.log(2)/4)<1e-15)
  assert.equal(a.sequenceGradient,.125);assert.equal(a.tokenGradient,-.0625)
  assert.equal(a.sequenceAfter,.0125);assert.equal(a.tokenAfter,-.00625)
})
test('GLM45 equal rewards and equal lengths separate two mechanisms',()=>{
  for(const id of ['all_zero','all_one']){const a=rewardAccount(id);assert.equal(a.sequenceGradient,0);assert.equal(a.tokenGradient,0)}
  const b=rewardAccount('equal_length');assert.equal(b.sequenceGradient,b.tokenGradient)
  const c=rewardAccount('rewards_swapped');assert.equal(c.sequenceGradient,-.125);assert.equal(c.tokenGradient,.0625)
})
test('GLM45 environment positions leave masked result unchanged but wrong inclusion changes it',()=>{
  const a=rewardAccount('length_conflict'),b=rewardAccount('environment_padding'),c=rewardAccount('environment_padding','0',true)
  for(const k of ['sequenceGradient','tokenGradient','sequenceObjective','tokenObjective'])assert.equal(a[k],b[k])
  assert.equal(b.total,8);assert.equal(c.total,11);assert.equal(c.tokenGradient,-.5);assert.equal(c.sequenceGradient,-31/56)
})
test('GLM45 UI refuses missing and nonfinite inputs without silently substituting zero',()=>{
  for(const theta of ['', ' ', 'NaN', 'Infinity', '9', '-9', '1e2', false, null])assert.equal(rewardAccount('length_conflict',theta).valid,false)
  for(const theta of ['-8','8','.4','0'])assert.equal(rewardAccount('length_conflict',theta).valid,true)
  assert.throws(()=>rewardAccount('missing'),RangeError);assert.throws(()=>rewardAccount('length_conflict','0','yes'),TypeError)
})
test('GLM45 formatting and repeated interactions preserve input identities',()=>{
  const before=JSON.stringify(CASES);rewardAccount('environment_padding','.4',true);assert.equal(JSON.stringify(CASES),before)
  assert.equal(decimal(-1e-15),'0');assert.equal(decimal(.125),'0.125');assert.equal(decimal(-31/56),'-0.553571')
  assert.equal(direction(-.0625),'减小参数 ↓');assert.equal(direction(0),'保持不变')
})
