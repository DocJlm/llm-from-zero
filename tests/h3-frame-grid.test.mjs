import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { framePlan } from '../docs/.vitepress/theme/utils/h3-frame-grid.mjs'

const saved = path => JSON.parse(readFileSync(new URL('../research/' + path + '.json', import.meta.url)))
const grid = saved('first-edition-review/h3-duration-grid')
const chunks = saved('first-edition-review/h3-duration-grid-chunks')
const entry = saved('minimax-h3-primary-v1/duration-entry-check')

test('the frame control agrees with the inverse grid for all 400 positions', () => {
  const mismatch = []
  const seen = new Set()
  for (let r=1; r<=400; r++) {
    const p = framePlan(r)
    let next = r
    while (next%17 !== 5) next++
    assert.equal(p.aligned, next)
    assert.equal(p.first, Math.max(1, next-16))
    assert.equal(p.seconds, next/24)
    assert.equal(p.added, next-r)
    assert.equal(p.rawAllowed, r>=120 && r<=360)
    assert.equal(p.reason, next<120?'short':next>360?'long':null)
    if (p.rawAllowed !== (p.reason===null)) mismatch.push(r)
    const matches = grid.intervals.filter(t => t.first<=r && r<=t.last)
    if (!matches.length) {
      assert.equal(p.assembly,null)
      continue
    }
    assert.equal(matches.length,1)
    assert.equal(p.reason,null)
    assert.equal(p.aligned,matches[0].output)
    assert.equal(p.assembly.latent,matches[0].video_latents)
    seen.add(p.aligned)
  }
  assert.deepEqual([...seen],grid.outputs)
  assert.deepEqual(mismatch,grid.discrepancies_if_checked_before_alignment)
  assert.deepEqual([...seen].filter(n=>n%24===0),[192])
})

test('all 14 temporal assemblies and 10 historical calls have the same counts', () => {
  assert.equal(chunks.cases.length,14)
  for (const c of chunks.cases) {
    const a = framePlan(c.frames).assembly
    assert.deepEqual(a, { clips:c.encode_clips, internal:c.frames+c.pad, pad:c.pad,
      latent:c.positions, decodeCalls:c.decode_clips, restored:c.restored })
  }
  assert.equal(entry.cases.length,10)
  for (const c of entry.cases) {
    const p = framePlan(c.requested_frames)
    assert.equal(p.reason===null,c.accepted)
    if (c.accepted) {
      assert.equal(p.aligned,c.aligned_frames)
      assert.equal(p.assembly.latent,c.video_latents)
    }
  }
  assert.equal(framePlan(243).assembly.latent,72)
  assert.equal(framePlan(244).assembly.latent,77)
})

test('reject non-integer, non-numeric and out-of-panel requests', () => {
  for (const r of [0,-1,401,NaN,Infinity,1.5,'240',true,null,undefined]) {
    assert.throws(()=>framePlan(r),RangeError)
  }
})
