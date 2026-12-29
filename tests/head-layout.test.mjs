import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { createMarkdownRenderer } from 'vitepress'
import config from '../docs/.vitepress/config.mjs'
import { headLayout } from '../docs/.vitepress/theme/utils/head-layout.mjs'

const read = p => readFileSync(new URL('../' + p, import.meta.url), 'utf8')
const lab = JSON.parse(read('research/first-edition-review/part06-goals-20261229-labs.json'))

test('split and direct reshape show exactly the pairs measured by torch, including the source position', () => {
  assert.equal(lab.layouts.length, 4)
  for (const c of lab.layouts) {
    const { rows, heads } = headLayout(c.direct, c.changed)
    assert.deepEqual(rows, c.inputs)
    assert.deepEqual(heads.map(head => head.map(p => p.values)), c.heads)
    for (const head of heads) {
      for (const part of head) assert(part.values.every(x => rows[part.position].includes(x)))
    }
    assert.deepEqual(heads.map(head => head[0].values), c.first)
  }
})

test('a round trip alone passes even when a future input has reached the first value', () => {
  for (const direct of [false, true]) {
    const { heads, rows } = headLayout(direct, false)
    const changed = headLayout(direct, true).heads
    const restored = direct ? heads.flat().flatMap(p => p.values)
      : [0, 1].flatMap(t => heads.flatMap(head => head[t].values))
    assert.deepEqual(restored, rows.flat())
    assert.deepEqual(heads[0][0], changed[0][0])
    assert.equal(heads[1][0].values[0] !== changed[1][0].values[0], direct)
  }
})

test('six lesson examples remain searchable with working math and a text explanation of the widget', async () => {
  const md = await createMarkdownRenderer(resolve('docs'), config.markdown, config.base)
  const examples = ['两项分数', '小表行号', '只看形状', '位置改为', '六个数的和', '两项损失分别']
  for (const page of lab.pages) {
    const input = read(page.file)
    const env = () => ({ relativePath: page.file.slice(5), cleanUrls: true })
    for (const html of [await md.renderAsync(input, env()), await config.themeConfig.search.options._render(input, env(), md)]) {
      assert(html.includes(examples[page.order - 601]), page.file)
      assert(html.includes('katex-html') && !html.includes('katex-error'), page.file)
      if (page.order === 603) {
        assert.equal(html.split('id="trace-heads"').length, 2)
        assert(html.includes('全来自位置 1'))
      }
      if (page.order === 606) assert(html.includes('multi-head#trace-heads') && html.includes('id="trace-first-label"'))
    }
  }
})
