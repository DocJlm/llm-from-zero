import test from 'node:test'
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { cells, replay, runCell, inspect } from '../docs/.vitepress/theme/utils/notebook-order.mjs'

const file = name => readFileSync(new URL('../' + name, import.meta.url))
const sha = name => createHash('sha256').update(file(name)).digest('hex')
const prefix = 'research/first-edition-review/notebook-order-20261226-'
const jupyter = JSON.parse(file(prefix + 'kernel.json'))
const packages = JSON.parse(file(prefix + 'package.json'))

test('Rendered cell source matches every cell tested in the live kernels', () => {
  const lesson = file('docs/zh-cn/course/02-computer-python/notebooks-and-scripts.md').toString().replaceAll('\r\n', '\n')
  const section = lesson.split('{#last-run}')[1].split('<NotebookOrder')[0]
  const snippets = Array.from(section.matchAll(/~~~python\n([^~]+?)\n~~~/g), m => m[1])
  assert.deepEqual(snippets, jupyter.sources)
  assert.deepEqual(cells.map(c => c.source), snippets)
  assert.equal(sha(prefix + 'kernel.py'), jupyter.program)
})

test('Seven real kernel runs agree with the fixed three-cell simulation, including errors', () => {
  assert.equal(Object.keys(jupyter.measurements).length, 7)
  for (const [order, run] of Object.entries(jupyter.measurements)) {
    let state = replay('')
    for (const event of run.steps) {
      state = runCell(state, event.cell)
      assert.equal(state.execution, event.execution)
      assert.equal(state.display['ABC'.indexOf(event.cell)], event.output)
    }
    assert.deepEqual(state, replay(order))
    assert.deepEqual(state.display, run.display)
    assert.deepEqual(state.counts, run.counts)
    assert.deepEqual([8, 6, ...Array(state.appended).fill(10)], run.marks)
  }
})

test('Current list, last displayed mean, and execution counters have separate lifetimes', () => {
  const earlier = replay('ACBC')
  const later = replay('ABBC')
  assert.deepEqual(earlier.counts, later.counts)
  assert.notDeepEqual(earlier.display, later.display)
  const stale = runCell(earlier, 'B')
  assert.deepEqual(stale.display, earlier.display)
  assert.match(inspect(stale), /4 项.*3 项/)
  assert.equal(earlier.appended, 1)
  assert.equal(runCell(stale, 'C').display[2], '8.5')
  assert.equal(replay('CB').appended, null)
  assert.equal(replay('BACA').display[1], 'NameError')
  assert.equal(replay('ABBCAC').display[2], '7.0')
  assert.throws(() => replay('AD'), RangeError)
  assert.equal(replay('A' + 'B'.repeat(1000)).recent.length, 8)
})

test('Both downloads still contain the reviewed Lab04 and the published digests', () => {
  assert.equal(sha(prefix + 'package.py'), packages.program)
  assert.equal(sha('research/first-edition-review/notebook-state-pack.py'), packages.builder)
  assert.equal(sha('labs/06-notebook-state/practice-notebook.ipynb'), jupyter.workbook.notebook)
  assert.equal(sha('labs/06-notebook-state/requirements.txt'), jupyter.dependencies)
  assert.equal(jupyter.workbook.matched, 10)
  assert.equal(jupyter.workbook.archive, packages.downloads['labs/notebook-state/notebook-state.zip'])
  assert.equal(Object.keys(packages.downloads).length, 2)
  assert.equal(Object.keys(packages.contents.shared).length, 9)
  for (const [name, hash] of Object.entries(packages.contents.shared)) assert.equal(sha(name), hash, name)
  for (const [path, hash] of Object.entries(packages.downloads)) {
    assert.equal(sha('docs/public/' + path), hash, path)
    const checks = file('docs/public/labs/archive-checksums.txt').toString().split(/\r?\n/)
    assert.ok(checks.includes(hash + '  ' + path))
    const credits = file('docs/public/notices/experiment-packages.txt').toString().replaceAll('\r\n', '\n')
    assert.ok(credits.includes('ZIP SHA-256  ' + hash + '\n  教材路径  ' + path))
  }
  for (const run of packages.runs.slice(1)) {
    assert.deepEqual(run.boundaries.map(v => v.passed), [0, 1, 0, 1, 0, 1])
  }
})
