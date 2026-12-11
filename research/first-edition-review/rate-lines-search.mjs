// Replay the last 666 search cases plus the new assignment in both delivered loaders.
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync, readdirSync, realpathSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'
import { makeLoader } from '../../docs/.vitepress/search-reuse.mjs'
import { tokenizeSearch } from '../../docs/.vitepress/search-tokenizer.mjs'

const sha = data => createHash('sha256').update(data).digest('hex')
const read = name => readFileSync(new URL(name, import.meta.url))
const prior = read('han-titles-pages.json')
const queries = JSON.parse(prior).checks.map(row => row.query)
assert.equal(queries.length, 666)
queries.push('差一道题为什么报告仍显示', '差一道题，为什么报告仍显示 0.8？')
const options = {fields:['title','titles','text'], storeFields:['title','titles'], tokenize:tokenizeSearch,
  searchOptions:{fuzzy:false, prefix:true, combineWith:'AND', boost:{title:4,text:2,titles:1}}}

async function open(folder) {
  const dir = join(folder, 'assets/chunks')
  const files = readdirSync(dir).filter(n => n.startsWith('@localSearchIndexroot.') && n.endsWith('.js'))
  assert.equal(files.length, 1)
  const file = join(dir, files[0])
  const input = (await import(pathToFileURL(file))).default
  const parts = new Set()
  const loader = makeLoader(globalThis, p => {
    const raw = readFileSync(join(folder, p.fileName))
    assert.equal(p.fileName, 'assets/search/'+sha(raw).slice(0,32)+'.json')
    assert.equal(p.integrity, 'sha256-'+createHash('sha256').update(raw).digest('base64'))
    parts.add(p.fileName)
    return JSON.parse(raw)
  })
  return {asset:files[0], sha256:sha(readFileSync(file)), index:loader.loadJSON(input,options),
    clear:loader.clear, parts}
}

const root = realpathSync(process.env.LLM_BOOK_REVIEW_DIR)
const stage = realpathSync(process.argv[2])
assert.equal(dirname(stage), root)
const binding = JSON.parse(read('rate-lines-stage.json'))
assert.equal(binding.manifest_sha256, sha(readFileSync(join(stage,'manifest.json'))))
assert.equal(binding.regular, JSON.parse(read('rate-lines-build.json')).commit)
const ordinary = await open(join(root,'normal'))
const rehearsal = await open(join(stage,'pages'))
const order = [], added = []
const message = createHash('sha256')
const emptyQueries = []
try {
  for (const [i,q] of queries.entries()) {
    const a = await ordinary.index.search(q), b = await rehearsal.index.search(q)
    if (!a.length) emptyQueries.push(q)
    const ids = rows => rows.map(r => r.id)
    const sorted = rows => ids(rows).sort()
    assert.equal(new Set(ids(a)).size, a.length)
    assert.deepEqual(sorted(a),sorted(b),q)
    const left=a.slice(0,16), right=b.slice(0,16)
    assert.deepEqual(sorted(left),sorted(right),q)
    if (ids(left).some((id,j)=>id!==right[j].id)) {
      for (const [j,item] of left.entries()) {
        assert.equal(item.score,left.find(r=>r.id===right[j].id).score)
        assert.equal(right[j].score,right.find(r=>r.id===item.id).score)
      }
      order.push(q)
    }
    if (i>=666) {
      const target='/llm-from-zero/zh-cn/labs/practice-audit#one-short'
      assert.equal(a[0]?.id,target,q)
      assert.equal(b[0]?.id,target,q)
      added.push({query:q, first:target, hits:a.length})
    }
    message.update(JSON.stringify([q,ids(a),ids(b)])+'\n')
  }
} finally {
  ordinary.clear()
  rehearsal.clear()
}
assert.deepEqual(emptyQueries, JSON.parse(prior).checks.filter(r=>r.hits===0).map(r=>r.query))
const result = {commit:binding.commit, checker:sha(read('rate-lines-search.mjs')), prior:sha(prior),
  checked:queries.length, emptyQueries, first16Identical:queries.length-order.length,
  identicalSets:queries.length, tieOrderChanges:order, added, orderedIDs:message.digest('hex'),
  assets:[ordinary,rehearsal].map(r=>({file:r.asset,sha256:r.sha256,partsOpened:r.parts.size}))}
writeFileSync(new URL('rate-lines-search.json',import.meta.url),JSON.stringify(result,null,2)+'\n')
console.log(result)
