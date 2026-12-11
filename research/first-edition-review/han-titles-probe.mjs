// Probe every stored heading with a punctuation gap between Han characters.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync,writeFileSync} from 'node:fs'
import {join} from 'node:path'
import {pathToFileURL} from 'node:url'
import MiniSearch from 'minisearch'
import {openPostings} from '../../docs/.vitepress/search-postings.mjs'
import {tokenizeSearch} from '../../docs/.vitepress/search-tokenizer.mjs'

const [edition,dir,phase] = process.argv.slice(2)
assert.ok(['span-marks','han-titles'].includes(edition))
assert.ok(['ordinary','staged'].includes(phase))
const base = phase==='ordinary' ? 'index' : 'pages'
const file=name=>new URL('./'+name,import.meta.url)
const read=name=>JSON.parse(readFileSync(file(name)))
const info=read(edition+'-'+base+'.json')
const sha=b=>createHash('sha256').update(b).digest('hex')
const asset=join(dir,'assets/chunks',info.asset.name)
assert.equal(sha(readFileSync(asset)),info.asset.sha256)
const {parts,...header}=JSON.parse((await import(pathToFileURL(asset))).default)
const rows=[]
for (const p of parts){
  const bytes=readFileSync(join(dir,p.fileName))
  assert.equal('sha256-'+createHash('sha256').update(bytes).digest('base64'),p.integrity)
  rows.push(...JSON.parse(bytes))
}
const data=openPostings({...header,rows})()
assert.equal(sha(JSON.stringify(data)),header.sourceSHA256)
const config={fields:['title','titles','text'],storeFields:['title','titles'],tokenize:tokenizeSearch,
              searchOptions:{fuzzy:false,prefix:true,combineWith:'AND',boost:{title:4,text:2,titles:1}}}
const full=MiniSearch.loadJS(data,config)
const list=[], gaps = /(\p{Script=Han})[ \t]*[，、：；。！？,;:!?]+[ \t]*(?=\p{Script=Han})/gu
for(const [n,doc] of Object.entries(data.storedFields)){
  const q=doc.title.replace(gaps,'$1')
  if(q!==doc.title)list.push([data.documentIds[n],doc.title,q])
}
list.sort((a,b)=>a[0]<b[0]?-1:a[0]===b[0]?0:1)
assert.equal(list.length,new Set(list.map(r=>r[0])).size)
const ranks=[], examples=[]
let missing=0, top=0, first=0
for (const [id,title,query] of list) {
  const matches=full.search(query)
  const rank=matches.findIndex(x=>x.id===id)+1
  ranks.push([id,rank,matches.length])
  if(rank===0)missing++
  else if(rank<=16)top++
  if(rank===1)first++
  if(id.endsWith('#nested-names') || (!rank && examples.length<5))examples.push({title,id,query,rank,hits:matches.length})
}
const target='/llm-from-zero/zh-cn/course/14-evaluation-reliability/scoring-text-and-code#nested-names'
const checks=['蓝桥书店','标准答案少了一处，为什么还能得满分？','标准答案少了一处 为什么还能得满分','标准答案少了一处为什么还能得满分'].map(query=>{
  const results=full.search(query)
  return {query,hits:results.length,rank:results.findIndex(v=>v.id===target)+1}
})
const out={commit:read(edition+'-build.json').commit,checker:sha(readFileSync(new URL(import.meta.url))),
           source:header.sourceSHA256,phase,documents:data.documentCount,eligible:list.length,queries:new Set(list.map(r=>r[2])).size,
           cases:sha(JSON.stringify(list)),positions:sha(JSON.stringify(ranks)),missing,top,first,examples,checks}
const prefix=edition==='span-marks'?'han-titles-before':'han-titles-after'
writeFileSync(file(prefix+'-'+phase+'.json'),JSON.stringify(out,null,2)+'\n')
console.log({missing,top,first,eligible:list.length,checks})
