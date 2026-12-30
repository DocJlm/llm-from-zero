import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import { configPath, verifyVideoExport, readVideoSource } from '../scripts/verify-video-export.mjs'
import { fractionNumber, fractionString, normalizeTimeline, sampleTimeline, alignClocks, videoLayout, videoBudget,
  intervalMetric, recallAtK, nmsCounterexample, denominatorScores, strictChoice, accumulatedGradient, recordJson } from '../docs/.vitepress/theme/utils/video-time.mjs'

const data = JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/video-time-examples.json', 'utf8'))
const clone = value => structuredClone(value)
const asQ = n => fractionString(n)

test('teaching export binds ten source identities and verifies all available bytes', t => {
  const status = verifyVideoExport()
  assert.equal(status.localFiles,9)
  assert.equal(status.sourceIdentities,10)
  if (status.configBytesVerified) assert.equal(status.fields,7)
  else t.diagnostic('Offline check: upstream config identified by the pinned manifest only. To verify the bytes use node scripts/verify-video-export.mjs --fetch.')
  assert.match(data.scope, /not live model/)
  assert.ok(!JSON.stringify(data).includes('D:\\'))
})

test('only an absent upstream config has a manifest-only mode, and strict checks always require bytes',()=>{
  const missing = Object.assign(new Error('missing fixture'),{code:'ENOENT'})
  const load = p=>{
    if (p===configPath) throw missing
    return readVideoSource(p)
  }
  assert.equal(verifyVideoExport({load}).configBytesVerified,false)
  assert.throws(()=>verifyVideoExport({load,requireOriginal:true}),err=>err===missing)
  const absentLab = p=>{
    if (p===data.sources[0].path) throw missing
    return readVideoSource(p)
  }
  assert.throws(()=>verifyVideoExport({load:absentLab}),err=>err===missing)
})

test('bad upstream bytes, access errors and a changed export cannot pass as an offline copy',()=>{
  const load = p=>p===configPath ? Buffer.alloc(1505) : readVideoSource(p)
  assert.throws(()=>verifyVideoExport({load}),/SHA-256/)
  const denied=Object.assign(new Error('read failed'),{code:'EACCES'})
  assert.throws(()=>verifyVideoExport({load:p=>{
    if (p===configPath) throw denied
    return readVideoSource(p)
  }}),err=>err===denied)
  assert.throws(()=>verifyVideoExport({load:p=>{
    const raw=readVideoSource(p)
    if (p.endsWith('/video-time-examples.json')) raw[0]^=1
    return raw
  }}),/SHA-256/)
})

for (const old of data.timeline.baselines) test(`exact sampler matches saved A ${old.id}, without executing Python`, () => {
  const args = old.arguments
  const actual = sampleTimeline(old.source, { ...args, maxError: args.max_error ?? null })
  for (const key of ['queries','frames','statuses','signed_errors','abs_errors','future','query_count','successes',
    'success_fraction','unique_frames','unique_contents','lamp_evidence']) assert.deepEqual(actual[key], old.result[key], key)
})

test('large tick offset does not destroy one-tick or submillisecond precision', () => {
  const source = clone(data.timeline.source), shift = 2n ** 53n + 1n
  source.origin_tick = String(BigInt(source.origin_tick) + shift)
  source.end_tick = String(BigInt(source.end_tick) + shift)
  source.frames.forEach(f => { f.pts_tick = String(BigInt(f.pts_tick) + shift) })
  const original = normalizeTimeline(data.timeline.source), large = normalizeTimeline(source)
  assert.deepEqual(large.frames.map(f=>f.time), original.frames.map(f=>f.time))
  assert.deepEqual(sampleTimeline(source, { count:8 }).frames, ['F1','F2','F3','F3','F4','F4','F6','F6'])
  assert.equal(fractionString('0.0325'), '13/400')
  assert.throws(()=>fractionString(2**53), TypeError)
})

test('tie, inclusive tolerance and half-open source end remain distinct', () => {
  const source=data.timeline.source
  assert.deepEqual(sampleTimeline(source,{queries:['2/25'],maxError:'1/25'}).frames,['F1'])
  assert.deepEqual(sampleTimeline(source,{queries:['2/25'],maxError:'39/1000'}).statuses,['too_far'])
  assert.deepEqual(sampleTimeline(source,{queries:['-1/1000','13/25']}).statuses,['out_of_segment','out_of_segment'])
  assert.equal(sampleTimeline(source,{queries:['1/4'],policy:'nearest_pts'}).future[0],true)
  assert.equal(sampleTimeline(source,{queries:['1/4'],policy:'causal_previous'}).future[0],false)
})

test('known gap and unknown final duration never become assumed display coverage', () => {
  const gap=clone(data.timeline.source);gap.frames[3].duration_tick='40'
  assert.equal(sampleTimeline(gap,{queries:['11/50'],policy:'hold_interval'}).statuses[0],'uncovered')
  assert.equal(sampleTimeline(gap,{queries:['11/50'],policy:'causal_previous'}).frames[0],'F3')
  const unknown=clone(data.timeline.source);unknown.frames.at(-1).duration_tick=null
  assert.equal(sampleTimeline(unknown,{queries:['1/2'],policy:'hold_interval'}).statuses[0],'unknown_duration')
  assert.equal(sampleTimeline(unknown,{queries:['1/2'],policy:'nearest_pts'}).frames[0],'F6')
})

test('zero requests differ from a request against zero source frames; input is not mutated', () => {
  const source=clone(data.timeline.source), before=clone(source)
  const empty=sampleTimeline(source,{queries:[]})
  assert.equal(empty.query_count,0);assert.equal(empty.success_fraction,null)
  const noFrames=sampleTimeline({...source,frames:[]},{queries:['0']})
  assert.equal(noFrames.success_fraction,'0');assert.deepEqual(noFrames.statuses,['no_frame'])
  assert.deepEqual(source,before)
})

test('sampler rejects invalid time bases, overlapping durations and malformed policies', () => {
  for (const change of [s=>{s.time_base=[1,0]},s=>{s.frames[0].duration_tick='100'},
    s=>{s.frames[1].pts_tick=s.frames[0].pts_tick},s=>{s.frames[1].frame_id='F0'},s=>{s.origin_tick=1000}]) {
    const source=clone(data.timeline.source);change(source);assert.throws(()=>sampleTimeline(source))
  }
  assert.throws(()=>sampleTimeline(data.timeline.source,{count:0}),RangeError)
  assert.throws(()=>sampleTimeline(data.timeline.source,{maxError:'-1'}),RangeError)
  assert.throws(()=>sampleTimeline(data.timeline.source,{policy:'interpolate'}),RangeError)
})

test('alignment arithmetic reproduces saved B04/B05/B06 event coordinates, without decoding', () => {
  const shared=alignClocks(), independent=alignClocks({policy:'independent'}), cropped=alignClocks({originMs:1100})
  assert.equal(shared.video_media,data.alignment.B04.alignment.lamp_absolute_start)
  assert.equal(shared.audio_media,data.alignment.B04.alignment.signal_absolute_start)
  assert.equal(shared.difference,'0')
  assert.equal(independent.video,data.alignment.B05.alignment.lamp_absolute_start)
  assert.equal(independent.audio,data.alignment.B05.alignment.signal_absolute_start)
  assert.equal(independent.introduced_shift,'1/20')
  assert.equal(cropped.video,data.alignment.B06.alignment.lamp_absolute_start)
  assert.equal(cropped.audio,data.alignment.B06.alignment.signal_absolute_start)
})

test('shared shifts preserve difference, independent zeros can hide or invent a shift', () => {
  for (const audioStartMs of [900,950,1000,1050]) for (const originMs of [950,1000,1100,1200]) {
    const r=alignClocks({audioStartMs,originMs})
    assert.equal(r.difference,r.original_difference)
    assert.equal(r.introduced_shift,'0')
  }
  assert.equal(alignClocks({audioStartMs:1000}).difference,'1/20')
  assert.equal(alignClocks({originMs:1200}).video,'-2/25')
  assert.throws(()=>alignClocks({fps:0}),RangeError)
})

test('three layouts preserve every coordinate and expose different time/merge orders', () => {
  for (const kind of ['timesformer','videomae','qwen']) for (const frames of [2,4,8,16]) {
    const r=videoLayout({kind,frames})
    assert.equal(r.packing.length,r.raw_tokens)
    assert.equal(new Set(r.packing.map(p=>[p.t,p.h,p.w].join(':'))).size,r.raw_tokens)
    assert.equal(r.visible_tokens+r.masked_tokens,r.raw_tokens)
  }
  const tf=videoLayout({kind:'timesformer'}), vm=videoLayout({kind:'videomae'}), qwen=videoLayout({kind:'qwen'})
  assert.deepEqual(tf.packing.slice(0,4).map(p=>[p.t,p.h,p.w]),[[0,0,0],[1,0,0],[2,0,0],[3,0,0]])
  assert.deepEqual(vm.packing.slice(0,4).map(p=>[p.t,p.h,p.w]),[[0,0,0],[0,0,1],[0,0,2],[0,0,3]])
  assert.deepEqual(qwen.packing.slice(0,4).map(p=>[p.t,p.h,p.w]),[[0,0,0],[0,0,1],[0,1,0],[0,1,1]])
  assert.equal(tf.includes_CLS,true);assert.equal(vm.includes_CLS,false)
  assert.equal(qwen.language_visual_tokens,12)
  assert.throws(()=>videoLayout({frames:3}),RangeError)
})

test('small-grid tube mask uses floor then repeats, not independent temporal decisions', () => {
  const r=videoLayout({kind:'videomae',frames:8,maskPercent:90})
  assert.equal(r.grid[0],4);assert.equal(r.spatial_patches,24)
  assert.equal(r.mask_spatial.filter(Boolean).length,21)
  assert.equal(r.masked_tokens,84);assert.equal(r.visible_tokens,12)
  assert.equal(videoLayout({kind:'videomae',maskPercent:100}).visible_tokens,0)
})

test('budget arithmetic matches configuration and exercise references, including odd-frame padding', () => {
  const r=videoBudget({frames:7200,textTokens:0,outputTokens:0})
  assert.equal(r.visual_tokens,705600);assert.equal(r.fits_budget,false)
  assert.equal(r.KV_bytes_per_token_per_request,'114688')
  const small=videoBudget({frames:8,height:64,width:96,textTokens:4096-24,outputTokens:0})
  assert.equal(small.visual_tokens,data.exercises.E03.expected.visual_tokens)
  assert.equal(small.KV_bytes,String(data.exercises.E03.expected.KV_bytes))
  assert.equal(videoBudget({frames:7,height:64,width:96,textTokens:0,outputTokens:0}).padded_frames,8)
  assert.equal(videoBudget({frames:8,height:128,width:192,textTokens:0,outputTokens:0}).visual_tokens,96)
  const four=videoBudget({frames:8,height:64,width:96,textTokens:4096-24,outputTokens:0,batch:4})
  assert.equal(BigInt(four.KV_bytes),4n*BigInt(small.KV_bytes))
})

test('budget boundary is inclusive and validation does not allocate pixel arrays', () => {
  assert.equal(videoBudget({frames:8,height:64,width:96,textTokens:0,outputTokens:0,context:24}).fits_budget,true)
  assert.equal(videoBudget({frames:8,height:64,width:96,textTokens:0,outputTokens:1,context:24}).fits_budget,false)
  assert.throws(()=>videoBudget({height:65}),RangeError)
  const large=videoBudget({frames:100000,height:4096,width:4096,batch:64,layers:256,kvHeads:256,headDim:2048,bytesPerScalar:8})
  assert.ok(BigInt(large.KV_bytes)>BigInt(Number.MAX_SAFE_INTEGER))
  assert.ok(!Object.hasOwn(large,'pixels'))
})

for (const c of data.metrics.iou_cases) test(`project tIoU matches saved authored interval ${c.id}`, () => {
  assert.equal(intervalMetric(c.gt,c.prediction,data.metrics.duration).iou,c.expected_project)
})

test('invalid prediction has null overlap, distinct from valid disjoint zero', () => {
  for (const p of [[2,2],[5,2],[-1,4],[0,'NaN'],[1,31]]) {
    const r=intervalMetric([2,6],p);assert.equal(r.status,'invalid_interval');assert.equal(r.iou,null)
  }
  assert.equal(intervalMetric([2,6],[7,8]).iou,'0')
})

test('Recall counts queries, preserves empty candidates, and makes equality explicit', () => {
  assert.equal(recallAtK(data.metrics.queries,1).recall,'1/3')
  assert.equal(recallAtK(data.metrics.queries,2).recall,'2/3')
  assert.equal(recallAtK(data.metrics.queries,1,'1/2',true).recall,'0')
  assert.equal(recallAtK(data.metrics.queries,2,'1/2',true).recall,'1/3')
  assert.equal(recallAtK([],1).recall,null)
  const invalid=[{id:'bad',gt:[2,6],predictions:[[2,2]]}]
  assert.equal(recallAtK(invalid).recall,'0')
})

test('coupled NMS can reverse threshold behavior; fixed candidate selection cannot', () => {
  const e=data.metrics.coupled_nms, low=nmsCounterexample(e,'2/5'), high=nmsCounterexample(e,'1/2')
  assert.deepEqual(low.keep,e.expected_low_picks);assert.equal(Number(low.hit),e.expected_low_correct)
  assert.deepEqual(high.keep,e.expected_high_picks);assert.equal(Number(high.hit),e.expected_high_correct)
  assert.equal(nmsCounterexample(e,'1/2',false).hit,false)
  for (const percent of [10,20,30,40,50,60,70,80,90]) assert.deepEqual(nmsCounterexample(e,`${percent}/100`,false).keep,[0])
})

test('denominators reproduce three saved scoring conditions and retain undefined empty subset', () => {
  const rows=data.denominator_observations.map(r=>denominatorScores(r.expected_questions,r.parsed,r.correct))
  assert.deepEqual(rows.map(r=>r.full_accuracy),['1/3','1/3','0'])
  assert.deepEqual(rows.map(r=>r.conditional_accuracy),['1/3','1',null])
  assert.deepEqual(rows.map(r=>r.parse_coverage),['1','1/3','0'])
  assert.equal(denominatorScores(0,0,0).full_accuracy,null)
  assert.throws(()=>denominatorScores(9,3,4),RangeError)
})

test('strict parser rejects explanatory prefixes and never executes or rewrites response text', () => {
  assert.equal(strictChoice(' A\n'),'A')
  for (const text of ['Best answer: D','After reviewing, I choose D.','a','Z','<script>A</script>','A or B']) assert.equal(strictChoice(text),null)
  assert.equal(strictChoice('C','ABC'),'C');assert.equal(strictChoice('D','ABC'),null)
  assert.equal(data.parser_observations.find(x=>x.id==='P03').actual,'B')
})

test('given-gradient aggregation reproduces exercise6 and not a mean of local means', () => {
  const input=data.exercises.E06.input, expected=data.exercises.E06.expected
  const ranks=input.counts.map((row,i)=>row.map((count,j)=>({count,meanGradient:asQ(input.gradient_sums[i][j]/count)})))
  const r=accumulatedGradient(ranks)
  assert.equal(r.valid_count,expected.N);assert.equal(r.global_mean,expected.correct_gradient)
  assert.equal(r.mean_of_nonempty_ranks,expected.mean_of_rank_means)
  assert.equal(r.mean_of_nonempty_micros,expected.mean_of_micro_means)
  assert.deepEqual(r.rank_scaled_sums,expected.scaled_rank_gradients)
  assert.equal(r.weight_after,expected.first_weight);assert.equal(r.extra_division,expected.extra_accumulation_division)
})

test('empty rank still participates in arithmetic average; all-empty window is undefined', () => {
  const r=accumulatedGradient([[{count:0,meanGradient:2}],[{count:3,meanGradient:-1}]])
  assert.equal(r.global_mean,'-1');assert.deepEqual(r.rank_scaled_sums,['0','-2'])
  const empty=accumulatedGradient([[{count:0,meanGradient:2}],[{count:0,meanGradient:-1}]])
  assert.equal(empty.action,'skip_empty_window');assert.equal(empty.weight_after,null);assert.equal(empty.global_mean,null)
})

test('varying micro counts match explicit per-target gradients, not storage or microbatch count', () => {
  for (let a=0;a<=4;a++) for(let b=0;b<=4;b++) for(let c=0;c<=4;c++) for(let d=0;d<=4;d++) {
    const r=accumulatedGradient([[{count:a,meanGradient:2},{count:b,meanGradient:2}],[{count:c,meanGradient:-1},{count:d,meanGradient:2}]])
    const explicit=[...Array(a+b+d).fill(2),...Array(c).fill(-1)]
    if (!explicit.length) assert.equal(r.global_mean,null)
    else assert.ok(Math.abs(fractionNumber(r.global_mean)-explicit.reduce((x,y)=>x+y,0)/explicit.length)<1e-12)
  }
})

test('copy record contains exact strings and can serialize without BigInt loss', () => {
  const record=JSON.parse(recordJson('sampling',{tick:9007199254740993n},sampleTimeline(data.timeline.source),data.sources))
  assert.equal(record.input.tick,'9007199254740993')
  assert.equal(record.result.queries[0],'13/200')
  assert.match(record.scope,/not_model_measurement/)
})
