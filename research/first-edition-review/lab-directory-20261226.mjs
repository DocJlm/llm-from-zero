// Verify the active build against the stored cases without retaining a second site.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync, readdirSync, writeFileSync} from 'node:fs'
import {join,resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
import {makeLoader} from '../../docs/.vitepress/search-reuse.mjs'
import {tokenizeSearch} from '../../docs/.vitepress/search-tokenizer.mjs'

const sha=raw=>createHash('sha256').update(raw).digest('hex')
const input=name=>new URL(name,import.meta.url)
const read=name=>JSON.parse(readFileSync(name))
const plan=read(input('routes-search-cases.json'))
const previous=read(input('physical-search-20261214.json'))
assert.equal(sha(readFileSync(input('routes-search-cases.json'))),previous.plan)
assert.equal(sha(readFileSync(input(plan.baseline))),previous.baseline)
const checks=read(input(plan.baseline)).checks
const options={fields:['title','titles','text'],storeFields:['title','titles'],tokenize:tokenizeSearch,
  searchOptions:{fuzzy:false,prefix:true,combineWith:'AND',boost:{title:4,text:2,titles:1}}}

async function open(root,pin) {
  const stamp=read(join(root,'build.json'))
  assert.equal(stamp.source,pin)
  const stages=readdirSync(root).filter(k=>k.startsWith('pages-'))
  assert.equal(stages.length,1)
  const base=join(root,stages[0])
  assert.equal(sha(readFileSync(join(base,'manifest.json'))),stamp.manifest)
  const pages=join(base,'pages'),chunks=join(pages,'assets/chunks')
  const names=readdirSync(chunks).filter(name=>name.startsWith('@localSearchIndexroot.')&&name.endsWith('.js'))
  assert.equal(names.length,1)
  const file=join(chunks,names[0])
  const data=(await import(pathToFileURL(file))).default
  const meta=JSON.parse(data)
  assert.deepEqual(meta.parts.map(r=>r.fileName).sort(),readdirSync(join(pages,'assets/search')).map(n=>'assets/search/'+n).sort())
  const bytes=part=>{
    const raw=readFileSync(join(pages,part.fileName))
    assert.equal(part.fileName,'assets/search/'+sha(raw).slice(0,32)+'.json')
    assert.equal(part.integrity,'sha256-'+createHash('sha256').update(raw).digest('base64'))
    const rows=JSON.parse(raw)
    assert.equal(part.count,rows.length)
    return rows
  }
  for(const part of meta.parts)bytes(part)
  const loader=makeLoader(globalThis,bytes)
  return {loader,index:loader.loadJSON(data,options),info:{commit:pin,parts:meta.parts.length,
    manifest:stamp.manifest,index:sha(readFileSync(file)),documents:Object.keys(meta.documentIds).length}}
}


const root=resolve(process.argv[2])
const stamp=read(join(root,'build.json'))
assert.equal(stamp.uploaded,false)
const saved=read(input('course-finder-20261226.json')).search
const queries=[...checks,...plan.targets]
assert.equal(queries.length,saved.queries)
const {loader,index,info}=await open(root,stamp.source)
const empty=[],ranks=[],changed=[]
const lookup=async q=>{
  const hits=await index.search(q)
  assert.ok(hits.every(m=>Number.isFinite(m.score)))
  const ids=hits.map(m=>m.id)
  assert.equal(ids.length,new Set(ids).size)
  return ids
}
try {
  for (const [i,{query,target}] of queries.entries()){
    const ids=await lookup(query)
    if(!ids.length)empty.push(query)
    if(i>=checks.length){
      assert.ok(ids.includes(target),query)
      ranks.push([query,target,ids.indexOf(target)])
    }
  }
  assert.equal(ranks.length,92)
  assert.deepEqual(empty,saved.empty)
  for (const {query,hits,top} of [...saved.carried,...saved.extra]){
    const ids=await lookup(query)
    assert.ok(ids.includes(top[0]),query)
    if(ids.length!==hits||JSON.stringify(ids.slice(0,6))!==JSON.stringify(top)){
      changed.push({query,hits:ids.length,first:ids.indexOf(top[0])+1,top:ids.slice(0,6)})
    }
  }
} finally { loader.clear() }
const result={script:sha(readFileSync(input('lab-directory-20261226.mjs'))),info,
  queries:queries.length,empty,targets:ranks.length,first:ranks.filter(r=>r[2]===0).length,
  ranks:sha(JSON.stringify(ranks)),carried:saved.carried.length+saved.extra.length,changed}
writeFileSync(join(root,'checked-queries.json'),JSON.stringify(result,null,2)+'\n')
console.log(result.queries,result.targets,result.first,result.carried,result.changed.map(x=>x.query))
