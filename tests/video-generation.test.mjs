import test from 'node:test'
import assert from 'node:assert/strict'
import { jointExample, clocksExample, attentionExample, latentExample, conditionalExample, denominatorExample } from '../docs/.vitepress/theme/utils/video-generation.mjs'

const near = (a,b) => assert.ok(Math.abs(a-b) < 1e-11)

test('the joint criterion changes while every single-frame marginal stays fixed', () => {
  for (let i=0; i<=20; i++) {
    const p=i/20
    for (const policy of ['shared','independent']) {
      const r=jointExample({ p, policy })
      near(r.valid_probability,policy==='shared'?1:p**4+(1-p)**4)
      for (const point of r.marginals) near(point.high_probability,p)
    }
  }
})
test('changing fps affects the media clock independently of the denoising and noise schedules', () => {
  for (const level of [0,1]) for (let i=0; i<=10; i++) {
    const a=clocksExample({level,correlation:i/10})
    const b=clocksExample({level,correlation:i/10,fps:8})
    assert.deepEqual(a.state,b.state)
    near(b.observation_span_seconds*2,a.observation_span_seconds)
    near(a.adjacent_difference_variance,2-2*i/10)
    near(b.constant_fps_duration_seconds,.5)
  }
})
test('score counts respect the spatial and temporal axes and singleton image masks', () => {
  for (let f=2; f<=16; f++) for (let n=2; n<=64; n++) {
    const a=attentionExample({frames:f,spatial:n})
    assert.equal(a.full_slots,f*f*n*n)
    assert.equal(a.factorized_slots_sum,f*n*(f+n))
    assert.equal(a.allowed,11)
    assert.equal(a.measured_memory,false)
  }
})
test('applying the first chunk rule repeatedly loses three frames per later chunk', () => {
  for (const t of [9,11,13]) for (const cfg of [true,false]) for (const imageCondition of [true,false]) {
    const opts={latentFrames:t,cfg,imageCondition}
    const r=latentExample(opts), bad=latentExample({...opts,resetEachChunk:true})
    assert.equal(r.output_frames,4*t-3)
    assert.equal(bad.output_frames,r.output_frames-3*(r.chunks.length-1))
    assert.equal(r.network_batch,cfg?2:1)
    assert.equal(r.input_channels,imageCondition?32:16)
    assert.equal(r.visual_tokens,t*30*45)
  }
})
test('cutting the reconstruction gradient leaves the exact Gaussian answer untouched', () => {
  for (let j=-9; j<=9; j++) for (let k=2; k<=19; k++) {
    const opts={rho:j/10,alpha:k/20}
    const a=conditionalExample(opts),b=conditionalExample({...opts,detach:true})
    near(a.score_identity_mean,a.exact_conditional_mean)
    assert.equal(a.exact_conditional_mean,b.exact_conditional_mean)
    assert.equal(b.reconstruction_mean,0)
  }
})
test('empty subsets have no conditional score, while every request stays in the denominator', () => {
  const a=denominatorExample({eligible:0,red:0,returned:0,success:0})
  assert.equal(a.color_conditional,null)
  assert.equal(a.returned_success,null)
  assert.equal(a.planned_success,0)
  near(a.subject_score,3/8)
  near(denominatorExample({aggregation:'videos'}).subject_score,7/12)
  assert.throws(()=>denominatorExample({returned:0,success:1}),RangeError)
})
