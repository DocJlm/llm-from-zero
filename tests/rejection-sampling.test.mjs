import test from 'node:test'
import assert from 'node:assert/strict'
import {distribution,step,chainExample} from '../docs/.vitepress/theme/utils/rejection-sampling.mjs'
const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-10,`${a} != ${b}`)
test('residual correction recovers target including zero proposal support',()=>{
 for(const [p,q] of [[[.5,.3,.2],[.2,.5,.3]],[[.5,.5,0],[0,0,1]],[[1,0,0],[1,0,0]]]){
  const s=step(p,q);s.output.forEach((x,i)=>close(x,p[i]));close(s.accepted+s.rejected,1)
 }
 assert.equal(step([1,0,0],[1,0,0]).residual,null)
})
test('RS accepts .44 while deterministic proposal accepts .9 in mismatch example',()=>{
 const s=step([.9,.05,.05],[.34,.33,.33]);close(s.accepted,.44);close(s.to,.9)
})
test('probability editor rejects missing, negative, nonfinite and unnormalised entries',()=>{
 for(const x of ['1,0','1,,0','NaN,0,1','Infinity,0,0','-.1,.5,.6','.1,.2,.3','1e0,0,0'])assert.equal(distribution(x,'1,0,0').valid,false)
 assert.equal(distribution('0.5，0.3，0.2','0.2,0.5,0.3').valid,true)
})
test('complete output tree agrees with independent rational reference from Lab132',()=>{
 const s=chainExample(),oracle=[27/200,27/50,9/100,27/200,27/500,9/250,1/125,1/500]
 s.output.forEach((x,i)=>close(x,oracle[i]));close(s.maxError,0)
})
test('survival conditions and output bonus have separate counts',()=>{
 const s=chainExample();s.lengths.forEach((x,i)=>close(x,[2/5,2/25,13/25][i]));close(s.mean,28/25);close(s.blockOutput,53/25);close(s.wrongMean,24/25)
 close(s.firstAccept*s.secondConditional,s.jointSecond)
})
test('using previous position for bonus causes exact known joint bias',()=>{
 const s=chainExample(true);close(s.maxError,33/160);close(s.output.reduce((a,b)=>a+b,0),1);close(s.mean,28/25)
})
