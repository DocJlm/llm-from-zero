import { test } from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { collapse, ctcExample, enumeratePaths, greedyPath, unionSeconds, timestampSeconds, recordJson } from '../docs/.vitepress/theme/utils/speech-recognition.mjs'
const root = new URL('../', import.meta.url)
const saved = JSON.parse(fs.readFileSync(new URL('docs/.vitepress/theme/data/speech-recognition-examples.json', root)))
function fixture(path) {
  try {
    return fs.readFileSync(new URL(path, root))
  } catch (err) {
    // Keep the normal missing-file failure unless Git deliberately omitted this input.
    if (err.code !== 'ENOENT') throw err
    const git = (...args) => execFileSync('git', args, { cwd: root, maxBuffer: 8 * 1024 * 1024 })
    if (git('ls-files', '-t', '--', path).toString().trim() !== 'S ' + path) throw err
    return git('show', ':' + path)
  }
}

const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-12, a + ' != ' + b)

test('computed record text is stable for observed Node/Chrome log difference; saved evidence is unrounded', () => {
  const node = { loss: .8675005677047232, posterior: null }
  const chrome = { loss: .8675005677047231, posterior: null }
  assert.equal(recordJson(node, true), recordJson(chrome, true))
  assert.deepEqual(JSON.parse(recordJson(node)), node)
  assert.equal(node.loss, .8675005677047232)
})

test('every exported source still matches the frozen artifact identity', () => {
  for (const source of saved.sources) {
    const bytes = fixture(source.path)
    assert.equal(bytes.length, source.bytes)
    assert.equal(createHash('sha256').update(bytes).digest('hex'), source.sha256)
  }
})
test('collapse agrees with all eight frozen cases and preserves ordinary spaces', () => {
  for (const c of saved.ctc.checks.C01) assert.deepEqual(collapse(c.path).label, c.expected)
  assert.deepEqual(collapse([1, 3, 3, 1]).label, [1, 3, 1])
  assert.deepEqual(collapse([1, 0, 1]).label, [1, 1])
  assert.throws(() => collapse(Array(13).fill(0)))
  assert.throws(() => collapse([NaN]))
})
test('all27 browser paths and all9 aggregate labels agree with frozen Python enumeration', () => {
  const actual = enumeratePaths(saved.ctc.probabilities)
  assert.equal(actual.length, 27)
  actual.forEach((p, i) => {
    assert.deepEqual(p.path, saved.ctc.paths[i].path)
    assert.deepEqual(p.label, saved.ctc.paths[i].label)
    near(p.probability, saved.ctc.paths[i].probability)
  })
  const labels = [...new Set(saved.ctc.paths.map(p => JSON.stringify(p.label)))].map(JSON.parse)
  assert.equal(labels.length, 9)
  for (const label of labels) {
    const ref = saved.ctc.paths.filter(p => JSON.stringify(p.label) === JSON.stringify(label)).reduce((a, p) => a + p.probability, 0)
    const r = ctcExample(saved.ctc.probabilities, label)
    near(r.mass, ref); near(r.dpMass, ref)
  }
})
test('forward grid, posterior and logits gradient match independently saved Python/Torch values', () => {
  const r = ctcExample(saved.ctc.probabilities, [1, 2])
  r.alpha.forEach((row, t) => row.forEach((v, s) => near(v, saved.ctc.checks.C03.alpha_probability[t][s])))
  r.posterior.forEach((row, t) => row.forEach((v, k) => near(v, saved.ctc.checks.C05.posterior[t][k])))
  r.gradient.forEach((row, t) => row.forEach((v, k) => near(v, saved.ctc.checks.C06.torch_gradient[t][k])))
  near(r.loss, saved.ctc.checks.C06.torch_loss)
})
test('empty target has positive mass; impossible and zero-supported targets have no posterior', () => {
  near(ctcExample(saved.ctc.probabilities, []).mass, .02)
  near(ctcExample(saved.ctc.probabilities, [1, 1]).mass, .06)
  for (const r of [ctcExample(saved.ctc.probabilities.slice(0, 2), [1, 1]), ctcExample([[1, 0]], [1])]) {
    assert.equal(r.mass, 0); assert.equal(r.dpMass, 0)
    assert.equal(r.posterior, null); assert.equal(r.gradient, null); assert.equal(r.loss, null)
  }
  for (const table of [[], [[.5, NaN]], [[.5, .4]], [[-.1, 1.1]], [[.5, .5], [.2, .3, .5]]]) assert.throws(() => ctcExample(table, []))
  assert.throws(() => ctcExample(saved.ctc.probabilities, [0]))
})
test('two search counterexamples keep greedy, full mass and pruned mass distinct', () => {
  const a = saved.search.greedy_misses, b = saved.search.beam1_differs
  assert.deepEqual(greedyPath(a.probabilities).label, [])
  near(ctcExample(a.probabilities, [1]).mass, .64)
  near(a.traces.beam1.trace.at(-1).mass_after_pruning, .36)
  assert.deepEqual(greedyPath(b.probabilities).label, [1, 2])
  assert.deepEqual(b.traces.beam1.best, [1])
  near(ctcExample(b.probabilities, [1]).mass, .515)
  near(b.traces.beam1.distribution[0].retained_mass, .48)
})
test('timestamp offsets and interval unions preserve units and do not count retries twice', () => {
  near(timestampSeconds(50418, 50364, 30), 31.08)
  near(timestampSeconds(50464, 50364, 30), 32)
  near(timestampSeconds(51865, 50365), 30)
  assert.throws(() => timestampSeconds(50363, 50364))
  assert.throws(() => timestampSeconds(50364, 50364, NaN))
  assert.equal(unionSeconds([[0, 30], [10, 40], [10, 40]]), 40)
  assert.equal(unionSeconds([[5, 12], [40, 45]]), 12)
  assert.equal(unionSeconds([]), 0)
  const l15 = saved.controls.L15
  assert.equal(unionSeconds(l15.decode_calls.map(c => [c.counter_window_start_frame / 100, (c.counter_window_start_frame + c.counter_valid_frames) / 100])), 65)
  assert.equal(unionSeconds(l15.output.segments.map(s => [s.start, s.end])), 35)
  assert.throws(() => unionSeconds([[2, 1]]))
})
test('metric policies preserve null denominators, >100% errors and incomplete manifest status', () => {
  const a = saved.pairs.T05.raw_codepoints.alignment
  assert.equal(a.N, 0); assert.equal(a.I, 2); assert.equal(a.rate, null)
  assert.equal(saved.over100.alignment.rate, 3)
  const c = saved.corpora
  near(c.first_success.scored_subset.rate, 3 / 11)
  near(c.first_success.scored_subset.macro_nonempty_reference_rate, 1 / 15)
  near(c.last_success.scored_subset.rate, 2 / 11)
  assert.equal(c.first_success.full_manifest_score, null)
  assert.equal(c.explicit_failure_E.rows.at(-1).state, 'failed')
  assert.equal(c.actual_empty_E.rows.at(-1).hypothesis, '')
  near(c.actual_empty_E.full_manifest_score.rate, 7 / 15)
})
