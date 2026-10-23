import {test} from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import {judgeAgreement,proofSelection,percent} from '../docs/.vitepress/theme/utils/proof-population.mjs'
const reference=JSON.parse(fs.readFileSync(new URL('../research/maxproof-formal-v1/arithmetic-reference.json',import.meta.url),'utf8'))
test('432 aggregation states match rational enumeration of all Bernoulli patterns',()=>{
 for(const row of reference.probability){const result=judgeAgreement(row.input);for(const key of ['falseAccept','goodAccept','falseReject','independentWrong','independentGood','expectedWrongPer10000','expectedRejectedGoodPer10000'])assert.ok(Math.abs(result[key]-row[key])<1e-9,key);assert.equal(result.threshold,row.threshold);assert.equal(result.calls,row.calls)}
})
test('common outcomes remove multiplicative benefit and independence also rejects correct proofs',()=>{
 const independent=judgeAgreement(),shared=judgeAgreement({shared:1});assert.ok(Math.abs(independent.falseAccept-.0001)<1e-14);assert.ok(Math.abs(independent.goodAccept-.6561)<1e-14);assert.equal(shared.falseAccept,.1);assert.equal(shared.goodAccept,.9);assert.equal(judgeAgreement({k:2,rule:'majority'}).threshold,2)
})
test('243 selection states match independent score and bracket oracle',()=>{
 for(const row of reference.selection){const result=proofSelection(row.input);for(const key of ['selected','selectedValid','poolHasValid','validCount','distinctValidStructures','selectionLoss','repairAccepted','repairRejected'])assert.equal(result[key],row[key],key);assert.deepEqual(result.candidates.map(c=>c.id),row.ids);for(const c of result.candidates){assert.equal(c.valid,row.truth[c.id]);assert.ok(Math.abs(c.score-row.scores[c.id])<1e-12)}}
})
test('cyclic rankings change winner with brackets; legal repair changes truth without creating independent structure',()=>{
 assert.equal(proofSelection({selector:'bracket',bracket:'ABCD'}).selected,'D');assert.equal(proofSelection({selector:'bracket',bracket:'ADBC'}).selected,'B')
 const initial=proofSelection(),fixed=proofSelection({repair:'coefficient'}),illegal=proofSelection({repair:'goal'});assert.equal(initial.selectionLoss,1);assert.equal(fixed.selected,'B');assert.equal(fixed.selectedValid,true);assert.equal(fixed.validCount,3);assert.equal(fixed.distinctValidStructures,2);assert.equal(illegal.repairRejected,true);assert.deepEqual(illegal.candidates,initial.candidates)
})
test('teaching controls reject coercion, nonfinite values and unknown protocols',()=>{
 for(const input of [{p:true},{p:'0.1'},{q:NaN},{shared:Infinity},{k:false},{k:7},{k:2.5},{rule:'any'}])assert.throws(()=>judgeAgreement(input),RangeError)
 for(const input of [{pool:'oracle-filter'},{aggregate:true},{selector:'truth'},{repair:'change-statement'},{bracket:'AAAA'}])assert.throws(()=>proofSelection(input),RangeError)
 assert.equal(percent(1),'100%');assert.equal(percent(.0001),'0.01%');assert.match(percent(.05**6),/e-/);assert.throws(()=>percent(Infinity),RangeError)
})
