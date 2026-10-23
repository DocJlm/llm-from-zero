import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import {referenceSequence,videoBudget,dualSchedule} from '../docs/.vitepress/theme/utils/av-layout.mjs'
const ref=JSON.parse(fs.readFileSync(new URL('../research/minimax-h3-formal-v1/arithmetic-reference.json',import.meta.url)))
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-12,`${a} vs ${b}`)
test('AV reference sequence matches Python packed rows for48 order/geometry/track choices',()=>{
 for(const row of ref.layouts){const r=referenceSequence(row.input);assert.equal(r.rows,row.rows);assert.equal(r.targetOrigin,row.targetOrigin);assert.deepEqual(r.labels,row.labels);assert.equal(r.blocks.length,row.blocks.length);r.blocks.forEach((b,i)=>{const p=row.blocks[i];assert.deepEqual([b.first,b.last,b.rows,b.source,b.modality],[p.first,p.last,p.rows,p.key[0],p.key[1]]);near(b.time,p.time)})}
 assert.equal(referenceSequence().rows,48);assert.equal(referenceSequence().targetOrigin,23)
})
test('AV duration boundaries and resource sizes match1200 independent cases',()=>{
 for(const row of ref.budgets){const r=videoBudget(row.input);for(const k of ['aligned','latent','valid','rows','stateBytes','oneHeadScoreBytes'])assert.equal(r[k],row[k])}
 assert.equal(videoBudget().stateBytes,790121472);assert.equal(videoBudget({frames:96}).valid,false);assert.equal(videoBudget({frames:346}).valid,false)
})
test('AV dual schedules match rational arithmetic and endpoints count no extra call',()=>{
 for(const row of ref.schedules){const r=dualSchedule(row.points,row.step);near(r.videoSigma,row.videoSigma);near(r.audioSigma,row.audioSigma);assert.equal(r.calls,row.points-1);assert.equal(r.terminal,row.step===row.points-1);near(r.videoT+r.videoSigma,1);near(r.audioT+r.audioSigma,1);assert.equal(r.audioConditionT,1)}
 assert.equal(dualSchedule(20,19).visualConditionT,1);assert.equal(dualSchedule(20,0).visualConditionT,.999)
})
test('AV controls reject invalid types and ranges without silently rounding requests',()=>{
 for(const frames of [true,'240',0,401,1.5,NaN,Infinity])assert.throws(()=>videoBudget({frames}),RangeError)
 for(const bad of [{order:'image,image,audio'},{soundtrack:1},{large:'true'},{audio:4}])assert.throws(()=>referenceSequence(bad),RangeError)
 for(const args of [[1,0],[20,20],[20,-1],[20,.5],[true,0]])assert.throws(()=>dualSchedule(...args),RangeError)
})
