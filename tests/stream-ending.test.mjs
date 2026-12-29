import { test } from 'node:test'
import assert from 'node:assert/strict'
import { streamEnding } from '../docs/.vitepress/theme/utils/stream-ending.mjs'

test('a complete Chat marker still needs the end of the HTTP body', () => {
  for (const blank of [true,false]) {
    const ok = streamEnding(blank,true)
    const bad = streamEnding(blank,false)
    assert.equal(ok.status,blank ? 'completed_length' : 'incomplete')
    assert.equal(bad.status,'client_error')
    assert.equal(ok.bytes,bad.bytes)
    assert.equal(ok.events,bad.events)
    assert.equal(ok.events,1+126+2+Number(blank))
  }
})
test('omitting the last LF removes one event, with no implicit defaults', () => {
  assert.equal(streamEnding(true,true).bytes-streamEnding(false,true).bytes,1)
  for (const v of ['false', 0, null, undefined]) {
    assert.throws(()=>streamEnding(v,true),TypeError)
    assert.throws(()=>streamEnding(false,v),TypeError)
  }
})
