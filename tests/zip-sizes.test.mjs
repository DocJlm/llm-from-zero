import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, statSync } from 'node:fs'
import MarkdownIt from 'markdown-it'
import { downloadSizes, fileSize, readSizes, zipSizes } from '../docs/.vitepress/zip-sizes.mjs'
import { renderForSearch } from '../docs/.vitepress/search-markdown.mjs'
import { planDownloads, redirectDownloads } from '../scripts/stage-pages.mjs'

const read = path => readFileSync(new URL('../' + path, import.meta.url), 'utf8')
const plan = JSON.parse(read('scripts/pages-downloads.json'))
const sizes = readSizes()
const path = '/labs/first-four-labs/first-four-labs.zip'

test('size labels use decimal units, including either side of a rounding boundary', () => {
  assert.deepEqual([0, 998, 1000, 32145, 81372, 999949, 999950, 78222114, 1e9].map(fileSize),
    ['0 B', '998 B', '1 KB', '32.1 KB', '81.4 KB', '999.9 KB', '1 MB', '78.2 MB', '1 GB'])
  for (const n of [-1, 0.5, NaN, '24', Infinity]) assert.throws(() => fileSize(n))
})

test('the size table covers only the current checksums and every byte count matches its ZIP', () => {
  assert.equal(sizes.size, read('docs/public/labs/archive-checksums.txt').trim().split('\n').length)
  assert.deepEqual(sizes.get(path), {download: 32145, unpacked: 81372, files: 21})
  for (const [url, data] of sizes) {
    assert.equal(data.download, statSync(new URL('../docs/public' + url, import.meta.url)).size)
  }
  for (const item of plan.history) assert.ok(!sizes.has('/' + item.path))
  for (const item of plan.release) assert.equal(sizes.get('/' + item.path).download, item.bytes)
})

test('stale or ambiguous entries cannot silently pick up a different label', () => {
  const hash = 'a'.repeat(64)
  const line = hash + '  ' + path.slice(1)
  const data = { [hash]: sizes.get(path) }
  assert.throws(() => downloadSizes(line, {}))
  assert.throws(() => downloadSizes(line, { ...data, stale: data[hash] }))
  assert.throws(() => downloadSizes(line + '\n' + line, data))
  assert.throws(() => downloadSizes(line.replace('labs/', '../'), data))
  assert.throws(() => downloadSizes(line, { [hash]: { ...data[hash], unpacked: -1 } }))
})

test('local links retain their label and size even when a release URL replaces the destination', () => {
  const md = new MarkdownIt().use(zipSizes, sizes)
  md.renderer.rules.link_open = (tokens, i, opts, env, renderer) => renderer.renderToken(tokens, i, opts)
  const { moves } = planDownloads('v1.0.0', plan)
  redirectDownloads(md, moves)
  for (const [key, value] of sizes) {
    const html = md.render('[**实验包**](' + key + ')。')
    assert.ok(html.includes('<a href="' + (moves.get(key)?.url ?? key) + '"><strong>实验包</strong></a><small'))
    assert.ok(html.includes('下载 ' + value.download + ' 字节，解压后 ' + value.files + ' 个文件合计 ' + value.unpacked + ' 字节'))
    assert.ok(html.includes('>ZIP ' + fileSize(value.download) + '</span>'))
    assert.ok(html.includes('>解压 ' + fileSize(value.unpacked) + '</span>'))
    assert.equal(html.split('class="zip-space"').length, 2)
  }
})

test('only live local links get labels and the search renderer receives the original text', async () => {
  const md = new MarkdownIt().use(zipSizes, sizes)
  md.renderAsync = async (source, env) => md.render(source, env)
  const env = { frontmatter: { id: 'test' } }
  const text = ['[第一个]('+path+')', '[第二个]('+path+')', '[网站](https://example.org'+path+')',
    '[说明](/labs/help)', '`[代码]('+path+')`', '![示例]('+path+')'].join(' ')
  assert.equal(md.render(text, env).split('class="zip-space"').length, 3)
  assert.equal(await renderForSearch(text, env, md), new MarkdownIt().render(text))
  assert.ok(md.render(text, env).includes('zip-space'))
})
