import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import {finiteSchedule,windowExample,prefixExample,prefixPresets} from '../docs/.vitepress/theme/utils/forge.mjs'
const oracle=JSON.parse(fs.readFileSync(new URL('../research/minimax-m2-primary-v1/arithmetic-v1/results.json',import.meta.url),'utf8'))
const fraction=s=>{const [a,b=1]=s.split('/').map(Number);return a/b}
const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-10,`${a} != ${b}`)
test('window scheduling matches1215 independently executed Python settings',()=>{
  for(const row of oracle.finite_rows){const got=finiteSchedule(row.durations,row.window);assert.deepEqual(got.map(x=>x.id),row.order);assert.deepEqual(got.map(x=>x.virtual_time),row.times);for(const event of got){assert.ok(event.ready.includes(event.id));assert.ok(event.eligible.every(i=>i>=event.oldest&&i<event.oldest+row.window));assert.ok(event.consumed.every(i=>!event.eligible.includes(i)))}}
})
test('four display presets retain composition,clock andoldest anchor distinctions',()=>{
  for(const [w,short,time] of [[1,.5,9],[2,.5,9],[4,.75,9],[8,1,1]]){const r=windowExample(w);close(r.firstFourShort,short);assert.equal(r.firstBatchTime,time)}
  for(let w=1;w<=8;w++)for(let slow=2;slow<=12;slow++)for(let step=1;step<=8;step++){const r=windowExample(w,slow,step);assert.ok(r.selected.offset<w);assert.equal(r.selected.consumed.length,step-1)}
})
test('prefix loss/gradient match16 exact Fraction oracle cases including both wrong controls',()=>{
  for(const row of oracle.tree_cases){const preset=prefixPresets.findIndex(p=>p[0]===row.paths[0][0]&&p[1]===row.paths[0][1]&&p[2]===row.paths[1][2]&&p[3]===row.paths[2][3]);assert.ok(preset>=0);const r=prefixExample(preset,fraction(row.theta));close(r.reference.loss,fraction(row.reference_loss));close(r.reference.gradient,fraction(row.reference_gradient));assert.deepEqual(r.shared,r.reference);close(r.dedup.loss,fraction(row.wrong_dedup_loss));close(r.dedup.gradient,fraction(row.wrong_dedup_gradient));close(r.flat.loss,fraction(row.wrong_branch_mask_loss));close(r.flat.gradient,fraction(row.wrong_branch_mask_gradient))}
})
test('same loss can conceal different gradients;invalid inputs rejected',()=>{
  const r=prefixExample(0,0,'flat');close(r.lossDifference,0);assert.notEqual(r.gradientDifference,0);assert.equal(prefixExample(0,.5,'dedup').keptTerms,4)
  for(const args of [[[],1],[[1],0],[[0],1],[[true],1],[[1],2]])assert.throws(()=>finiteSchedule(...args),RangeError)
  for(const args of [[-1,0],[0,Infinity],[0,3],[0,0,'other']])assert.throws(()=>prefixExample(...args),RangeError)
  assert.throws(()=>windowExample(4,1,1),RangeError);assert.throws(()=>windowExample(4,9,0),RangeError)
})
