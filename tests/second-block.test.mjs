import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { createMarkdownRenderer } from 'vitepress'
import config from '../docs/.vitepress/config.mjs'

const read = path => readFileSync(new URL('../' + path, import.meta.url), 'utf8')
const data = JSON.parse(read('docs/.vitepress/theme/data/second-block.json'))
const trace = JSON.parse(read('research/first-edition-review/part09b-goals-20261229-labs.json'))
const ids = ['standard', 'reset', 'mask', 'pi']
const row = (mode,position,head) => data.find(r => r.mode === mode && r.position === position && r.head === head)

test('Lab43 each head retains its KV group, phase, and independent mask boundary', () => {
  assert.deepEqual(data, trace.cases)
  assert.equal(data.length, 32)
  for (const mode of ids) for (const pos of [3,4]) for (let h = 0; h < 4; h++) {
    const r = row(mode,pos,h)
    assert.equal(r.kv, h >> 1)
    assert.equal(r.coordinate, mode === 'reset' ? pos - 3 : mode === 'pi' ? pos / 2 : pos)
    assert.equal(r.last, mode === 'mask' ? pos - 3 : pos)
    assert.equal(r.probabilities.length,5)
    assert(Math.abs(r.probabilities.reduce((a,b) => a + b) - 1) < 3e-9)
    r.probabilities.forEach((p,j) => j <= r.last ? assert(p > 0 && p <= 1) : assert.equal(p,0))
  }
})

test('a wrong phase shifts the probabilities but a wrong mask can leave a single key', () => {
  const prob = (mode,h) => row(mode,3,h).probabilities
  assert.deepEqual([prob('standard',0)[2],prob('standard',1)[2],prob('reset',0)[2]], [.238403169,.229980227,.280028074])
  assert.equal(prob('pi',0)[2],.239561033)
  for (let h = 0; h < 4; h++) {
    assert.deepEqual(prob('mask',h),[1,0,0,0,0])
    assert.notDeepEqual(prob('reset',h),prob('standard',h))
    assert.notDeepEqual(prob('pi',h),prob('standard',h))
  }
})

test('both sets of 64 partitions preserve gradients until the old keys and values are detached', () => {
  assert.deepEqual(trace.runs.map(r=>[r.scale,r.count]),[[1,64],[2,64]])
  for (const {maxErrors,detached} of trace.runs) {
    assert(maxErrors.output < 5e-16 && Math.max(...Object.values(maxErrors)) < 4e-15)
    assert(detached.output < 1e-15 && detached.q < 1e-14 && detached.o < 1e-14)
    assert(detached.input > 1 && detached.k > .09 && detached.v > 1.7)
  }
})

test('copy gradients add, and a new head order needs the matching output columns', () => {
  const {gradients,unmatched,permuted} = trace.group
  for (const {first,total,sumError,meanError} of Object.values(gradients)) {
    assert(Math.abs(first[0] + first[1] - total) < 1e-14)
    assert(sumError < 3e-15 && meanError > .1)
  }
  assert(unmatched > .87 && permuted < 2e-16)
})

test('903 and 904 keep the numeric examples and cross-link targets without an interactive client', async () => {
  const md = await createMarkdownRenderer(resolve('docs'), config.markdown, config.base)
  for (const [idx, name] of Object.keys(trace.pages).entries()) {
    const raw = read(name)
    const env = () => ({ relativePath: name.slice(5), cleanUrls: true })
    const anchors = idx ? ['second-block-probabilities','six-cut-points','passkey-prefix'] :
      ['move-query-heads','sum-head-gradients']
    for (const html of [await md.renderAsync(raw, env()), await config.themeConfig.search.options._render(raw, env(), md)]) {
      for (const tag of anchors) assert.equal(html.split('id="' + tag + '"').length, 2, tag)
      for (const value of idx ? ['23.84%', '28.00%', '1.708','22/40'] : ['0.873580', '0.105625', '2.518977']) {
        assert(html.includes(value),value)
      }
      assert(!html.includes('katex-error') && html.includes('katex-html'))
    }
  }
})
