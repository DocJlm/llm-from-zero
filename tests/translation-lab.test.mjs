import test from 'node:test'
import assert from 'node:assert/strict'
import {noticeExample,relativeEntropy,klExample,packedBudget} from '../docs/.vitepress/theme/utils/translation-lab.mjs'

test('same notice can pass structure but fail negation or time semantics',()=>{
 assert.equal(noticeExample().joint,true)
 for(const key of ['negation','unit']){const r=noticeExample({[key]:true});assert.equal(r.gates.semantic,false);assert.equal(r.gates.structure,true);assert.equal(r.gates.placeholder,true);assert.equal(r.joint,false);assert.doesNotThrow(()=>JSON.parse(r.output))}
 const v=noticeExample({variable:true});assert.equal(v.gates.semantic,false);assert.equal(v.gates.placeholder,false);assert.equal(v.gates.structure,true)
 const t=noticeExample({quantityType:true});assert.equal(t.gates.semantic,true);assert.equal(t.gates.structure,false);assert.equal(typeof JSON.parse(t.output).qty,'string')
})
test('all sixteen mutation combinations retain one input; missing never passes',()=>{
 for(let mask=0;mask<16;mask++){
  const flags=Object.fromEntries(['negation','unit','variable','quantityType'].map((key,i)=>[key,Boolean(mask&(1<<i))]));const r=noticeExample(flags)
  assert.equal(r.denominator,1);assert.equal(r.joint,mask===0)
  const missing=noticeExample({...flags,missing:true});assert.equal(missing.denominator,1);assert.equal(missing.output,'');assert.ok(Object.values(missing.gates).every(v=>v===false))
 }
})
test('KL direction matches independently hand-computed terms and zero-support limits',()=>{
 const r=klExample(98)
 assert.ok(Math.abs(r.reverse-(.98*Math.log(2)+.01*Math.log(1/49)+.01*Math.log(.5)))<1e-12)
 assert.ok(Math.abs(r.forward-(.49*Math.log(.5)+.49*Math.log(49)+.02*Math.log(2)))<1e-12)
 assert.equal(relativeEntropy([.5,.5],[.5,.5]),0);assert.equal(relativeEntropy([1,0],[0,1]),Infinity)
 assert.equal(relativeEntropy([0,1],[.5,.5]),Math.log(2))
 for(let p=1;p<=98;p++){const x=klExample(p);assert.ok(x.reverse>=0&&x.forward>=0);assert.ok(Math.abs(x.student.reduce((a,b)=>a+b)-1)<1e-12)}
})
test('packed ledger counts row padding, FP32 scales and retained parameters',()=>{
 const x=packedBudget();assert.deepEqual([x.weights,x.groups,x.padding,x.packed,x.scales,x.unquantized,x.metadata,x.total,x.fp32],[131072,2048,0,65536,8192,8192,4096,86016,532480])
 const tail=packedBudget({columns:130});assert.equal(tail.padding,63488);assert.equal(tail.groups,3072);assert.equal(tail.total,122880)
 assert.equal(packedBudget({bits:8}).total,151552);assert.equal(packedBudget({group:16}).scales,32768)
 assert.equal(packedBudget({rows:1,columns:5,group:8,other:0,metadata:0}).total,8)
 assert.equal(packedBudget({rows:1,columns:1,group:1,other:0,metadata:0}).packed,1)
})
test('invalid probabilities and storage budgets cannot become plausible numbers',()=>{
 for(const p of [0,99,.5,NaN,Infinity])assert.throws(()=>klExample(p))
 for(const p of [[1,1],[-.1,1.1],[NaN,1],['.5',.5]])assert.throws(()=>relativeEntropy(p,[.5,.5]))
 assert.throws(()=>relativeEntropy([.5,.5],[.2,.3,.5]))
 for(const x of [{bits:3},{group:0},{rows:-1},{columns:1.5},{other:-1},{metadata:NaN},{rows:Number.MAX_SAFE_INTEGER}])assert.throws(()=>packedBudget(x))
})
