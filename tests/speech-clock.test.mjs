import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import loader from '../docs/.vitepress/theme/data/voice-trials.data.js'
import { boundaries, remaining, matchWave, playhead } from '../docs/.vitepress/theme/utils/speech-clock.mjs'

const base = 'research/first-edition-review/part16-voice-record/'
const rows = JSON.parse(readFileSync(base + 'trials.json')).trials
const variants = JSON.parse(readFileSync(base + 'lesson.json')).samples.flatMap(s => s.variants)
const waves = loader.load()

test('Lab106 resumes inside each block and at both ends of the recorded timeline', () => {
  let count = 0
  for (const trial of variants) {
    const parts = boundaries(trial)
    const row = rows.find(r => r.id === trial.id)
    if (row.status === 'blocked') {
      assert.deepEqual(parts, [])
      continue
    }
    count++
    let sum = 0
    for (const [i,c] of row.chunks.entries()) {
      assert.deepEqual(parts[i], { start: sum, end: sum + c.samples })
      for (const start of [sum, sum+1, sum + c.samples-1]) {
        const schedule = remaining(parts, start)
        assert.equal(schedule.length, row.chunks.length - i)
        let cursor = start
        for (const piece of schedule) {
          assert.equal(piece.start, cursor)
          assert.equal(piece.delay, cursor - start)
          assert.ok(piece.length > 0)
          cursor += piece.length
        }
        assert.equal(cursor, trial.samples)
      }
      sum += c.samples
    }
    assert.deepEqual(remaining(parts, sum), [])
  }
  assert.equal(count, 29)
})

test('the clock clamps before start and after end and rejects bad schedules', () => {
  assert.equal(playhead(1200, -0.04, 24000, 94800), 1200)
  assert.equal(playhead(1200, 0.5, 24000, 94800), 13200)
  assert.equal(playhead(1200, 5, 24000, 94800), 94800)
  assert.throws(() => boundaries({ chunk_samples:[12,0], samples:12 }))
  assert.throws(() => boundaries({ chunk_samples:[12], samples:13 }))
  for (const bad of [-1,1.5,101]) assert.throws(() => remaining([{start:0,end:100}], bad))
})

test('local playback requires the selected WAV, even for equal durations', () => {
  for (const w of waves.filter(w => w.selected)) {
    assert.equal(matchWave(waves,w.selected,w.wav), w.samples)
    const wrong = waves.filter(v => v !== w).map(v => v.wav)
    for (const other of [w.pcm,w.flac,'',undefined,...wrong]) {
      assert.throws(() => matchWave(waves,w.selected,other))
    }
  }
  assert.throws(() => matchWave(waves, 'D03-0002', waves[0].wav))
})
