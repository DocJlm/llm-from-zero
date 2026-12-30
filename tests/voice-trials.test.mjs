import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import loader, { groups } from '../docs/.vitepress/theme/data/voice-trials.data.js'

const data = loader.load()
const rows = data.flatMap(g => g.runs)
const source = name => JSON.parse(readFileSync('research/first-edition-review/part16-voice-record/' + name + '.json'))
const transcript = source('roundtrip')
const record = source('trials')
const lesson = source('lesson')
const lookup = id => data.find(w => w.runs.some(r => r.id === id))

test('Lab106 records preserve all successful requests and never group missing output as a file', () => {
  const generated = record.trials.filter(t => t.status === 'generated')
  assert.equal(record.trials.length, 204)
  assert.equal(generated.length, 195)
  assert.deepEqual(rows.map(r => r.id).sort(), generated.map(r => r.id).sort())
  assert.equal(data.length, 62)
  assert.equal(data.filter(g => g.selected).length, 29)
  assert.equal(data.filter(g => g.selected).flatMap(g => g.runs).length, 94)
  assert.equal(new Set(data.flatMap(g => [g.wav, g.flac]).filter(Boolean)).size, 91)
  for (const item of generated) {
    const w = lookup(item.id)
    assert.equal(w.wav, item.wav_sha256)
    assert.equal(w.pcm, item.pcm_sha256)
    assert.equal(w.samples, item.samples)
    assert.equal(w.runs.find(r => r.id === item.id).readySeconds, item.pcm_ready_seconds)
    assert.ok(w.samples * 2 + 44 < 8 * 1024 * 1024)
    assert.equal(w.runs.find(r => r.id === item.id).cold, item.condition.phase === 'cold_process')
  }
  assert.ok(JSON.stringify(data).length < 32000)
})

test('One E05 WAV has six requests but the FLAC represents just one of them', () => {
  const e = lookup('D03-0011')
  assert.equal(e.selected, 'D03-0011')
  assert.equal(e.material, 'E05')
  assert.equal(e.samples, 94800)
  assert.deepEqual(e.runs.map(r => r.id), ['D02-0019','D02-0099','D02-0131','D03-0011','D03-0023','D03-0053'])
  assert.equal(new Set([e.pcm, e.wav, e.flac]).size, 3)
})

test('Equal duration, text and even thread count do not identify the signal', () => {
  const a = lookup('D02-0002'), b = lookup('D02-0015')
  for (const key of ['material','speed','voice','threads','samples']) assert.equal(a[key], b[key])
  assert.equal(a.material, 'E01')
  assert.deepEqual(a.runs, [{id: 'D02-0002', cold: true, readySeconds: record.trials.find(r => r.id === 'D02-0002').pcm_ready_seconds}])
  assert.ok(!a.flac)
  assert.equal(b.runs.length, 3)
  assert.notEqual(a.pcm, b.pcm)
  assert.notEqual(a.wav, b.wav)
  assert.equal(lookup('D02-0005').runs.length, 4)
})

test('Lab106 rejects a missing WAV digest, reused request, ambiguous group and edited FLAC digest', () => {
  const reject = edit => {
    const clone = structuredClone(record)
    edit(clone.trials)
    assert.throws(() => groups(clone, lesson, transcript), /Lab106 .*D02-000[12]$/)
  }
  reject(t => { delete t[0].wav_sha256 })
  reject(t => { t[0].pcm_ready_seconds = -1 })
  reject(t => { t[1].pcm_ready_seconds = NaN })
  reject(t => { t[1].id = t[0].id })
  reject(t => { t[1].wav_sha256 = t[0].wav_sha256 })
  const bad = structuredClone(transcript)
  bad.rows.find(r => r.id === 'D02-0015').file_sha256 = '0'.repeat(64)
  assert.throws(() => groups(record, lesson, bad), /D02-0015\.flac/)
})
