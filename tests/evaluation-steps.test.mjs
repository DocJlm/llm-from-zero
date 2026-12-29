import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { createMarkdownRenderer } from 'vitepress'
import config from '../docs/.vitepress/config.mjs'

const read = p => readFileSync(new URL('../' + p, import.meta.url), 'utf8')
const replay = JSON.parse(read('research/first-edition-review/part07-goals-20261229-labs.json'))
const points = JSON.parse(read('docs/.vitepress/theme/data/first-evaluations.json'))

test('best validation loss is chosen only among observed steps at the selected interval', () => {
  assert.deepEqual(points.map(p => p.step), Array.from({ length: 11 }, (_, i) => i * 20))
  assert.deepEqual(replay.choices.map(c => c.winner), [60, 80, 100])
  for (const c of replay.choices) {
    const rows = points.filter(p => p.step % c.interval === 0)
    assert.deepEqual(rows.map(r => r.step), c.steps)
    assert.equal(Math.min(...rows.map(r => r.validation)), rows.find(r => r.step === c.winner).validation)
    assert.equal(Math.min(...rows.map(r => r.training)), rows.at(-1).training)
  }
})

test('target weights explain both the sign reversal and the smaller last update', () => {
  const [known, unknown] = replay.long_minus_short
  assert(known < 0 && unknown > -known)
  assert.equal(((known + unknown) / 392).toFixed(6), '0.052360')
  assert.equal(replay.first.reduce((count, [, , n]) => count + n, 0), 94)
  assert.deepEqual(replay.last_micro, [4, 4, 4, 2])
  assert.equal((replay.last_sum / 14).toFixed(6), '5.099203')
})

test('the four examples remain in both the reading page and local search', async () => {
  const md = await createMarkdownRenderer(resolve('docs'), config.markdown, config.base)
  const needles = ['94 个正确标签', '候选只有 0、100、200', '20.5251 nat', '5.099203']
  const dir = 'docs/zh-cn/course/07-first-training/'
  const files = Object.keys(replay.inputs).filter(p => p.startsWith(dir))
  assert.equal(files.length, 4)
  for (const path of files) {
    const input = read(path)
    const id = Number(input.match(/^order: (\d+)$/m)[1])
    const env = () => ({ relativePath: path.slice(5), cleanUrls: true })
    for (const html of [await md.renderAsync(input, env()), await config.themeConfig.search.options._render(input, env(), md)]) {
      assert(html.includes(needles[id - 701]), path)
      assert(html.includes('katex-html') && !html.includes('katex-error'), path)
      if (id === 702) assert(html.includes('id="sampled-minimum"') && html.includes('first-lm-loss.svg'))
    }
  }
})
