import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { createMarkdownRenderer } from 'vitepress'
import config from '../docs/.vitepress/config.mjs'

const root = resolve('docs')
const md = await createMarkdownRenderer(root, config.markdown, config.base)
const index = JSON.parse(readFileSync(resolve(root, '.vitepress/theme/data/catalog.json'), 'utf8'))
const search = config.themeConfig.search.options._render
const read = name => readFileSync(resolve(root, 'zh-cn', name + '.md'), 'utf8')

async function both(name) {
  const env = () => ({ relativePath: 'zh-cn/' + name + '.md', cleanUrls: true })
  const source = read(name)
  return [await md.renderAsync(source, env()), await search(source, env(), md)]
}

for (const [model, paper, id, revisions, labels] of [
  ['seed-spatial','depth-anything-3','da3-version-count',['2511.10647v1','2511.10647v2'],
   ['17/20','18/20','19/20','99.8','85.3','94.8','1.23 毫米']],
  ['seed-continuous','cola','cola-compute',['2605.06548v1','2605.06548v3'],
   ['23.6','22.5','26.2','26.9','H.6','H.7']]
]) {
  test(paper + ' 在正文与搜索中保留原版出处、修订版定位和比较条件', async () => {
    for (const slug of ['papers/'+paper,'models/'+model]) {
      const page = index.find(item => item.slug === slug)
      for (const rev of revisions) {
        assert.ok(page.sources.some(s => s.url === 'https://arxiv.org/abs/' + rev), rev)
      }
    }
    for (const html of await both('papers/'+paper)) {
      assert.doesNotMatch(html, /katex-error/)
      const parts = html.split('id="' + id + '"')
      assert.equal(parts.length, 2)
      const body = parts[1].split(/<h[23] /)[0]
      for (const word of labels) assert.ok(body.includes(word), word)
    }
    for (const html of await both('models/'+model)) {
      assert.ok(html.includes('papers/'+paper+'#'+id))
      assert.doesNotMatch(html, /katex-error/)
    }
  })
}

test('HY4 指向 IndexCache 的具体版本', async () => {
  const hy4 = index.find(item => item.slug === 'models/hunyuan-hy4')
  assert.ok(hy4.sources.some(s => s.url === 'https://arxiv.org/abs/2603.12201v1'))
  for (const html of await both('models/hunyuan-hy4')) assert.doesNotMatch(html, /katex-error/)
})
