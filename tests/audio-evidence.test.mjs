import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import crypto from 'node:crypto'
import { CLOCK_REFERENCE, clockPosition, clockState, caseId, metricRows, stepPath } from '../docs/.vitepress/theme/utils/audio-evidence.mjs'
const read=p=>JSON.parse(fs.readFileSync(p,'utf8')),hash=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex')
const root='docs/public/labs/153-beat-preservation/',index=read(root+'interactive/index.json')
const example=(t,v)=>index.cases.find(c=>c.id===caseId(t,v))

test('All 96 event mappings match the independent exact-rational Python audit',()=>{
 const reference=read('labs/153-beat-preservation/results/alignment-v1/results.json')
 const keys={physical:'physical_seconds',endpoints:'endpoints_47_to_199',indices:'wrong_same_index'}
 assert.equal(reference.rows.length,96)
 for(const row of reference.rows)for(const [method,key] of Object.entries(keys)){
  const actual=clockPosition(row.video_frame,method)
  assert.equal(actual.index,row.control_frames[key]);assert.ok(Math.abs(Math.abs(actual.deltaMs)-row.absolute_error_ms[key])<1e-9)
 }
 for(const [method,key] of Object.entries(keys)){
  const errors=reference.rows.map(r=>Math.abs(clockPosition(r.video_frame,method).deltaMs))
  assert.ok(Math.abs(Math.max(...errors)-CLOCK_REFERENCE.methods[key].max_absolute_error_ms)<1e-9)
  assert.ok(Math.abs(errors.reduce((a,b)=>a+b,0)/errors.length-CLOCK_REFERENCE.methods[key].mean_absolute_error_ms)<1e-9)
 }
})
test('Frame units, half-up ties and final-position starts remain distinct',()=>{
 assert.equal(clockPosition(19,'physical').index,79);assert.equal(clockPosition(19,'indices').audioTime,.38)
 assert.equal(clockPosition(21,'physical').index,88);assert.ok(Math.abs(clockPosition(21,'physical').deltaMs-10)<1e-9)
 assert.equal(clockPosition(47,'endpoints').index,199);assert.equal(clockPosition(47,'physical').index,196)
 assert.equal(clockPosition(0,'physical').deltaMs,0);assert.notEqual(47/12,199/50)
})
test('All 1536 displayed rule frames match the original data PNG identities',()=>{
 const frameHashes=Object.fromEntries(Object.values(CLOCK_REFERENCE.frameAssets).map(p=>[p,hash('docs/public'+p)]))
 for(let t=0;t<32;t++){
  const video=read(`labs/153-beat-preservation/data-v1/video/v${String(t).padStart(3,'0')}.json`)
  for(let f=0;f<48;f++){const s=clockState(t,f,'physical');assert.equal(frameHashes[s.image],video.frames[f].sha256);assert.equal(s.touching,CLOCK_REFERENCE.templates[t].includes(f))}
 }
})
test('72 file-scored examples distinguish target changes, preservation and rule/model origin',()=>{
 assert.equal(index.cases.length,72);assert.equal(index.cases.filter(c=>c.kind==='rule').length,56);assert.equal(index.cases.filter(c=>c.kind==='model').length,16)
 assert.equal(index.cases.filter(c=>c.result.strict).length,10)
 for(let t=0;t<8;t++){
  assert.equal(example(t,'correct').result.strict,true)
  assert.equal(example(t,'copy').result.strict,t===0)
  assert.equal(example(t,'background').result.strict,t===7)
  for(const arm of ['timed','pooled']){assert.equal(example(t,arm).result.strict,false);assert.equal(example(t,arm).neural_updates,6)}
 }
 assert.equal(example(3,'copy').target_window_pass,false);assert.equal(example(3,'copy').result.conditions.preservation,true)
 assert.equal(example(2,'silence').target_window_pass,true);assert.equal(example(2,'silence').result.conditions.preservation,false)
 assert.equal(metricRows(example(0,'correct')).find(r=>r.key==='preservation').passed,null)
 for(const c of index.cases)assert.equal(c.result.strict,c.result.protocol&&metricRows(c).every(r=>r.passed!==false))
 const real=['timed','pooled'].map(a=>read(`labs/153-beat-preservation/results/recovery-v1/${a}-scores-v2/results.json`))
 assert.equal(real.reduce((s,x)=>s+x.overall.requested,0),index.main_quality.requests)
 assert.equal(real.reduce((s,x)=>s+x.overall.successes.strict,0),index.main_quality.strict)
})
test('Every public WAV and display curve keeps its actual source identity and duration',()=>{
 const audit=read('research/hunyuan-audio-formal-v1/interactive-reference.json')
 for(const c of index.cases){
  const original=audit.cases.find(r=>r.id===c.id),file='docs/public'+c.wav,wav=fs.readFileSync(file),curve=read('docs/public'+c.curve)
  assert.equal(hash(file),original.wav_sha256);assert.equal(curve.id,c.id)
  assert.equal(wav.toString('ascii',0,4),'RIFF');assert.equal(wav.readUInt16LE(22),1);assert.equal(wav.readUInt32LE(24),8000);assert.equal(wav.readUInt16LE(34),16);assert.equal(wav.readUInt32LE(40)/2,32000)
  for(let channel=0;channel<4;channel++)for(const values of [curve.observed[channel],curve.target[channel]]){const d=stepPath(values,channel);assert.ok(d.startsWith('M0.00,'));assert.ok(d.includes(' L600.00,'))}
 }
})
test('Unsupported clocks, cases and nonfinite curves are rejected rather than displayed',()=>{
 for(const n of [-1,48,.5,true,NaN,Infinity])assert.throws(()=>clockPosition(n,'physical'))
 assert.throws(()=>clockPosition(8,'unknown'));assert.throws(()=>clockState(32,0,'physical'));assert.throws(()=>caseId(8,'copy'));assert.throws(()=>caseId(1,'unknown'))
 assert.throws(()=>stepPath([],0));assert.throws(()=>stepPath(Array(200).fill(NaN),0));assert.throws(()=>stepPath(Array(200).fill(0),4))
})
