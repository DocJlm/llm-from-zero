import assert from 'node:assert/strict'
import { test } from 'node:test'
import { readFileSync } from 'node:fs'
import { pairFrames } from '../docs/.vitepress/theme/utils/video-pairs.mjs'

const { frames, views } = JSON.parse(readFileSync('research/first-edition-review/part16-video-record/lesson.json'))
test('all three recorded inputs retain their frame order, labels and original input length', () => {
  for (const [i,view] of views.entries()) {
    const before = structuredClone(view)
    const groups = pairFrames(frames, view)
    assert.equal(groups.length, [7,4,2][i])
    assert.equal(groups.length * 6, view.visual_positions)
    assert.deepEqual(groups.map(p => p.tag), view.time_strings)
    assert.deepEqual(groups.flatMap(p => p.members.slice(0,p.padded?1:2).map(m=>m.id)), view.indices)
    assert.deepEqual(view,before)
  }
})

test('a repeated prompt string can point to two distinct pairs within one view', () => {
  const groups = pairFrames(frames, views[0])
  for (const i of [3,4]) {
    assert.equal(groups[i].tag,'<0.3 seconds>')
    assert.deepEqual(groups[i].matches,[3,4])
  }
  assert.deepEqual(groups.slice(3,5).map(g=>g.center),[260,340])
  assert.deepEqual(pairFrames(frames, views[1])[2].matches,[2])
})

test('the odd last frame is padding in one group, never a new observation', () => {
  const last = pairFrames(frames, views[0]).at(-1)
  assert.ok(last.padded)
  assert.equal(last.center, 480)
  assert.deepEqual(last.members.map(m=>m.slot),[12,12])
  for(const view of views.slice(1)) assert.ok(pairFrames(frames,view).every(p=>!p.padded))
})

test('misaligned labels and stale source indices fail at the mapping boundary', () => {
  const one = { indices:[1], time_strings:['<0.0 seconds>'] }
  for (const bad of [{indices:[1,1]}, {indices:[-1]}, {indices:[13]}, {indices:[0,2,4]},
    {time_strings:['<0.8 seconds>']},{time_strings:['unknown']}])
    assert.throws(()=>pairFrames(frames,{...one,...bad}))
})
