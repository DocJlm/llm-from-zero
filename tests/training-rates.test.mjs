import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { summarizeRates } from '../docs/.vitepress/theme/utils/training-rates.mjs'

import { execFileSync } from 'node:child_process'

const root = new URL('../', import.meta.url)
function bytes(path) {
  try {
    return readFileSync(new URL(path, root))
  } catch (err) {
    // Only the author's sparse working tree may omit a tracked report.
    if (err.code !== 'ENOENT' || !path.startsWith('labs/')) throw err
    const git = (...args) => execFileSync('git', args, { cwd: root, maxBuffer: 8 * 1024 * 1024 })
    if (git('ls-files', '-t', '--', path).toString().trim() !== 'S ' + path) throw err
    return git('show', ':' + path)
  }
}
const refPath = 'labs/67-training-profiling/results/reference-v1/report.json'
const reference = bytes(refPath)
const profileTable = bytes('research/first-edition-review/reader-path-records-v1.json')
assert.equal(createHash('sha256').update(profileTable).digest('hex'), '44be0235d9551e8d2ae8fac3d71e7a3d82ecd8e8dad6136839222327245911d7')
const refRecord = JSON.parse(profileTable).records.find(r => r.paths.includes(refPath))
const review = JSON.parse(bytes('research/first-edition-review/part12-archives.json'))
const series = JSON.parse(bytes('docs/.vitepress/theme/data/training-rates.json'))
const main = JSON.parse(reference)
const replay = review.checks['67']

test('lab 66 to 68 readers link to versioned files that match the checked reports', () => {
  const manifest = JSON.parse(bytes('research/first-edition-review/part12-bundle.json'))
  const prefix = 'https://github.com/DocJlm/llm-from-zero/blob/main/'
  for (const [lesson, file, count, expected] of [
    ['training-memory-lifecycle', 'labs/66-training-execution/results/reference-v1/observed.json', 1],
    ['training-profiling', 'labs/67-training-profiling/results/reference-v1/report.json', 2],
    ['training-profiling', 'research/first-edition-review/part12-archives.json', 2,
      'be61fa942a9e955e7b760bcaa002fc9cdea8e93aa043c0daec528f4d53ca9bbf'],
    ['activation-recompute', 'labs/68-activation-recompute/results/reference-v1/report.json', 1]
  ]) {
    const source = bytes('docs/zh-cn/course/12-training-systems/' + lesson + '.md').toString('utf8')
    const sha = createHash('sha256').update(bytes(file)).digest('hex')
    if (file === refPath) {
      assert.equal(refRecord.author, manifest.members[file])
      assert.ok([refRecord.author, refRecord.reader].includes(sha))
      for (const id of [refRecord.author, refRecord.reader]) assert.ok(source.includes(id.slice(0, 12)))
    } else {
      assert.equal(sha, expected ?? manifest.members[file])
    }
    assert.equal(source.split(prefix + file).length - 1, count)
    if (lesson === 'training-profiling') assert.ok(source.includes(sha.slice(0, 12)))
  }
})

test('the forty CPU observations retain run, shape and original order', () => {
  assert.equal(main.status, 'failed')
  assert.equal(replay.reference_report_sha256, refRecord.author)
  assert.ok([refRecord.author, refRecord.reader].includes(createHash('sha256').update(reference).digest('hex')))
  assert.equal(review.archive_sha256, JSON.parse(bytes('research/first-edition-review/part12-bundle.json')).sha256)
  assert.equal(review.commands['67'][0].exit, 0)
  assert.equal(replay.checks, 8)
  for (const [id, report] of [['reference', main], ['replay', replay]]) {
    const { rows } = summarizeRates(series[id])
    for (const row of rows) {
      assert.deepEqual(row.ns, report.shapes[row.label].samples_ns)
      const shape = main.shapes[row.label]
      assert.equal(row.targets, shape.targets.flat().length * row.ns.length)
      assert.equal(row.targets, shape.summary.valid_targets)
      if (id === 'reference') assert.equal(row.targetsRate, shape.summary.combined_targets_per_second)
      assert.ok(row.updatesRate <= 800 && row.targetsRate <= 12000)
    }
  }
})

test('the two rankings disagree on replay, with the same twofold difference in targets per step', () => {
  const a = summarizeRates(series.reference)
  const b = summarizeRates(series.replay)
  assert.deepEqual(a.rows.map(s=>s.totalMs), [15.5683,14.8222])
  assert.deepEqual(b.rows.map(s=>s.totalMs), [28.8226,34.0416])
  assert.ok(a.updatesRatio > 1 && b.updatesRatio < 1)
  for (const r of [a,b]) {
    assert.ok(r.targetsRatio > 1)
    assert.ok(Math.abs(r.targetsRatio - 2*r.updatesRatio) < 1e-12)
  }
})

test('aggregate the elapsed time before dividing, reject missing or invalid samples', () => {
  const T4 = [10000000, 30000000, ...Array(8).fill(20000000)]
  const run = { T4, T8: T4 }
  const { rows } = summarizeRates(run)
  assert.equal(rows[0].updatesRate, 50)
  assert.equal(rows[0].targetsRate, 400)
  const invalid = [0, -2, 1.5, '1', true, Infinity, NaN, Number.MAX_SAFE_INTEGER]
  for (const T8 of [null, [], Array(10), T4.slice(1), ...invalid.map(n => [...T4.slice(1), n])]) {
    assert.throws(() => summarizeRates({ T4,T8 }),RangeError)
  }
})
