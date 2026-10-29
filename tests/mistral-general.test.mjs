import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import { ledgerState,resourceState,resourceModels } from '../docs/.vitepress/theme/utils/mistral-general.mjs'

test('all cancellation subsets select the highest surviving revision in both full orders',()=>{
  for(let mask=0;mask<8;mask++) {
    const cancelled=[1,3,5].filter((_,i)=>mask&(1<<i)),expected=[5,3,1].find(r=>!cancelled.includes(r))??null
    for(const order of ['revision','late-low']) {
      const s=ledgerState(order,cancelled)
      assert.deepEqual(s.correct,{value:expected===null?null:expected===5?2:6,revision:expected})
      assert.equal(s.complete,true)
      assert.equal(s.events.length,3+cancelled.length)
    }
  }
})
test('partial reading, equal values and illegal UNKNOWN citations remain distinguishable',()=>{
  assert.deepEqual(ledgerState('revision',[5],0).correct,{value:null,revision:null})
  assert.deepEqual(ledgerState('revision',[5],1).correct,{value:6,revision:1})
  assert.deepEqual(ledgerState('late-low',[5],1).correct,{value:2,revision:5})
  assert.equal(ledgerState('revision',[5],3).complete,false)
  assert.deepEqual(ledgerState().correct,{value:6,revision:3})
  const late=ledgerState('late-low',[5]).rules.find(x=>x.id==='last')
  assert.equal(late.valueCorrect,true);assert.equal(late.referenceCorrect,false);assert.equal(late.exact,false)
  const cancelled=ledgerState('late-low',[1,3,5]).rules.find(x=>x.id==='reference')
  assert.equal(cancelled.valueCorrect,true);assert.equal(cancelled.valid,false);assert.equal(cancelled.exact,false)
  assert.equal(ledgerState('late-low',[3,5]).rules.find(x=>x.id==='last').exact,true)
})
test('resource constants agree with accepted primary-configuration and draft-geometry accounts',()=>{
  const parameters=JSON.parse(fs.readFileSync(new URL('../research/mistral-general-adopted-v1/parameter-accounting.json',import.meta.url)))
  const draft=JSON.parse(fs.readFileSync(new URL('../research/mistral-general-backends-v1/cpu-checks-v1.json',import.meta.url))).checks.find(x=>x.name==='three_draft_geometry_accounts').rows
  const map={small4:'Mistral-Small-4-119B-2603',medium35:'Mistral-Medium-3.5-128B',large3:'Mistral-Large-3-675B-Instruct-2512'}
  for(const [key,name] of Object.entries(map)) {
    const p=parameters.find(x=>x.model===name),d=draft.find(x=>x.model.toLowerCase()===(name+'-eagle').toLowerCase()),m=resourceModels[key]
    assert.equal(m.layers*m.kvPerLayer,p.KV_elements_per_token_all_layers)
    assert.equal(m.draftKV,d.KV_elements_per_token_all_draft_layers)
    assert.equal(m.draftParameters,d.additional_parameters_excluding_shared_IO)
    assert.equal(resourceState(key).mainGiB,p.KV_BF16_B1_256K_GiB)
    for(const tokens of [8192,32768,131072,262144])for(const batch of [1,2,4])for(const bytes of [2,4])for(const include of [false,true]) {
      const s=resourceState(key,tokens,batch,bytes,include)
      assert.equal(s.mainBytes,p.KV_elements_per_token_all_layers*tokens*batch*bytes)
      assert.equal(s.draftBytes,include?d.KV_elements_per_token_all_draft_layers*tokens*batch*bytes:0)
      assert.equal(s.totalBytes,s.mainBytes+s.draftBytes)
      assert.equal(s.draftParameters,include?d.additional_parameters_excluding_shared_IO:0)
    }
  }
  assert.equal(resourceState('small4',262144,1,2,true).totalGiB,5.9375)
  assert.equal(resourceState('medium35',262144,1,2,true).totalGiB,90)
  assert.equal(resourceState('large3',262144,1,2,true).totalGiB,17.4375)
})
test('controls reject unknown, boolean, fractional and out-of-range values',()=>{
  for(const x of [-1,1.5,Infinity,NaN,true,10])assert.throws(()=>ledgerState('revision',[5],x))
  for(const x of [[5,5],[2],[true],'5',null])assert.throws(()=>ledgerState('revision',x))
  assert.throws(()=>ledgerState('random'))
  for(const x of [0,262145,1.2,true,NaN])assert.throws(()=>resourceState('small4',x))
  for(const x of [0,5,1.2,true])assert.throws(()=>resourceState('small4',1,x))
  assert.throws(()=>resourceState('unknown'));assert.throws(()=>resourceState('small4',1,1,1));assert.throws(()=>resourceState('small4',1,1,2,1))
})
