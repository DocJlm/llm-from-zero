// Compare across two independent builds, matching document IDs by their full URL.
// No search terms, URLs or third-party materials are sent outside this checkout.
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync } from 'node:fs'
import { strict as assert } from 'node:assert'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import { openPostings } from '../../docs/.vitepress/search-postings.mjs'
import { tokenizeSearch } from '../../docs/.vitepress/search-tokenizer.mjs'
import MiniSearch from 'minisearch'

const sha = bytes => createHash('sha256').update(bytes).digest('hex')
const report = phase => JSON.parse(readFileSync(new URL('search-'+phase+'-index.json',import.meta.url)))
async function read(path, evidence) {
  assert.equal(sha(readFileSync(path)), evidence.asset.sha256)
  const obj = JSON.parse((await import(pathToFileURL(path))).default)
  const {parts,...data}=obj
  assert.ok(data.bookPostings)
  if(parts){
    assert.deepEqual(parts.map(p=>p.fileName),evidence.resources.map(p=>p.name))
    data.rows=evidence.resources.flatMap(r=>{
      const raw=readFileSync(resolve('docs/.vitepress/dist',r.name))
      assert.equal(sha(raw),r.sha256)
      return JSON.parse(raw)
    })
  }
  const full=openPostings(data)()
  assert.equal(sha(JSON.stringify(full)),data.sourceSHA256)
  return full
}
const a=report('status'), b=report('parts')
const old=await read(resolve(process.argv[2]),a)
const fresh=await read(resolve('docs/.vitepress/dist/assets/chunks',b.asset.name),b)
const ids = new Map(Object.entries(fresh.documentIds).map(([i,s])=>[s,Number(i)]))
assert.equal(ids.size,fresh.documentCount)
assert.equal(ids.size,old.documentCount)
assert.deepEqual(fresh.fieldIds,old.fieldIds)
let remapped=0, postings=0
const convert=Object.values(old.documentIds).map((url,i)=>{
  const j=ids.get(url)
  assert.notEqual(j,undefined)
  if (j!==i) remapped++
  assert.deepEqual(old.storedFields[i],fresh.storedFields[j])
  assert.deepEqual(old.fieldLength[i],fresh.fieldLength[j])
  return j
})
assert.equal(new Set(convert).size,ids.size)
const terms = new Map(fresh.index)
assert.equal(terms.size,old.index.length)
for(const [term,fields] of old.index) {
  const newFields = terms.get(term)
  assert.deepEqual(Object.keys(fields),Object.keys(newFields))
  for(const [field,counts] of Object.entries(fields)) {
    const other = newFields[field]
    assert.equal(Object.keys(counts).length,Object.keys(other).length)
    for(const id of Object.keys(counts)) {
      assert.equal(other[convert[id]],counts[id])
      postings++
    }
  }
  terms.delete(term)
}
assert.equal(terms.size,0)
const observed=new Map(b.checks.map(x=>[x.query,x]))
const common=a.checks.filter(x=>observed.has(x.query))
assert.equal(common.length,a.checks.length)
assert.equal(common.length,b.fixed)
const identical=common.filter(x=>x.sha256===observed.get(x.query).sha256)
// Compare the two full, uncompressed references separately. The new query
// path is already compared exactly against its own reference in the index audit.
const options = {fields:['title','titles','text'],storeFields:['title','titles'],tokenize:tokenizeSearch,
  searchOptions:{fuzzy:false,prefix:true,combineWith:'AND',boost:{title:4,text:2,titles:1}}}
const left=MiniSearch.loadJS(old,options), right=MiniSearch.loadJS(fresh,options)
const differences=[]
for(const {query,sha256} of common) {
  const u=left.search(query), v=right.search(query)
  assert.equal(sha(JSON.stringify(u)),sha256)
  assert.equal(sha(JSON.stringify(v)),observed.get(query).sha256)
  assert.equal(u.length,v.length)
  assert.deepEqual(new Set(u.map(x=>x.id)),new Set(v.map(x=>x.id)))
  if(sha256===observed.get(query).sha256)continue
  const byId=new Map(v.map(r=>[r.id,r]))
  let maxScoreDelta=0, maxRankScoreGap=0, moved=0, movedTop16=0
  const firstWindow=new Set(v.slice(0,16).map(r=>r.id))
  for(const [i,row] of u.entries()) {
    const other=byId.get(row.id)
    assert.ok(other)
    maxScoreDelta=Math.max(maxScoreDelta,Math.abs(row.score-other.score))
    if(row.id!==v[i].id){
      moved++
      if(i<16)movedTop16++
      maxRankScoreGap=Math.max(maxRankScoreGap,Math.abs(row.score-v[i].score))
    }
  }
  const replacedTop16=u.slice(0,16).filter(r=>!firstWindow.has(r.id)).length
  differences.push({query,hits:u.length,moved,movedTop16,replacedTop16,
    firstChanged:u[0]?.id!==v[0]?.id,maxScoreDelta,maxRankScoreGap})
}
const result={before:a.asset,after:b.asset,documents:ids.size,remapped,terms:old.index.length,postings,differences,
  average_field_lengths:[old.averageFieldLength,fresh.averageFieldLength],
  common_probes:common.length,identical_result_digests:identical.length,
  changed_hit_counts:common.filter(x=>x.hits!==observed.get(x.query).hits).length,
  checker:sha(readFileSync(new URL(import.meta.url))),
  scope:'按完整锚点比对两个构建。检查每个小节的标题、上级标题、字段长度，以及每个词在每个字段和小节的出现次数。另比较两个版本共有查询的命中集合和结果摘要，摘要含浮点分数和并列顺序。'}
assert.equal(result.changed_hit_counts,0)
writeFileSync(new URL('search-parts-compare.json',import.meta.url),JSON.stringify(result,null,2)+'\n')
console.log(result.documents,result.remapped,result.terms,result.postings,result.common_probes,result.identical_result_digests,result.average_field_lengths)
