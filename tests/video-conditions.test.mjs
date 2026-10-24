import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import { boundaries, conditionState, localWindow, mergeBlocks } from '../docs/.vitepress/theme/utils/video-conditions.mjs'
test('Five Euler updates have six shifted boundaries, with no extra endpoint evaluation', () => {
  const actual=boundaries(5,7), expected=[1,28/29,21/23,14/17,7/11,0]
  actual.forEach((n,i)=>assert.ok(Math.abs(n-expected[i])<1e-12))
  for(const q of [5,8,16])for(const shift of [1,7,17]){
    const x=boundaries(q,shift);assert.equal(x.length,q+1);assert.equal(x[0],1);assert.equal(x.at(-1),0)
    assert.ok(x.slice(1).every((t,i)=>t<x[i]))
    const s=conditionState({mode:'replace',frame:12,step:q,q,shift})
    assert.equal(s.calls,q);assert.equal(s.next,null);assert.equal(s.outputFrames,13);assert.equal(s.terminal,true)
  }
})
test('First-frame condition axes distinguish all three arms without leaking the image', () => {
  const make=(mode,frame=0)=>conditionState({mode,frame,step:4,q:8,shift:1})
  assert.equal(make('text').video,'固定纯噪声占位');assert.equal(make('text').image,'全零');assert.equal(make('text').mask,0)
  assert.equal(make('replace').video,'干净条件图');assert.equal(make('replace').modelTime,0);assert.equal(make('replace').mask,0)
  assert.equal(make('concat').video,'固定纯噪声占位');assert.equal(make('concat').image,'条件图的RGB');assert.equal(make('concat').mask,1)
  for(const mode of ['text','replace','concat']){const s=make(mode,8);assert.equal(s.image,'全零');assert.equal(s.mask,0);assert.equal(s.modelTime,.5);assert.equal(s.frameTime,.8)}
})
test('Window rows match fixed upstream STA function, including both edges', () => {
  const reference=JSON.parse(fs.readFileSync('research/hunyuan-video-formal-v1/interactive-reference.json','utf8'))
  assert.equal(reference.rows.length,27)
  for(const row of reference.rows)assert.deepEqual(localWindow(row.query,row.width),row.allowed)
  assert.deepEqual(localWindow(0,3),[0,1,2]);assert.deepEqual(localWindow(8,3),[6,7,8])
})
test('Paper AND and code OR keep different keys, including an empty dynamic selection', () => {
  const s=mergeBlocks(1,3,[1,3,5]);assert.deepEqual(s.union,[0,1,2,3,5]);assert.deepEqual(s.intersection,[1])
  const empty=mergeBlocks(8,3,[]);assert.deepEqual(empty.union,[6,7,8]);assert.deepEqual(empty.intersection,[])
  const duplicated=mergeBlocks(1,3,[5,1,1,3]);assert.deepEqual(duplicated,s)
})
test('Invalid discrete inputs do not silently produce misleading teaching arrays', () => {
  assert.throws(()=>boundaries(0,1));assert.throws(()=>boundaries(8,0));assert.throws(()=>localWindow(9,3));assert.throws(()=>localWindow(0,2))
  assert.throws(()=>mergeBlocks(0,3,[9]));assert.throws(()=>conditionState({mode:'text',frame:13,q:8,shift:1,step:0}))
  assert.throws(()=>conditionState({mode:'text',frame:0,q:8,shift:1,step:9}))
})
