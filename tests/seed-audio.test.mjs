import test from 'node:test'
import assert from 'node:assert/strict'
import { contextEvidence, interpretationTrace, timeReward, rewardChoices, lagReward, adaptiveKL } from '../docs/.vitepress/theme/utils/seed-audio.mjs'
const close=(a,b)=>assert(Math.abs(a-b)<1e-12,`${a} != ${b}`)
test('context mixing conserves probability and acoustic pruning can change the winner',()=>{
  const r=contextEvidence(9,.05);assert.equal(r.before,'星核');assert.equal(r.after,'星禾');close(r.mass,1)
  assert.deepEqual(r.rows.map(x=>x.allowed),[true,true,false]);close(r.rows[1].joint,.199)
  assert.equal(contextEvidence(0,0).after,'星河');assert.equal(contextEvidence(9,.9).after,null)
  assert.equal(contextEvidence(9,.01).after,'星核')
})
test('all slider alpha and thresholds preserve original probabilities after pruning',()=>{
  for(let a=0;a<=20;a++)for(let t=0;t<=100;t++){
    const r=contextEvidence(a,t/100);close(r.mass,1)
    assert(r.after===null||r.rows.some(x=>x.allowed&&x.label===r.after))
    r.rows.forEach((x,i)=>close(x.joint,([.8,.19,.01][i]+a*[.1,.2,.7][i])/(1+a)))
  }
})
test('strict source boundary and stable commit preserve identity over time',()=>{
  for(const policy of ['stable','late-tail','omit']){
    let prior=[]
    for(let t=0;t<=18;t++){
      const r=interpretationTrace(t,policy),ids=r.rows.filter(x=>x.committed).map(x=>x.id)
      assert(prior.every(id=>ids.includes(id)));assert(r.rows.every(x=>!x.committed||x.completeInput));prior=ids
    }
  }
  assert.equal(interpretationTrace(2,'stable').rows[0].completeInput,false)
  assert.equal(interpretationTrace(3,'stable').firstStable,3)
})
test('same first stable output does not imply same complete lag or coverage',()=>{
  const a=interpretationTrace(18,'stable'),b=interpretationTrace(18,'late-tail'),c=interpretationTrace(18,'omit')
  assert.equal(a.firstStable,b.firstStable);assert.equal(a.firstStable,c.firstStable)
  assert.equal(a.fullMeanLag,1);close(b.fullMeanLag,11/3)
  assert.equal(c.coverage,2);assert.equal(c.fullMeanLag,null);assert.equal(c.coveredMeanLag,1)
  assert.equal(interpretationTrace(0,'stable').firstStable,null)
})
test('one-sided time reward is flat for shorter outputs and bounded after clipping',()=>{
  assert.deepEqual([0,.5,1,1.25,1.5,2,3].map(x=>timeReward(x,.5)),[1,1,1,.5,0,-1,-1])
  for(let r=0;r<=60;r++)for(let c=1;c<=20;c++){const x=timeReward(r/20,c/10);assert(x>=-1&&x<=1)}
})
test('quality term breaks the duration-only omission tie without claiming real quality',()=>{
  const a=rewardChoices(0),b=rewardChoices(1)
  assert.equal(a[0].total,a[1].total);assert(b[0].total>b[1].total)
  assert.deepEqual([0,1,2,3].map(x=>lagReward(x,2)),[-2,-2,-2,-3])
})
test('adaptive KL exposes zero and negative multipliers instead of silently clipping them',()=>{
  assert.equal(adaptiveKL(5,0).factor,0);assert.equal(adaptiveKL(5,0).positive,false)
  close(adaptiveKL(6,0).factor,-.2);assert.equal(adaptiveKL(6,0).positive,false)
  close(adaptiveKL(1,2).factor,1.2);assert.equal(adaptiveKL(6,1).factor,1)
})
test('every gain and observed KL slider pair agrees with exact twentieths',()=>{
  // Gain uses halves, the ratio uses tenths and the clipped error is in [-2, 2] tenths.
  for(let halves=0;halves<=12;halves++)for(let tenths=0;tenths<=20;tenths++){
    const ticks=20+halves*Math.max(-2,Math.min(2,tenths-10))
    const result=adaptiveKL(halves/2,tenths/10)
    close(result.factor,ticks/20)
    assert.equal(result.positive,ticks>0)
    if(ticks===0)assert.equal(result.factor,0)
  }
  assert.equal(adaptiveKL(5,.8).error,-.2)
  assert.equal(adaptiveKL(5,1.2).error,.2)
  assert.equal(adaptiveKL(5,.8+Number.EPSILON).positive,true)
})
test('all controls reject nonfinite, wrong-type and out-of-range values',()=>{
  for(const x of [NaN,Infinity,-1,'1',true,null,undefined]){
    assert.throws(()=>contextEvidence(x,0));assert.throws(()=>interpretationTrace(x,'stable'))
    assert.throws(()=>timeReward(x,.5));assert.throws(()=>rewardChoices(x));assert.throws(()=>adaptiveKL(x,1))
  }
  for(const f of [()=>contextEvidence(21,0),()=>contextEvidence(0,1.01),()=>interpretationTrace(19,'stable'),()=>interpretationTrace(0,'bad'),()=>timeReward(1,0),()=>rewardChoices(3),()=>adaptiveKL(1,3),()=>lagReward(0,-1)])assert.throws(f)
})
