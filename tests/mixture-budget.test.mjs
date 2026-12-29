import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { createMarkdownRenderer } from 'vitepress'
import config from '../docs/.vitepress/config.mjs'
import { mixtureEvents } from '../docs/.vitepress/theme/utils/mixture-budget.mjs'

const read = p => readFileSync(new URL('../' + p, import.meta.url), 'utf8')
const folder = 'labs/37-data-mixture-packing/outputs/cpu-float64-20260920/'
const data = JSON.parse(read('docs/.vitepress/theme/data/mixture-draws.json'))
const vocab = ['PAD', 'BOS', 'EOS', ...JSON.parse(read(folder + 'vocabulary.json')).characters]
const lab = JSON.parse(read('research/first-edition-review/part08-goals-20261229-labs.json'))

for (const plan of ['uniform_documents', 'desired_tokens', 'power_tokens']) {
  test(plan + ' matches every event including partial documents and repeated positions', () => {
    const events = mixtureEvents(data, plan)
    const source = read(folder + plan + '-events.jsonl').trim().split(/\r?\n/).map(line => JSON.parse(line))
    assert.equal(events.length, 256)
    assert.equal(source.length, events.length)
    const seen = new Set()
    const counts = { concept: 0, code: 0, qa: 0 }
    for (const e of source) {
      const key = e.id + ':' + e.target_offset
      const fresh = !seen.has(key)
      seen.add(key)
      counts[e.domain]++
      assert.deepEqual(events[e.index], {
        id: e.id, offset: e.target_offset, input: vocab[e.input_token], target: vocab[e.target_token],
        unique: seen.size, fresh, counts
      })
    }
  })
}

test('the same budget change can either extend coverage or revisit an existing position', () => {
  const a = mixtureEvents(data, 'desired_tokens')
  const b = mixtureEvents(data, 'power_tokens')
  assert.deepEqual([a[76].unique, a[77].unique, a[77].target], [64, 65, '数'])
  assert.deepEqual([b[76].unique, b[77].unique, b[77].target], [75, 75, '指'])
  assert.equal(a[193].unique, 99)
  assert.equal(a[255].unique, 124)
  assert.throws(() => mixtureEvents(data, 'missing'), RangeError)
  assert.throws(() => mixtureEvents({ ...data, draws: { short: ['c01'] } }, 'short'), RangeError)
})

test('compiled examples remain readable with local search and without interaction', async () => {
  const md = await createMarkdownRenderer(resolve('docs'), config.markdown, config.base)
  const examples = ['aeab91fe', '漏检真的跨过了', '覆盖数从 64 变成 65', '第二个 BOS 只能读自己', '7.615426', '5.738027']
  const pages = Object.keys(lab.inputs).filter(p => p.startsWith('docs/zh-cn/course/08-data-pretraining/'))
  assert.equal(pages.length, 6)
  for (const path of pages) {
    const input = read(path)
    const id = Number(input.match(/^order: (\d+)$/m)[1])
    const env = () => ({ relativePath: path.slice(5), cleanUrls: true })
    for (const html of [await md.renderAsync(input, env()), await config.themeConfig.search.options._render(input, env(), md)]) {
      assert(html.includes(examples[id - 801]), path)
      assert(!html.includes('katex-error'), path)
      if (id !== 801) assert(html.includes('katex-html'), path)
    }
  }
})
