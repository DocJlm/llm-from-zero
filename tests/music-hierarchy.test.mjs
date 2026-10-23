import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import {MUSIC_CODES,causalVisibility,musicWindows} from '../docs/.vitepress/theme/utils/music-hierarchy.mjs'
const ref=JSON.parse(fs.readFileSync(new URL('../research/minimax-music3-formal-v1/arithmetic-reference.json',import.meta.url)))
test('Music hierarchy matches64 independent visibility sets andlabels target leakage',()=>{
 for(const row of ref.visibility){const r=causalVisibility(row.input),visible=r.rows.flatMap(x=>x.cells).filter(x=>x.visible).map(x=>[x.frame,x.depth]);assert.deepEqual(visible,row.visible);assert.equal(r.historyCodes,row.history);assert.equal(r.localCodes,row.local);assert.equal(r.targetCode,row.targetCode);assert.equal(r.leaked,row.input.leak);assert.equal(r.rows.flatMap(x=>x.cells).filter(x=>x.target).length,1)}
 MUSIC_CODES.forEach(row=>row.forEach((v,d)=>assert.ok(v>=0&&v<(d?8:16))))
})
test('Music windows match independent rational crops for6024 control combinations',()=>{
 for(const row of ref.windows)for(const steps of [10,20,30])for(const cfg of [false,true])for(const crop of [false,true]){
  const r=musicWindows({frames:row.frames,steps,cfg,crop}),p=row.plan;assert.equal(r.chunks.length,p.chunks.length);assert.equal(r.calls,p.chunks.length*steps*(cfg?2:1));assert.equal(r.uncroppedLatents,row.uncropped_latents);assert.equal(r.keptLatents,crop?p.kept_latents:row.uncropped_latents);assert.equal(r.samples,r.keptLatents*512)
  r.chunks.forEach((c,i)=>{const q=p.chunks[i];assert.equal(c.start,q.frame_start);assert.equal(c.count,q.frame_count);assert.equal(c.latent,q.latent_length);assert.deepEqual(c.carryRange,q.carry_range);assert.equal(c.kept,crop?q.kept_latents:q.latent_length);assert.equal(c.outputRange[1]-c.outputRange[0],c.kept);if(i)assert.equal(c.outputRange[0],r.chunks[i-1].outputRange[1])})
 }
})
test('Music edge cases distinguish200/201 and300/301 and avoid rounding-duration claims',()=>{
 assert.equal(musicWindows({frames:200}).chunks.length,1);assert.equal(musicWindows({frames:201}).chunks.length,2);assert.equal(musicWindows({frames:300}).chunks.length,2);assert.equal(musicWindows({frames:301}).chunks.length,3)
 const r=musicWindows({frames:7500});assert.equal(r.samples,13247488);assert.equal(r.calls,4440);assert.ok(r.seconds>300);assert.deepEqual(r.chunks[0].carryRange,[345,517]);assert.deepEqual(r.chunks[0].keepRange,[0,431])
})
test('Music controls reject booleans,nonfinite values andoutside domains',()=>{
 for(const frames of [true,'300',0,9001,1.5,NaN,Infinity])assert.throws(()=>musicWindows({frames}),RangeError)
 for(const bad of [{frame:4},{frame:-1},{frame:true},{depth:8},{depth:1.5},{leak:1}])assert.throws(()=>causalVisibility(bad),RangeError)
 for(const bad of [{steps:0},{steps:29},{cfg:1},{crop:'false'}])assert.throws(()=>musicWindows(bad),RangeError)
})
