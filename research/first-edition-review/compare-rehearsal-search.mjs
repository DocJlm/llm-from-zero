// Check the two physical Pages builds. Keep additions, removals and changed ranking separate.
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
const last=read(input('reader-site-review-20261214.json')).search
const recent=read(input('check-calls-search-ui-20261215.json')).query
const scored=read(input('reader-score-site-20261215.json')).search
assert.equal(scored.script,sha(readFileSync(input('reader-score-search-20261215.mjs'))))
assert.equal(recent.script,sha(readFileSync(input('check-calls-search-20261214.mjs'))))
assert.equal(last.script,sha(readFileSync(input('reader-search-20261214.mjs'))))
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

// Supply OLD, NEW and optionally the search report from OLD to carry recent cases forward.
const [older,newer,baseline,...queries]=process.argv.slice(2)
const prior=baseline && baseline!=='-' ? read(resolve(baseline)) : null
const a=await open(resolve(older),(prior||scored).current.commit)
const current=read(join(newer,'build.json'))
assert.equal(current.uploaded,false)
const b=await open(resolve(newer),current.source)
assert.deepEqual(a.info,(prior||scored).current)
const carry=[...last.extra,...recent.extra,...scored.extra,...(prior?.carried||[]),...(prior?.extra||[])]
const endpoints=new Map(carry.map(r=>[r.query,r]))
const saved=[...checks,...plan.targets]
const deltas=[],targets=[],empty=[],extra=[]
const ids=async(index,q)=>{
  const matches=await index.search(q)
  assert.ok(matches.every(m=>Number.isFinite(m.score)))
  const hits=matches.map(m=>m.id)
  assert.equal(hits.length,new Set(hits).size)
  return hits
}
try {
  for (const [i,{query,target}] of saved.entries()) {
    const left=await ids(a.index,query),right=await ids(b.index,query)
    const drop=left.filter(x=>!right.includes(x)),add=right.filter(x=>!left.includes(x))
    const prior=left.slice(0,16),current=right.slice(0,16)
    const first16Changed=JSON.stringify(prior)!==JSON.stringify(current)
    if(drop.length||add.length||first16Changed)
      deltas.push({i,query,drop,add,first16Changed,...(first16Changed?{prior,current}:{})})
    if(!right.length)empty.push(query)
    if(i>=checks.length)targets.push({query,target,prior:left.indexOf(target),current:right.indexOf(target)})
  }
  for(const {query,hits,top} of endpoints.values()){
    const found=await ids(b.index,query)
    assert.equal(found.length,hits,query)
    assert.deepEqual(found.slice(0,6),top,query)
  }
  for(const query of queries){
    const hits=await ids(b.index,query)
    extra.push({query,hits:hits.length,top:hits.slice(0,6)})
  }
}finally{a.loader.clear();b.loader.clear()}
const report={script:sha(readFileSync(input('compare-rehearsal-search.mjs'))),
  before:a.info,current:b.info,queries:saved.length,targets:targets.length,changedTargets:targets.filter(r=>r.prior!==r.current),
  unrouted:targets.filter(r=>r.current<0),empty,deltas,carried:[...endpoints.values()],extra}
writeFileSync(join(newer,'rehearsal-search.json'),JSON.stringify(report,null,2)+'\n')
console.log(saved.length,report.changedTargets.length,report.unrouted.length,deltas.length,endpoints.size,extra)
