import { test } from 'node:test'
import assert from 'node:assert/strict'
import { windowTarget as row } from '../docs/.vitepress/theme/utils/window-target.mjs'

test('a repeated punctuation mark has a position as well as a token', () => {
  assert.equal(row(1,4).context,'我、学、AI')
  assert.equal(row(3,4).context,'AI')
  assert.notEqual(row(1,4).loss,row(3,4).loss)
  assert.notEqual(row(1,8).context,row(3,8).context)
  assert.equal(row(1,8).loss,row(3,8).loss)
})
test('a missed position can still serve as history', () => {
  assert.equal(row(4,4).loss,'漏计')
  assert.equal(row(4,5).context,'。')
  assert.equal(row(4,8).loss,'漏计')
  for (let p=1;p<=8;p++) {
    assert.equal(row(4,p).bpb,'不报告')
    assert.equal(row(4,p).targets,6)
    assert.equal(row(1,p).bpb,'0.487334')
    assert.equal(row(3,p).bpb,'0.540513')
  }
})
test('no other stride or position is included', () => {
  for (const p of [0,9,'1',2.5]) assert.throws(()=>row(1,p), RangeError)
  assert.throws(()=>row(2,4), RangeError)
})
