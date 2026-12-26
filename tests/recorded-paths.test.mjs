import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import loader from '../docs/.vitepress/theme/data/lab-downloads.data.js'
import { identifyDownload, recordedPath } from '../docs/.vitepress/theme/utils/lab-downloads.mjs'

const read = name => readFileSync(new URL('../' + name, import.meta.url), 'utf8')
const books = loader.load()
const examples = JSON.parse(read('docs/.vitepress/recorded-paths.json'))
const byDigest = new Map(examples.map(row => [row.hash, row]))
const lookup = (hash, name) => recordedPath(identifyDownload(books, hash, name))

test('Associate examples with exact current ZIP bytes even for renamed copies', () => {
  assert.equal(examples.length, 24)
  assert.equal(byDigest.size, examples.length)
  assert.equal(books.filter(b => b.recordedPath).length, examples.length)
  for (const pkg of books) {
    const row = byDigest.get(pkg.hash)
    const match = lookup(pkg.hash.toUpperCase(), 'copy.zip')
    if (row) {
      const { field, member, message } = row
      assert.equal(row.path.split('/').at(-1), pkg.name)
      assert.deepEqual(match, { field, member, message })
      assert.ok(!/([A-Z]:[\\/]|file:\/\/)/i.test(JSON.stringify(match)))
    } else assert.equal(match, null)
  }
})

test('Never present current paths for same-name mismatches, embedded files, originals or historical downloads', () => {
  for (const pkg of books) {
    assert.equal(lookup('0'.repeat(64), pkg.name), null)
    if (pkg.original) assert.equal(lookup(pkg.original, pkg.name), null)
    for (const prev of [...pkg.older, ...pkg.inside]) assert.equal(lookup(prev.hash, pkg.name), null)
  }
  assert.equal(lookup('not a hash', 'index-reuse-v1.zip'), null)
  assert.equal(recordedPath(null), null)
  assert.equal(recordedPath({kind:'current', pkg:books.find(b => b.recordedPath), hash:'wrong'}), null)
})

test('The three verified examples and the resource section link both ways', () => {
  const resources = read('docs/zh-cn/resources/index.md')
  assert.equal(resources.split('{#recorded-paths}').length, 2)
  for (const [file,anchor,entry] of [['index-reuse','fresh-config','verify-workflow.py'],
    ['capability-project','two-reader-states','reader_check_v1.py'],
    ['assistant-research','two-workspaces','reader_check_v1.py']]) {
    const article = read('docs/zh-cn/labs/' + file + '.md')
    assert.equal(article.split('{#'+anchor+'}').length, 2)
    assert.ok(article.includes('](/zh-cn/resources/#recorded-paths)'))
    assert.ok(resources.includes('](/zh-cn/labs/' + file + '#' + anchor + ')'))
    assert.ok(examples.find(r => r.path.includes('-'+file+'/')).message.includes(entry))
  }
})
