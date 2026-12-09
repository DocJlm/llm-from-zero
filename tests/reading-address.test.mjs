import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import {
  articlePath, articleBookmarks, createReadingBookmark, getReadingBookmarkKey, writeReadingBookmark
} from '../docs/.vitepress/theme/utils/readingBookmark.js'

function example() {
  const data = new Map()
  const reads = []
  const storage = {
    get length() { return data.size },
    key: i => Array.from(data.keys())[i],
    getItem: k => { reads.push(k); return data.get(k) },
    setItem: (k,v) => data.set(k,v)
  }
  function save(path, updatedAt, scrollY = 100) {
    const record = createReadingBookmark({ path, scrollY, now: () => updatedAt })
    assert.equal(writeReadingBookmark(storage, record), true)
    return record
  }
  return {storage, reads, data, save}
}

const path = '/llm-from-zero/zh-cn/intro'

test('all current article links retain their base and collapse only file and entry suffixes', () => {
  const catalog = JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/data/catalog.json', import.meta.url)))
  const links = catalog.filter(r => r.kind !== 'navigation').map(r => '/llm-from-zero'+r.link)
  assert.ok(links.length > 0)
  assert.equal(new Set(links).size, links.length)
  for (const link of links) {
    for (const tail of ['', '.html', '#步骤', '?from=x%3Fy', '.html?p=1&p=2#read']) {
      assert.equal(articlePath(link+tail), link)
    }
  }
  assert.equal(articlePath('/a.html/b?c'), '/a.html/b')
  assert.notEqual(articlePath('/other/zh-cn/intro?x'), path)
})

test('newest legacy variant wins across visits without retaining its query or altering old data', () => {
  const {storage,data,save} = example()
  save(path+'?earlier', 2)
  const newest = save(path+'.html?last=1', 4, 420)
  save(path, 3)
  const copy = [...data]
  const records = articleBookmarks(storage,[path])
  assert.equal(records.size,1)
  assert.deepEqual(records.get(path), {...newest,path})
  assert.deepEqual([...data],copy)
  const top = save(path, 5, 0)
  assert.deepEqual(articleBookmarks(storage,[path]).get(path),top)
})

test('exact key wins ties and records must name their own paths', () => {
  const {storage,data,save,reads} = example()
  save(path+'?equal', 5)
  const keep = save(path, 5, 480)
  save('/other?x', 7)
  data.set(getReadingBookmarkKey(path+'?bad'),'{')
  data.set(getReadingBookmarkKey(path+'?foreign'),JSON.stringify({...keep,updatedAt:7}))
  data.set('other-app','{}')
  data.set(getReadingBookmarkKey(path+'?corrupt'), JSON.stringify({...keep,path:path+'?corrupt',updatedAt:'Infinity'}))
  assert.deepEqual(articleBookmarks(storage,[path]).get(path), keep)
  assert.ok(!reads.includes('other-app') && !reads.includes(getReadingBookmarkKey('/other?x')))
})

test('missing or disabled storage is optional, denied key scans still permit exact lookups', () => {
  const {storage,save} = example()
  const keep = save(path, 6)
  storage.key = () => { throw Error('disabled') }
  assert.deepEqual(articleBookmarks(storage,[path]).get(path),keep)
  storage.getItem = () => { throw Error('denied') }
  assert.equal(articleBookmarks(storage,[path]).size,0)
  assert.equal(articleBookmarks(null,[path]).size,0)
})
