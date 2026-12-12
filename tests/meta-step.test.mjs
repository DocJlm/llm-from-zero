import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { compileStyle, parse } from 'vue/compiler-sfc'

const record = JSON.parse(readFileSync(new URL('../labs/201-meta-step/observed.json', import.meta.url)))
function num(raw) {
  const [n, d = 1] = String(raw).split('/').map(Number)
  return n / d
}
const near = (a,b) => assert.ok(Math.abs(a-b) < 1e-12, [a,b].join(' vs '))

test('receipt gradients match the closed form at every step count, including flat and reversing maps', () => {
  const seen = new Set()
  for (const row of record.grid) {
    const b = (1 - 4*num(row.alpha)) ** row.steps
    const key = [row.alpha, row.steps].join(':')
    assert.ok(!seen.has(key))
    seen.add(key)
    near(num(row.slope), b)
    near(num(row.central), -b * (1+b)/2)
    for(const [candidate, factor] of [[row.full,b], [row.first,1]]) {
      const start = (1+b) * factor/4
      const prediction = .5 + b*(start-.5)
      near(num(candidate.start), start)
      near(num(candidate.adapted), prediction)
      near(num(candidate.loss), .5*(prediction-1)**2)
    }
  }
  assert.equal(seen.size, 20)
})

test('receipt scores use independent held-out shops and both methods see the same test budget', () => {
  assert.deepEqual(record.held_out.map(num), [.5, 1.5])
  assert.deepEqual(record.train.map(num), [0, 1, 2])
  for(const [name, w] of [['meta',2/3], ['pooled',8/5]]) {
    const run = record.held_out_results[name]
    near(num(run.start), w)
    assert.deepEqual(run.scores.map(r=>r.steps), [0,1,2,3,10])
    for (const s of run.scores) {
      const values = [.5,1.5].map(m=>.5*((w-m-.5)*(-.6)**s.steps-.5)**2)
      values.forEach((v,j)=>near(num(s.losses[j]), v))
      near(num(s.mean), (values[0]+values[1])/2)
    }
  }
})

test('the receipt palette is limited to its Vue component', () => {
  const filename = 'MetaStep.vue'
  const raw = readFileSync(new URL('../docs/.vitepress/theme/components/'+filename,import.meta.url),'utf8')
  const style = parse(raw, {filename}).descriptor.styles[0]
  const css = compileStyle({filename, id:'data-v-local', scoped:style.scoped, source:style.content})
  assert.deepEqual(css.errors, [])
  assert.match(css.code, /\.dark\s+\.meta-step\[data-v-local\]\s*\{[^}]*--sea:/)
  assert.doesNotMatch(css.code, /\.dark\s*\{[^}]*--sea:/)
})
