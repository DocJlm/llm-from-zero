import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { join } from 'node:path'
import { createMarkdownRenderer, resolvePages } from 'vitepress'
import config from '../docs/.vitepress/config.mjs'

const root = fileURLToPath(new URL('../docs/', import.meta.url))
const catalog = JSON.parse(readFileSync(join(root, '.vitepress/theme/data/catalog.json'), 'utf8'))
const render = config.themeConfig.search.options._render
const env = () => ({ relativePath: 'zh-cn/test.md', cleanUrls: true })
const renderer = () => createMarkdownRenderer(root, config.markdown, config.base)

test('Lab114 的断开连接说明保留两种检索词，第 506 课能按分批练习的标题定位', async () => {
  const md = await renderer()
  const split = config.themeConfig.search.options.miniSearch.options.tokenize
  for (const [path,heading,queries] of [
    ['labs/multimodal-evidence-assistant','安装后先检查自己的工作库',['连接失效 按钮','连接已失效 按钮']],
    ['course/05-text-language/perplexity','last-batch-rank',['难样本 权重','把难样本放在最后']]
  ]) {
    const relativePath='zh-cn/'+path+'.md'
    const body=await render(readFileSync(join(root,relativePath),'utf8'),{...env(),relativePath},md)
    const part=body.split(/(?=<h[1-6]\b)/).find(section=>section.startsWith('<h')&&section.split('</h')[0].includes(heading))
    assert.ok(part,heading)
    const words=new Set(split(part.replace(/<[^>]+>/g,''),'text'))
    for (const query of queries) for(const token of split(query)) assert.ok(words.has(token),query+' 缺少 '+token)
  }
})

test('第 1510 课的交互问题在搜索和阅读两种渲染中都有直达标题', async () => {
  const md = await renderer()
  const relativePath = 'zh-cn/course/15-applications/retrieval-answer-evaluation.md'
  const source = readFileSync(join(root, relativePath), 'utf8')
  const context = () => ({ ...env(), relativePath })
  for (const html of [await render(source, context(), md), await md.renderAsync(source, context())]) {
    assert.match(html, /<h4 id="third-result"[^>]*>只换第三名，能多找到一份依据吗？/)
    assert.equal(html.split('id="third-result"').length, 2)
    const section = html.split('id="third-result"')[1].split('<h4')[0]
    assert.ok(section.includes('H08_group_first_then_cutoff'))
    assert.ok(html.includes('id="filter-order"') && html.includes('id="page-hit"'))
  }
})

test('VitePress routes consist of the root and catalog pages, never Markdown attachments', async () => {
  const site = { srcDir: root, userConfig: config }
  await resolvePages(site, true)
  assert.deepEqual(site.pages, ['index.md', ...catalog.map(p => 'zh-cn/' + p.slug + '.md')].sort())
})

test('the search pass keeps math titles on one line and the article keeps KaTeX and its old anchor', async () => {
  const md = await renderer()
  const gemma = readFileSync(join(root, 'zh-cn/models/gemma-history.md'), 'utf8')
  const line = gemma.split(/\r?\n/).find(s => s.startsWith('### 4. 27B'))
  assert.ok(line)
  const input = line + '\n\n正文用 $a$。'
  const shared = env()
  const search = await render(input, shared, md)
  const page = await md.renderAsync(input, shared)
  const anchor = '_4-27b每头128维-分母能直接写成-sqrt-128-吗'
  for (const html of [search, page]) {
    assert.ok(html.includes('id="' + anchor + '"'))
    assert.ok(html.includes('href="#' + anchor + '"'))
    assert.ok(html.includes('aria-label="定位到“4. 27B每头128维，分母能直接写成128 的平方根吗？”"'))
    assert.ok(html.split('</h3>')[1].includes('class="katex"'))
  }
  assert.match(search, /<h3 .*?>4\. 27B每头128维，分母能直接写成128 的平方根吗？ <a .*?<\/a><\/h3>/)
  assert.doesNotMatch(search.split('</h3>')[0], /katex|ignore-header/)
  assert.match(page, /class="ignore-header"><span[^>]*class="katex"/)
  assert.match(page, /hidden aria-hidden="true"[^>]*>128 的平方根<\/span>/)
})

test('search and article renders can share one renderer without losing math, code or escaping', async () => {
  const md = await renderer()
  const source = '## 计算 $a<b$ 与 $d$、`$x$` {#math-test}\n\n正文。'
  const pairs = await Promise.all(Array.from({length: 6}, (_, i) =>
    i % 2 ? md.renderAsync(source, env()) : render(source, env(), md)))
  for (const [i, html] of pairs.entries()) {
    assert.ok(html.includes('href="#math-test"'))
    assert.equal(html.match(/class="katex"/g)?.length ?? 0, i % 2 ? 2 : 0)
    assert.ok(html.includes('a&lt;b'))
    assert.ok(html.includes('$x$'))
  }
  assert.equal(await render('---\nsearch: false\n---\n# 内容', env(), md), '')
})
