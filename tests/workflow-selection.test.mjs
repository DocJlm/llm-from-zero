import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import {denominatorChange,selectionDistribution} from '../docs/.vitepress/theme/utils/workflow-selection.mjs'
const reference=JSON.parse(fs.readFileSync(new URL('../research/minimax-followups-formal-v1/arithmetic-reference.json',import.meta.url)))
const close=(a,b)=>assert.ok(Math.abs(a-b)<2e-12,`${a} != ${b}`)
test('100 selection distributions match independent exact Fraction references',()=>{
 for(const row of reference.selection){const r=selectionDistribution(row.k);close(r.mean,row.mean);close(r.tail,row.tail);close(r.heldout,.5);r.rows.forEach((v,i)=>close(v.probability,row.pmf[i]));close(r.rows.reduce((s,x)=>s+x.probability,0),1)}
})
test('small finite selection agrees with all64 independent binary worlds',()=>{
 const counts=[0,0,0,0];for(let bits=0;bits<64;bits++){let a=0,b=0;for(let j=0;j<3;j++){a+=(bits>>j)&1;b+=(bits>>(j+3))&1}counts[Math.max(a,b)]++}
 const r=selectionDistribution(2,3,2);r.rows.forEach((x,i)=>close(x.probability,counts[i]/64));close(r.tail,(counts[2]+counts[3])/64)
})
test('time and speed use different denominators, including slower and equal cases',()=>{
 for(const row of reference.denominators){const r=denominatorChange(row.old,row.new);for(const k of ['speed','time','saved'])close(r[k],row[k])}
 assert.deepEqual(denominatorChange(20,20),{speed:0,time:0,saved:0});close(denominatorChange(30,15).speed,1);close(denominatorChange(30,15).time,.5);assert.ok(denominatorChange(20,25).speed<0)
})
test('interactive arithmetic rejects invalid finite inputs',()=>{
 for(const n of [0,101,1.5,NaN,Infinity])assert.throws(()=>selectionDistribution(n),RangeError)
 for(const args of [[1,0,1],[1,21,1],[1,20,21],[1,20,0]])assert.throws(()=>selectionDistribution(...args),RangeError)
 for(const v of [0,-1,61,NaN,Infinity,'20']){assert.throws(()=>denominatorChange(v,20),RangeError);assert.throws(()=>denominatorChange(20,v),RangeError)}
})
