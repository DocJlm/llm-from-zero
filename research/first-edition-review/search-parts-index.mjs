// Reassemble the exact static index from the deployed file layout and compare every
// query to MiniSearch's normal full-index search, using the same document numbers.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync, readdirSync } from 'node:fs'
import { resolve, join } from 'node:path'
import { pathToFileURL } from 'node:url'
import MiniSearch from 'minisearch'
import { makeLoader } from '../../docs/.vitepress/search-reuse.mjs'
import { tokenizeSearch } from '../../docs/.vitepress/search-tokenizer.mjs'
import { openPostings } from '../../docs/.vitepress/search-postings.mjs'

const read = file => JSON.parse(readFileSync(new URL(file,import.meta.url)))
const sha = b => createHash('sha256').update(b).digest('hex')
const {asset} = read('../proof-pages-v1/production-search.json')
const root = resolve('docs/.vitepress/dist')
const directory = join(root,'assets/search')
const file = join(root,'assets/chunks',asset.name)
assert.equal(sha(readFileSync(file)),asset.sha256)
const json = (await import(pathToFileURL(file))).default
const {parts,...header} = JSON.parse(json)
assert.ok(parts.length>1 && !header.rows)
const names = parts.map(p=>p.fileName)
assert.deepEqual([...names].sort(),readdirSync(directory).map(s=>'assets/search/'+s).sort())
const files = new Map(), resources=[], rows=[]
const probes=new Set(read('./search-status-index.json').checks.map(r=>r.query))
const fixed=probes.size
const site = 'http://127.0.0.1:4267/llm-from-zero/'
async function check(part) {
  assert.match(part.fileName,/^assets\/search\/[a-f0-9]{32}\.json$/)
  const bytes=readFileSync(join(root,part.fileName))
  assert.equal(part.fileName,'assets/search/'+sha(bytes).slice(0,32)+'.json')
  assert.equal(part.integrity,'sha256-'+createHash('sha256').update(bytes).digest('base64'))
  const reply=await fetch(site+part.fileName,{redirect:'error',integrity:part.integrity})
  assert.equal(reply.status,200)
  assert.ok(bytes.equals(Buffer.from(await reply.arrayBuffer())))
  const data=JSON.parse(bytes)
  assert.equal(part.count,data.length)
  assert.equal(part.initials,[...new Set(data.map(r=>r[0][0]))].join(''))
  return {data,info:{name:part.fileName,count:part.count,bytes:bytes.length,sha256:sha(bytes)}}
}
for(let i=0;i<parts.length;i+=6){
  const batch=await Promise.all(parts.slice(i,i+6).map(check))
  for(const {data,info} of batch){
    files.set(info.name,data)
    rows.push(...data)
    resources.push(info)
    const term=data.find(([s])=>tokenizeSearch(s)[0]===s)
    if(term)probes.add(term[0])
  }
}
const all=openPostings({...header,rows})()
assert.equal(sha(JSON.stringify(all)),header.sourceSHA256)
assert.equal(all.documentCount,asset.documents)
assert.equal(rows.length,read('./search-status-index.json').terms)
const options={fields:['title','titles','text'],storeFields:['title','titles'],tokenize:tokenizeSearch,
  searchOptions:{fuzzy:false,prefix:true,combineWith:'AND',boost:{title:4,text:2,titles:1}}}
const ref=MiniSearch.loadJS(all,options)
const calls=[],checks=[]
// A frozen clock keeps this one cache window open independently of the host speed.
const clock={performance:{now:()=>0},clearTimeout(){},setTimeout(){}}
const loader=makeLoader(clock,p=>{calls.push(p.fileName);return files.get(p.fileName)})
const live=loader.loadJSON(json,options)
for(const query of probes){
  const actual=await live.search(query)
  assert.deepEqual(actual,ref.search(query),query)
  checks.push({query,hits:actual.length,sha256:sha(JSON.stringify(actual))})
}
const fromQueries=calls.length
assert.equal(new Set(calls).size,calls.length)
// Force full-index fallback including any groups not touched by valid text probes.
assert.deepEqual(await live.search(MiniSearch.wildcard),ref.search(MiniSearch.wildcard))
assert.deepEqual(calls.sort(),[...names].sort())
loader.clear()
const examples=['十秒为什么','模型卡上的','GPU显存','只认文档编号','单个注意力','把脚本名换回','target_rate','zzzzzzzznosuchbooksection227']
const plan=Object.fromEntries(examples.map(q=>{
  const terms=tokenizeSearch(q)
  return [q,parts.filter(p=>terms.some(t=>p.initials.includes(t[0]))).map(p=>p.fileName)]
}))
const result={asset,sourceSHA256:header.sourceSHA256,terms:rows.length,parts:parts.length,
  allBytes:asset.bytes+resources.reduce((a,r)=>a+r.bytes,0),fromQueries,fixed,probes:checks.length,plan,
  checker:sha(readFileSync(new URL(import.meta.url))),resources,checks,
  scope:'本地普通构建，逐文件比对磁盘、HTTP 响应和 SHA-256。重组后比对原始索引摘要，再逐条比较全量加载与按需加载的完整对象。固定缓存时钟仅用于检查重复读取，不据此推断实际网速或缓存寿命。'}
writeFileSync(new URL('search-parts-index.json',import.meta.url),JSON.stringify(result,null,2)+'\n')
console.log(asset.bytes,result.allBytes,result.parts,result.terms,fixed,result.probes,fromQueries)
