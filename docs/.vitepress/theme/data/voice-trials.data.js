// Export digest groups, request IDs, and each observed time to the in-memory WAV.
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { normalizedSHA256 } from '../utils/lab-downloads.mjs'

const base = 'research/first-edition-review/part16-voice-record/'
const savedLesson = '071cf680ba75f1baf89cab49ab537e980c1071acb03790a97a38252ddfbf0ef6'
const read = name => JSON.parse(readFileSync(base + name + '.json', 'utf8'))
function check(ok, id) {
  if (!ok) throw Error('Lab106 文件与请求不对应 ' + id)
}

export function groups({ plan, trials }, lesson, roundtrip) {
  const transcripts = new Map(roundtrip.rows.map(r => [r.id, r]))
  check(transcripts.size === roundtrip.rows.length, 'transcripts')
  const requests = new Map()
  const waves = new Map()
  const hashes = new Set()
  check(lesson.sample_rate === 24000 && plan.ids.length === trials.length, 'plan')
  for (const [i, row] of trials.entries()) {
    const { id, material, speed, voice, samples, condition, chunks, wav_sha256: wav, pcm_sha256: pcm } = row
    check(id === plan.ids[i] && !requests.has(id), id)
    requests.set(id, row)
    if (row.status === 'blocked') {
      check(!wav && !pcm && !chunks.length, id)
      continue
    }
    check(row.status === 'generated' && wav && pcm && normalizedSHA256(wav) === wav &&
      normalizedSHA256(pcm) === pcm && chunks.reduce((n,c) => n + c.samples, 0) === samples, id)
    const { threads, phase } = condition
    check(['warm','cold_process'].includes(phase) && speed === condition.speed, id)
    if (!waves.has(wav)) {
      waves.set(wav, { material, speed, threads, voice, samples, wav, pcm, runs: [] })
      hashes.add(wav)
    }
    const group = waves.get(wav)
    check(group.material === material && group.speed === speed && group.threads === threads &&
      group.voice === voice && group.samples === samples && group.pcm === pcm, id)
    check(Number.isFinite(row.pcm_ready_seconds) && row.pcm_ready_seconds >= 0, id)
    group.runs.push({ id, cold: phase === 'cold_process', readySeconds: row.pcm_ready_seconds })
  }
  for (const sample of lesson.samples) {
    for (const v of sample.variants) {
      const r = requests.get(v.id)
      check(r && r.material === sample.id && r.speed === v.speed && v.status === r.status, v.id)
      if (r.status === 'blocked') {
        check(!v.file && !v.file_sha256, v.id)
        continue
      }
      const group = waves.get(r.wav_sha256)
      check(!group.flac && v.file === v.id + '.flac' && v.samples === r.samples && sample.voice === r.voice, v.id)
      check(v.samples === v.chunk_samples.reduce((n, x) => n + x, 0) &&
        v.chunk_samples.length === r.chunks.length && v.chunk_samples.every((n,i) => n === r.chunks[i].samples) &&
        v.seconds === r.samples / lesson.sample_rate, v.id)
      const hash = transcripts.get(v.id)?.file_sha256
      check(hash && normalizedSHA256(hash) === hash, v.id)
      check(hash === v.file_sha256 && !hashes.has(hash), v.file)
      hashes.add(hash)
      group.flac = hash
      group.selected = v.id
    }
  }
  return [...waves.values()]
}

export default {
  watch: ['../../../../' + base + 'trials.json', '../../../../' + base + 'lesson.json',
    '../../../../' + base + 'roundtrip.json'],
  load() {
    const raw = readFileSync(base + 'lesson.json')
    check(createHash('sha256').update(raw).digest('hex') === savedLesson, 'lesson.json')
    return groups(read('trials'), JSON.parse(raw), read('roundtrip'))
  }
}
