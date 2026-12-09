import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import MarkdownIt from 'markdown-it'
import { planDownloads, verifyFile, redirectDownloads, waitForSitemap } from '../scripts/stage-pages.mjs'
import { mkdtemp, writeFile, unlink, rmdir } from 'node:fs/promises'
import { join } from 'node:path'
import { tmpdir } from 'node:os'

const files = JSON.parse(readFileSync(new URL('../scripts/pages-downloads.json', import.meta.url)))
const tag = 'reader-v1'

test('a partial sitemap must finish before counting even when the build already returned', async () => {
  const folder = await mkdtemp(join(tmpdir(), 'pages-sitemap-'))
  const file = join(folder, 'sitemap.xml')
  try {
    await writeFile(file, '<urlset>')
    await assert.rejects(waitForSitemap(file, 1), /incomplete/)
    const ready = waitForSitemap(file, 50)
    await writeFile(file, '<urlset><url></url></urlset>\n')
    await ready
  } finally {
    await unlink(file)
    await rmdir(folder)
  }
})

test('the release plan rewrites only matching Markdown links', () => {
  const md = new MarkdownIt()
  const sample = files.release[0]
  const href = '/' + sample.path
  const source = '[下载](' + href + ') [其他](/labs/small.zip) `' + href + '`'
  const original = md.render(source)
  // The default MarkdownIt renderer can render an unconfigured link directly.
  md.renderer.rules.link_open ??= (tokens, i, opts, env, self) => self.renderToken(tokens, i, opts)
  const { moves } = planDownloads(tag, files)
  redirectDownloads(md, moves)
  const url = 'https://github.com/DocJlm/llm-from-zero/releases/download/reader-v1/' + sample.path.split('/').at(-1)
  assert.equal(md.render(source), original.replace('href="' + href + '"', 'href="' + url + '"'))
  assert.ok(original.includes('href="' + href + '"'))
})

test('rejects ambiguous paths, duplicate asset names and invalid tags', () => {
  for (const version of [undefined, '../tmp', 'v1?x', 'v1/2', 'a..b', 'v2.lock']) {
    assert.throws(() => planDownloads(version, files))
  }
  const entry = files.release[0]
  const invalid = items => assert.throws(() => planDownloads(tag, { release: items, history: [] }))
  invalid([])
  invalid([entry, entry])
  invalid([entry, { ...entry, path: 'labs/test/' + entry.path.split('/').at(-1) }])
  invalid([{ ...entry, path: 'labs/../other.zip' }])
  invalid([{ ...entry, bytes: 2 ** 31 }])
  invalid([{ ...entry, sha256: 'invalid' }])
  assert.throws(() => planDownloads(tag, { release: [entry], history: [entry] }))
})

test('a same-size edit to any approved asset is detected', () => {
  const entry = [...files.release].sort((a, b) => a.bytes - b.bytes)[0]
  const data = readFileSync(new URL('../docs/public/' + entry.path, import.meta.url))
  verifyFile(data, entry)
  data[0] ^= 1
  assert.throws(() => verifyFile(data, entry), /file changed/)
})
