// Compare the shipped query path to the stock loader on the exact same index.
// Both previous probe lists are frozen, independent of build-time document order.
import { strict as assert } from 'node:assert'
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync } from 'node:fs'
import { pathToFileURL } from 'node:url'
import { resolve } from 'node:path'
import MiniSearch from 'minisearch'
import { openPostings } from '../../docs/.vitepress/search-postings.mjs'
import { makeLoader } from '../../docs/.vitepress/search-reuse.mjs'
import { tokenizeSearch } from '../../docs/.vitepress/search-tokenizer.mjs'

const read = path => JSON.parse(readFileSync(new URL(path,import.meta.url)))
const sha = bytes => createHash('sha256').update(bytes).digest('hex')
const asset = read('../proof-pages-v1/production-search.json').asset
const file = resolve('docs/.vitepress/dist/assets/chunks',asset.name)
assert.equal(sha(readFileSync(file)),asset.sha256)
const json = (await import(pathToFileURL(file))).default
const data = JSON.parse(json)
const full = openPostings(data)()
assert.equal(sha(JSON.stringify(full)),data.sourceSHA256)
assert.equal(full.documentCount,asset.documents)
const options = { fields:['title','titles','text'], storeFields:['title','titles'], tokenize:tokenizeSearch,
  searchOptions:{fuzzy:false,prefix:true,combineWith:'AND',boost:{title:4,text:2,titles:1}}}
const ref = MiniSearch.loadJS(full,options)
const loader = makeLoader()
const dialog = loader.loadJSON(json,options)
const samples = ['before','after'].map(p=>read('./search-postings-index-'+p+'.json').checks)
const queries = new Set(samples.flat().map(r=>r.query))
const checks=[]
for (const query of queries) {
  const actual = dialog.search(query)
  assert.deepEqual(actual,ref.search(query),query)
  checks.push({query,hits:actual.length,sha256:sha(JSON.stringify(actual))})
}
loader.clear()
const result={asset,source_sha256:data.sourceSHA256,terms:full.index.length,
  checker:sha(readFileSync(new URL(import.meta.url))),queries:queries.size,checks,
  scope:'本次成品还原后核对构建时的完整索引摘要。两份历史查询取并集，逐个比较同一索引的全量加载和按需解码搜索，含完整结果顺序、分数及命中字段。'}
writeFileSync(new URL('search-status-index.json',import.meta.url),JSON.stringify(result,null,2)+'\n')
console.log(asset.documents,result.terms,result.queries)
