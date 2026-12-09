import assert from 'node:assert/strict'
import { test } from 'node:test'
import { readFileSync } from 'node:fs'
import MiniSearch from 'minisearch'
import { bookBuildMemory } from '../docs/.vitepress/book-build-memory.mjs'
import { makeLoader } from '../docs/.vitepress/search-reuse.mjs'
import { tokenizeSearch } from '../docs/.vitepress/search-tokenizer.mjs'

function options() {
  return { fields: ['title', 'titles', 'text'], storeFields: ['title', 'titles'], tokenize: tokenizeSearch,
    searchOptions: { fuzzy: false, prefix: true, combineWith: 'AND', boost: { title: 4, text: 2, titles: 1 } } }
}
function fixture(title = '十秒为什么要按 243 帧算') {
  const index = new MiniSearch(options())
  index.addAll([{ id: 'a', title, titles: ['带读'], text: '视频长度' },
    { id: 'b', title: '模型卡上的 8B', titles: ['带读'], text: 'GPU显存预算' }])
  return JSON.stringify(index)
}
function session() {
  let now = 0, pending
  const loader = makeLoader({
    performance: { now: () => now },
    setTimeout(fn, ms) { pending = { fn, ms }; return pending },
    clearTimeout(id) { if (pending === id) pending = undefined }
  })
  return { ...loader, advance(ms) { now += ms }, expiry: () => pending }
}

test('production dialog alone resolves the loader, including Windows paths', () => {
  const path = 'node_modules/vitepress/dist/client/theme-default/components/VPLocalSearchBox.vue'
  const src = readFileSync(new URL('../' + path, import.meta.url), 'utf8')
  assert.match(src, /import MiniSearch, .*from 'minisearch'/)
  assert.match(src, /MiniSearch\.loadJSON/)
  const resolve = (name, importer, ssr = false) => bookBuildMemory.resolveId(name, importer, { ssr })
  assert.equal(bookBuildMemory.apply, 'build')
  assert.match(resolve('minisearch', path), /\/search-reuse\.mjs$/)
  assert.equal(resolve('minisearch', path), resolve('minisearch', path.replaceAll('/', '\\') + '?vue&type=script'))
  assert.equal(resolve('minisearch', path, true), undefined)
  assert.equal(resolve('minisearch', 'search-reuse.mjs'), undefined)
  assert.equal(resolve('other', path), undefined)
})

test('search results stay independent across dialog openings with equivalent options', () => {
  const { loadJSON } = session(), json = fixture()
  const ref = MiniSearch.loadJSON(json, options())
  const first = loadJSON(json, options())
  for (const q of ['十秒为什么', 'GPU 显存', '带读', '不匹配', '模型卡上的', '视频']) {
    const reopened = loadJSON(json, options())
    assert.equal(first, reopened)
    assert.deepEqual(reopened.search(q), ref.search(q))
  }
})

test('cache misses on changed data, options, functions and failed parsing', () => {
  const { loadJSON } = session(), json = fixture()
  const a = loadJSON(json, options())
  const b = loadJSON(fixture('另一篇'), options())
  assert.notEqual(b, a)
  assert.equal(b.search('十秒').length, 0)
  const o = options()
  o.searchOptions.prefix = false
  const c = loadJSON(json, options())
  const d = loadJSON(json, o)
  assert.notEqual(c, d)
  assert.notEqual(d, loadJSON(json, { ...o, tokenize: text => [text] }))
  const restored = loadJSON(json, options())
  assert.throws(() => loadJSON('{', options()))
  assert.notEqual(loadJSON(json, options()), restored)
})

test('one timer renews, expires, and does not depend on punctual callbacks', () => {
  const s = session(), json = fixture(), load = () => s.loadJSON(json, options())
  const a = load()
  assert.equal(s.expiry().ms, 30000)
  s.advance(29000)
  assert.equal(a, load())
  s.advance(1001)
  assert.equal(a, load())
  s.advance(30000)
  const b = load()
  assert.notEqual(b, a)
  s.expiry().fn()
  assert.equal(s.expiry(), undefined)
  const c = load()
  assert.notEqual(c, b)
  s.clear()
  assert.notEqual(c, load())
})
