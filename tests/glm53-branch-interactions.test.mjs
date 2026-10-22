import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import {indexPoolState} from '../docs/.vitepress/theme/utils/index-pool.mjs'
import {actionCredit,gae} from '../docs/.vitepress/theme/utils/action-credit.mjs'
import {idealMix,finiteMix,dynamicMix} from '../docs/.vitepress/theme/utils/mhc-mixing.mjs'
const reference=JSON.parse(fs.readFileSync(new URL('./fixtures/glm53-branch-ui.json',import.meta.url)))
const near=(a,b,epsilon=1e-10)=>assert.ok(Math.abs(a-b)<=epsilon,String(a)+' != '+b)
test('IndexPool: all 64 teaching states agree with original Python positions, pools and mass',()=>{
 for(const r of reference.index){
  const got=indexPoolState(r.input)
  assert.deepEqual(got.selected,r.selected);assert.deepEqual(got.tail,r.tail);assert.deepEqual(got.chosen,r.chosen)
  near(got.recall,r.recall);near(got.mass,r.mass)
  for(const g of r.visible_pools)near(got.groups[g.id].score,g.score)
  assert.ok(got.selected.every(x=>x<r.input.visible+r.input.leftPad&&x>=r.input.leftPad))
 }
})
test('Action-chain GAE: 324 exact-Fraction references cover inserted observations, endpoints and bootstrap',()=>{
 for(const r of reference.credit){
  const got=actionCredit(r.input)
  got.correct.advantage.forEach((v,i)=>near(v,r.correct[i]));got.wrong.forEach((v,i)=>near(v,r.wrong[i]))
  near(got.error,r.error);near(got.correct.deltas[0],r.correctDelta);near(got.trace[0].wrongDelta,r.wrongDelta)
  near(got.nextActionDiscount,r.discount);near(got.wrongNextActionDiscount,r.wrongDiscount)
 }
})
test('Ideal residual mixing: 48 rational references preserve mean and can erase differences',()=>{
 for(const r of reference.ideal){const got=idealMix(r.p,r.depth,r.input);got.output.forEach((v,i)=>near(v,r.output[i]));near(got.meanOut,r.mean);near(got.energyOut,r.energy);near(got.norm,1)}
 assert.deepEqual(idealMix(.5,1,[1,-1]).output,[0,0])
})
test('Finite normalization: 20 stored CPU cases preserve order and epsilon distinctions',()=>{
 for(const r of reference.finite){
  const got=finiteMix(r.steps,r.order,r.epsilon)
  got.matrix.forEach((row,i)=>row.forEach((v,j)=>near(v,r.matrix[i][j])))
  near(got.rowError,r.rowError);near(got.columnError,r.columnError);near(got.norm,r.norm)
 }
 assert.ok(finiteMix(20).columnError>.02);assert.ok(finiteMix(20).norm>1)
})
test('Input-dependent routing: Jacobian includes coefficient derivatives',()=>{
 for(const r of reference.dynamic){
  const got=dynamicMix(r.k);near(got.jacobianNorm,r.norm);assert.deepEqual(got.jacobian,r.jacobian)
  const f=x=>{const p=1/(1+Math.exp(-r.k*(x[0]-x[1]-1)));return [p*x[0]+(1-p)*x[1],(1-p)*x[0]+p*x[1]]}
  for(let j=0;j<2;j++){const plus=[1,0],minus=[1,0];plus[j]+=1e-6;minus[j]-=1e-6;const a=f(plus),b=f(minus);for(let i=0;i<2;i++)near((a[i]-b[i])/2e-6,got.jacobian[i][j],1e-7)}
 }
 near(dynamicMix(10).norm,1);near(dynamicMix(10).jacobianNorm,5)
})
test('Invalid interaction configurations fail explicitly instead of silently changing inputs',()=>{
 for(const args of [{visible:0},{visible:9},{query:0},{leftPad:1},{weighted:'true'}])assert.throws(()=>indexPoolState(args),RangeError)
 for(const args of [{gamma:1.1},{lambda:-1},{observations:1.5},{observations:5},{observationValue:NaN}])assert.throws(()=>actionCredit(args),RangeError)
 assert.throws(()=>gae([],[],1,.9),RangeError)
 assert.throws(()=>idealMix(-.1),RangeError);assert.throws(()=>idealMix(.5,9),RangeError)
 assert.throws(()=>finiteMix(0),RangeError);assert.throws(()=>finiteMix(20,'wrong'),RangeError)
 assert.throws(()=>dynamicMix(Infinity),RangeError)
})
