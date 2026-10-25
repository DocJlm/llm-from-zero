import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import { validateIndex,frameUrl,materialMix,modes } from '../docs/.vitepress/theme/utils/star-surface.mjs'
const evidence=JSON.parse(fs.readFileSync('docs/public/labs/154-star-surface/interactive/index.json','utf8'))
test('analytic positive and named negative assets retain their actual gates',()=>{
 const d=validateIndex(evidence);assert.equal(d.variants[0].score.joint_success,true)
 const failures={copy_back:'labels',thin_slab:'geometry',gray:'material',baked_lighting:'lighting'}
 for(const v of d.variants.slice(1)){assert.equal(v.score.format_loaded,true);assert.equal(v.score.gates[failures[v.id]],false);assert.equal(v.score.joint_success,false)}
})
test('every camera light layer selection points to an existing original PNG',()=>{
 const unique=new Set();let states=0
 for(const v of evidence.variants)for(let c=0;c<10;c++)for(let l=0;l<4;l++)for(const [mode] of modes){const url=frameUrl(v,c,l,mode);assert.ok(fs.existsSync('docs/public'+url));unique.add(url);states++}
 assert.equal(states,1000);assert.equal(unique.size,400)
})
test('material channels stay invariant under changing display light',()=>{
 for(const v of evidence.variants)for(const [mode] of modes.slice(1))assert.equal(frameUrl(v,4,0,mode),frameUrl(v,4,3,mode))
 assert.notEqual(frameUrl(evidence.variants[1],4,0,'render'),frameUrl(evidence.variants[1],4,3,'render'))
})
test('out of range selection and mislabeled model evidence are rejected',()=>{
 for(const values of [[-1,0,'render'],[10,0,'render'],[0,4,'render'],[0,0,'unknown']])assert.throws(()=>frameUrl(evidence.variants[0],...values))
 const bad=structuredClone(evidence);bad.source_kind='model_predictions';assert.throws(()=>validateIndex(bad))
 const gate=structuredClone(evidence);gate.variants[1].score.joint_success=true;assert.throws(()=>validateIndex(gate))
})
test('shared weighting has independently calculated endpoints and middle',()=>{
 assert.deepEqual(materialMix(100).observed,[.8,.1]);assert.deepEqual(materialMix(0).observed,[.2,.9])
 const v=materialMix(75);assert.ok(Math.abs(v.observed[0]-.65)<1e-12);assert.ok(Math.abs(v.observed[1]-.3)<1e-12)
 for(let w=0;w<=100;w++){const x=materialMix(w);assert.ok(Math.abs(x.weights.reduce((a,b)=>a+b)-1)<1e-12);assert.ok(x.observed.every(a=>a>=0&&a<=1))}
})
test('copying an output and emitting a constant are different operations',()=>{
 assert.deepEqual(materialMix(75,'constant').observed,[.5,.5]);const c=materialMix(75,'copied');assert.equal(c.observed[0],c.observed[1]);assert.notEqual(c.observed[1],c.expected[1])
 for(const w of [-1,101,NaN,Infinity])assert.throws(()=>materialMix(w))
})
