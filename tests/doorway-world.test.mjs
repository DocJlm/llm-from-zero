import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import {validateDoorway,pairedBranch,fixedDraw,worldFrame,variantIds} from '../docs/.vitepress/theme/utils/doorway-world.mjs'
const evidence=JSON.parse(fs.readFileSync('docs/public/labs/155-doorway-world/interactive/index.json','utf8'))
test('doorway observations have identical entrance bytes and different side evidence',()=>{
 const d=validateDoorway(evidence),file=(t,id)=>fs.readFileSync('docs/public'+worldFrame(t,id))
 assert.deepEqual(file(d.truths[0],'C0'),file(d.truths[1],'C0'));assert.notDeepEqual(file(d.truths[0],'C1'),file(d.truths[1],'C1'))
})
test('nine stored assets retain real full-task gates independently of current view',()=>{
 const d=validateDoorway(evidence);assert.deepEqual(d.variants.map(v=>v.id),variantIds)
 assert.deepEqual(d.variants.map(v=>v.score.joint_success),[true,true,false,false,false,false,false,false,false])
 assert.equal(d.variants[2].score.images.views.find(v=>v.id==='C0').all.rgb_MAE,0)
 assert.equal(d.variants[2].score.gates.hidden_branch,false);assert.equal(d.variants[4].score.geometry_targets.F1,0)
 assert.equal(d.variants[5].score.gates.geometry,true);assert.equal(d.variants[5].score.gates.seen_rgb,false)
 assert.equal(d.variants[6].score.images.summary.novel.Z_MAE_m,10)
})
test('all 154 original image paths exist and selections stay within the declared cameras',()=>{
 const paths=new Set()
 for(const row of [...evidence.truths,...evidence.variants])for(const view of evidence.views){const p=worldFrame(row,view.id);assert.ok(fs.existsSync('docs/public'+p));paths.add(p)}
 assert.equal(paths.size,154);assert.throws(()=>worldFrame(evidence.truths[0],'T00'))
})
test('paired probability arithmetic has independent analytic values',()=>{
 assert.equal(pairedBranch(50).brier,.25);assert.equal(pairedBranch(50).bce,Math.log(2));assert.equal(pairedBranch(50).argmax,0)
 assert.ok(Math.abs(pairedBranch(90).brier-.41)<1e-12);assert.ok(Math.abs(pairedBranch(90).bce-Math.log(10/3))<1e-12)
 assert.equal(pairedBranch(0).bce,Infinity);assert.equal(pairedBranch(100).bce,Infinity)
 for(let p=0;p<=100;p++){assert.equal(pairedBranch(p).accuracy,.5);assert.ok(pairedBranch(p).brier>=.25)}
})
test('sixteen fixed draws share a saved hypothesis instead of resampling on camera change',()=>{
 assert.equal(Array.from({length:16},(_,i)=>fixedDraw(50,i).branch).reduce((a,b)=>a+b),8)
 assert.ok(Array.from({length:16},(_,i)=>fixedDraw(0,i)).every(v=>v.branch===0));assert.ok(Array.from({length:16},(_,i)=>fixedDraw(100,i)).every(v=>v.branch===1))
 const saved=fixedDraw(50,7);fixedDraw(0,15);assert.deepEqual(saved,{percent:50,index:7,uniform:7.5/16,branch:1})
})
test('invalid probability, draw, source labels, gates and image paths are rejected',()=>{
 for(const p of [-1,101,Infinity,NaN])assert.throws(()=>pairedBranch(p))
 for(const i of [-1,16,.5,NaN])assert.throws(()=>fixedDraw(50,i))
 for(const mutate of [d=>d.variants[7].source_kind='analytic_control',d=>d.variants[2].score.joint_success=true,d=>d.truths[0].frames.C0='/labs/155-doorway-world/interactive/images/../bad.png',d=>d.views.pop()]){
  const d=structuredClone(evidence);mutate(d);assert.throws(()=>validateDoorway(d))
 }
})
