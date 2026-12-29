import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import test from 'node:test'
import { createMarkdownRenderer } from 'vitepress'
import config from '../docs/.vitepress/config.mjs'
import { budgets, compareLengths } from '../docs/.vitepress/theme/utils/compare-lengths.mjs'

const read = name => readFileSync(new URL('../' + name, import.meta.url), 'utf8')
const trace = JSON.parse(read('research/first-edition-review/part09a-goals-20261229-labs.json'))

function operations(shapes, dims) {
  // Each row is [batch?, m, k, n, calls] for (m,k) @ (k,n).
  return shapes.filter(row => row.length === dims + 2)
    .reduce((n, row) => n + 2 * row.reduce((a, b) => a * b, 1), 0)
}

for (const fixed of ['tokens', 'steps']) {
  test('Lab41 operand shapes match both lengths with fixed ' + fixed, () => {
    assert.deepEqual(budgets.map(([id]) => id), trace.cases.map(c => c.model))
    for (const variant of trace.cases) {
      const shown = compareLengths(variant.model, fixed)
      for (const key of ['parameters', 'matrix', 'weights', 'adam']) assert.equal(shown[key], variant[key])
      assert.deepEqual(shown.runs.map(r => r.length), [4, 8])
      for (const [i, run] of shown.runs.entries()) {
        const item = variant.rows[i]
        const shapes = [...item.forward.shapes, ...item.backward.shapes]
        const steps = fixed === 'tokens' && i === 0 ? 200 : 100
        const projection = operations(shapes, 2) * steps
        const core = operations(shapes, 3) * steps
        const tokens = steps * 2 * item.length
        assert.deepEqual(run, {
          length: item.length, steps, tokens, projection, core, total: projection + core,
          rough: 6 * variant.parameters * tokens, cache: item.cache
        })
      }
    }
  })
}

test('tying changes 6ND, and adding KV heads changes cache without changing attention core', () => {
  const [a, b, c, d] = budgets.map(([id]) => compareLengths(id, 'tokens').runs[1])
  assert.equal(a.total, 7968000)
  assert.equal(a.rough, 6566400)
  assert.equal(a.total - a.rough, 2150400 - 748800)
  assert.equal(a.total, b.total)
  assert.notEqual(a.rough, b.rough)
  assert.equal(c.total - a.total, 6 * 144 * 1600)
  assert.equal(d.cache, 2 * a.cache)
  assert.equal(a.core, d.core)
  assert.equal(d.total - a.total, 6 * 84 * 1600)
  assert.throws(() => compareLengths('base', 'cost'), RangeError)
  assert.throws(() => compareLengths('bad', 'tokens'), RangeError)
})

test('the 12.5M limit excludes solutions introduced by squaring a negative residual', () => {
  const target = 1 + 4 / Math.sqrt(50) + 8 / Math.sqrt(200)
  const left = x => target - (1 + 4 / Math.sqrt(x))
  assert.equal(left(12.5), 0)
  assert(left(10) < 0)
  const y = (8 / left(10)) ** 2
  assert(y > 0 && 1 + 4 / Math.sqrt(10) + 8 / Math.sqrt(y) > target)
  assert(Math.abs((8 / left(25)) ** 2 - trace.surface.at25Millions) < 1e-9)
  assert.equal(trace.surface.best, 341)
  assert.equal(trace.surface.gap.toFixed(10), '0.0000007955')
})

test('901 and 902 keep the arithmetic and section anchors in both article and search HTML', async () => {
  const md = await createMarkdownRenderer(resolve('docs'), config.markdown, config.base)
  const pages = Object.keys(trace.pages)
  assert.equal(pages.length, 2)
  for (const [i, name] of pages.entries()) {
    const raw = read(name)
    const env = () => ({ relativePath: name.slice(5), cleanUrls: true })
    const anchors = i ? ['between-two-grid-points', 'read-both-counts', 'finite-token-limit'] :
      ['reconcile-training-cost', 'same-token-budget', 'trace-dense-products']
    for (const html of [await md.renderAsync(raw, env()), await config.themeConfig.search.options._render(raw, env(), md)]) {
      assert(!html.includes('katex-error') && html.includes('katex-html'))
      for (const tag of anchors) assert.equal(html.split('id="' + tag + '"').length, 2, tag)
      for (const needle of i ? ['8,672,194,560', '0.0000007955', '有限'] : ['6,892,800', '1,075,200', '53,120']) {
        assert(html.includes(needle), needle)
      }
    }
  }
})
