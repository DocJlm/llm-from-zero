import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import { execFileSync } from 'node:child_process'
import crypto from 'node:crypto'
import { conditionalMean, recurrenceExample, stopDecision, expandDurations, durationBatch,
  codecPlan, playbackAt, cancellationParts, ratingSummary, rankObjective, recordJson } from '../docs/.vitepress/theme/utils/speech-generation.mjs'

const data = JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/speech-generation-examples.json', 'utf8'))
const root = new URL('../', import.meta.url)
function fixture(path) {
  try {
    return fs.readFileSync(new URL(path, root))
  } catch (err) {
    // Keep the normal missing-file failure unless Git deliberately omitted this input.
    if (err.code !== 'ENOENT') throw err
    const git = (...args) => execFileSync('git', args, { cwd: root, maxBuffer: 8 * 1024 * 1024 })
    if (git('ls-files', '-t', '--', path).toString().trim() !== 'S ' + path) throw err
    return git('show', ':' + path)
  }
}

const near = (a, b, tolerance = 1e-10) => assert.ok(Math.abs(a - b) < tolerance, String(a) + ' != ' + String(b))
const ratio = s => { const [a, b = 1] = s.split('/').map(Number); return a / b }

test('UI sources match nine frozen files; no model results relabeled', () => {
  assert.equal(data.sources.length, 9)
  for (const item of data.sources) {
    const bytes = fixture(item.path)
    assert.equal(bytes.length, item.bytes)
    assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'), item.sha256)
  }
  assert.match(data.scope, /not_audio_model_measurements/)
  assert.deepEqual(Object.keys(data.playback), ['P01','P02','P03','P04','P05','P06','P09','P11'])
})

test('conditional means agree with explicit weighted losses, including endpoints', () => {
  const targets = [[1, -1], [-1, 1]]
  const mse = (a, b) => ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) / 2
  for (let percent = 0; percent <= 100; percent += 5) {
    const p = percent / 100, weights = [p, 1 - p], result = conditionalMean(p)
    near(result.meanMSE, targets.reduce((s, y, i) => s + weights[i] * mse(result.prediction, y), 0))
    near(result.fixedAMSE, targets.reduce((s, y, i) => s + weights[i] * mse(targets[0], y), 0))
    near(result.independentDrawMSE, targets.reduce((s, x, i) =>
      s + targets.reduce((s2, y, j) => s2 + weights[i] * weights[j] * mse(x, y), 0), 0))
    assert.ok(result.meanMSE <= result.fixedAMSE + 1e-12)
    assert.ok(result.meanMSE <= result.fixedBMSE + 1e-12)
  }
  assert.equal(conditionalMean(.5).meanMSE, data.baseline_checks.A1.G01.mean_case.weighted_loss)
  assert.throws(() => conditionalMean(1.01), RangeError)
})

test('history and strict stop retain saved A1 results; budget is not natural end', () => {
  const result = recurrenceExample(.8), old = data.baseline_checks.A1.G10
  near(result.teacherMSE, old.teacher_forcing.mse)
  near(result.freeMSE, old.free_running.mse)
  assert.deepEqual(result.teacher.map(r => r.input), [0, 1, 2])
  assert.deepEqual(result.free.map(r => r.input), [0, .8, 1.6])
  assert.equal(recurrenceExample(1).freeMSE, 0)
  assert.deepEqual(stopDecision([.1, .5, .51]), { index: 2, consumed: 3, status: 'complete', comparison: 'strict_greater_than' })
  assert.equal(stopDecision([.1, .2, .5]).status, 'truncated')
})

test('625 duration settings preserve every frame and accumulate gradient contributions', () => {
  const H = data.duration.features
  for (let a = 0; a <= 4; a++) for (let b = 0; b <= 4; b++)
    for (let c = 0; c <= 4; c++) for (let d = 0; d <= 4; d++) {
      const counts = [a,b,c,d], r = expandDurations(H, counts)
      assert.equal(r.frames, a+b+c+d)
      assert.deepEqual(r.ids.map(i => H[i]), r.expanded)
      r.repeat.forEach(row => assert.equal(row.reduce((x,y) => x+y,0),1))
      for (let i=0;i<4;i++) assert.equal(r.repeat.reduce((s,row)=>s+row[i],0),counts[i])
      if (!r.frames) { assert.equal(r.loss,null);assert.equal(r.gradient,null);continue }
      const accumulated = H.map(row => row.map(() => 0))
      r.expanded.forEach((row,t) => row.forEach((x,j) => { accumulated[r.ids[t]][j] += 2*x/r.denominator }))
      r.gradient.forEach((row,i) => row.forEach((x,j) => near(x,accumulated[i][j])))
    }
  const r=expandDurations(H,data.duration.counts), old=data.baseline_checks.A1
  assert.deepEqual(r.expanded,old.G03.expanded)
  r.gradient.forEach((row,i)=>row.forEach((x,j)=>near(x,old.G05.torch_gradient[i][j])))
  const delta=expandDurations(H,[1,1,3,1]).expanded.reduce((s,row,t)=>
    s+row.reduce((s2,x,j)=>s2+(x-r.expanded[t][j])**2,0),0)
  assert.equal(delta,145)
})

test('batch objectives match saved denominators, grow storage, and retain empty undefined means', () => {
  const a=expandDurations(data.duration.features,[2,0,3,1])
  const b=expandDurations(data.duration.second_features,[1,2])
  const r=durationBatch([a,b]), old=data.baseline_checks.A1.G06
  near(r.pooled,old.loss);near(r.macro,old.macro_nonempty);near(r.wrongStorageMean,old.masked_numerator_over_storage)
  assert.equal(durationBatch([expandDurations(data.duration.features,[4,4,4,4]),b]).storageFrames,16)
  const empty=expandDurations(data.duration.features,[0,0,0,0])
  assert.equal(durationBatch([empty]).pooled,null)
  assert.equal(durationBatch([empty]).macro,null)
  assert.equal(durationBatch([empty]).wrongStorageMean,0) // The explicitly labeled wrong algorithm.
  assert.equal(durationBatch([empty,b]).includedSamples,1)
  near(durationBatch([empty,b]).pooled,7/6)
  assert.throws(()=>expandDurations(data.duration.features,[1,-1,1,1]),RangeError)
})

test('all codec patterns match saved matrices and histories, including ordinary zero and missing tails', () => {
  const old=data.baseline_checks.A2
  for (const [index,p] of data.codec.patterns.entries()) {
    const rows=4+Math.max(...p.delays), r=codecPlan(data.codec.table,p.delays,rows)
    assert.deepEqual(r.grid.map(row=>row.map(c=>c?.value??null)),old['H0'+(index+2)].schedule.grid)
    assert.deepEqual(r.readyMs,old['H0'+(index+2)].schedule.nominal_ready_ms)
    assert.deepEqual(r.history,old.H05.histories.find(h=>h.pattern===p.id).history)
    assert.equal(r.grid.flat().filter(c=>c?.value===0).length,3)
    assert.deepEqual(r.completeFrames.map(f=>f.values),data.codec.table)
    assert.equal(r.missing.length,0)
    for (let n=0;n<=rows;n++) {
      const partial=codecPlan(data.codec.table,p.delays,n)
      assert.equal(partial.grid.slice(0,n).flat().filter(c=>c!==null).length+partial.missing.length,12)
      for(let t=0;t<4;t++)for(let q=0;q<3;q++){
        const selected=codecPlan(data.codec.table,p.delays,n,[t,q])
        assert.ok(!selected.history.some(([i,j])=>i===t&&j===q))
      }
    }
  }
  assert.deepEqual(codecPlan(data.codec.table,[0,1,1],4).missing,[[3,1],[3,2]])
  assert.deepEqual(codecPlan(data.codec.table,[0,1,2],4).missing,[[2,2],[3,1],[3,2]])
  assert.equal(codecPlan([],[0,1,2],0).rows,0)
})

test('saved playback cursor counts content only; waiting, duplicate and padding add no content', () => {
  for(const [t,n] of [[0,0],[40,0],[120,1920],[200,1920],[240,1920],[480,7680]])
    assert.equal(playbackAt(data.playback.P01,t)[0].playedSamples,n)
  assert.equal(data.playback.P01.actual[0].closed_stall_ms,120)
  assert.equal(data.playback.P02.actual[0].first_valid_start_ms,240)
  assert.equal(data.playback.P03.actual[0].duplicate_events,1)
  assert.equal(data.playback.P04.actual[0].overflow_events,1)
  assert.equal(data.playback.P09.actual[0].device_padding_samples,240)
  assert.equal(playbackAt(data.playback.P09,140)[0].playedSamples,2160)
  assert.equal(data.playback.P11.actual[0].terminal_wait_ms,80)
  assert.equal(data.playback.P11.actual[0].closed_stall_ms,0)
})

test('cancel partition and new generation remain separate at 100 and 110ms', () => {
  const middle=cancellationParts(data.playback.P05),edge=cancellationParts(data.playback.P06)
  assert.deepEqual([middle.before,middle.residual,middle.discarded,middle.notAccepted],[1680,240,1920,3840])
  assert.deepEqual([edge.before,edge.residual,edge.discarded,edge.notAccepted],[1440,0,2400,0])
  assert.equal(edge.planned,3840)
  for(const r of [middle,edge])assert.equal(r.before+r.residual+r.discarded+r.notAccepted,r.planned)
  assert.deepEqual(playbackAt(data.playback.P05,110),[{generation:0,playedSamples:1680},{generation:1,playedSamples:0}])
  assert.deepEqual(playbackAt(data.playback.P05,220),[{generation:0,playedSamples:1920},{generation:1,playedSamples:1920}])
  assert.equal(data.playback.P06.actual[1].ttfa_ms,0)
})

test('rating weights, matched pairs and missing bounds match saved C results', () => {
  const r=ratingSummary(data.quality.rating_plan,data.quality.ratings),old=data.quality.results
  for(const system of ['A','B']){
    near(r.systems[system].row,ratio(old.C04[system].row_mean))
    near(r.systems[system].item,ratio(old.C04[system].item_mean))
    r.systems[system].bounds.forEach((x,i)=>near(x,ratio(old.C06.per_system[system].bounds[i])))
  }
  assert.deepEqual(r.pairedDifferences,[-1,-1,2]);assert.equal(r.pairedMean,0)
  assert.deepEqual(r.differenceBounds,[-2.25,1.25])
  const empty=ratingSummary(data.quality.rating_plan,[])
  assert.equal(empty.systems.A.row,null);assert.equal(empty.pairedMean,null);assert.deepEqual(empty.systems.A.bounds,[1,5])
  assert.throws(()=>ratingSummary(data.quality.rating_plan,[...data.quality.ratings,data.quality.ratings[0]]),RangeError)
})

test('saved residual shift drops target 1 while ignoring output 15, not target 15', () => {
  const old=data.training
  old.residual_targets.forEach((row,i)=>assert.deepEqual([...row.slice(1),-100],old.wrong_shifted_residual_targets[i]))
  assert.equal(old.residual_count,60);assert.equal(old.wrong_shifted_residual_count,56)
  assert.ok(old.source_default_residual_ce>old.direct_residual_ce)
})

test('rank scaling preserves the global target objective over all count settings, with an empty-window gate', () => {
  const r=rankObjective([2,6])
  assert.equal(r.pooled,3.5);assert.equal(r.naiveRankMean,3);assert.deepEqual(r.backwardScalars,[1,6])
  for(let a=0;a<=8;a++)for(let b=0;b<=8;b++){
    const v=rankObjective([a,b])
    if(!a&&!b){assert.equal(v.pooled,null);assert.equal(v.backwardScalars,null);assert.equal(v.skipUpdate,true)}
    else near(v.backwardScalars.reduce((x,y)=>x+y,0)/2,v.pooled)
    if(!a||!b)assert.equal(v.naiveRankMean,null)
  }
})

test('computed JSON avoids floating SSR tail differences while preserving saved evidence', () => {
  const a=.8675005677047232,b=.8675005677047231
  assert.equal(recordJson({score:a}),recordJson({score:b}))
  const parsed=JSON.parse(recordJson({score:a},{score:a}))
  assert.equal(parsed.saved.score,a);assert.equal(parsed.computed.score,.86750056770472)
  assert.throws(()=>recordJson({score:Infinity}),TypeError)
})
