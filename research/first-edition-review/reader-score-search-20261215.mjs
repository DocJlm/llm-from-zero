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

const [older,newer]=process.argv.slice(2).map(p=>resolve(p))
const a=await open(older,recent.current.commit)
const b=await open(newer,'00d977c0be576f7a8b88205b07af47ec58fdb536')
assert.deepEqual(a.info,recent.current)
const deltas=[],targets=[],extra=[],empty=[]
const saved=[...checks,...plan.targets]
assert.equal(saved.length,758)
const ids=async(index,q)=>{
  const matches=await index.search(q)
  const urls=matches.map(m=>m.id)
  assert.equal(urls.length,new Set(urls).size)
  assert.ok(matches.every(m=>Number.isFinite(m.score)))
  return urls
}
try{
  for(const [i,{query,target}] of saved.entries()){
    const left=await ids(a.index,query),right=await ids(b.index,query)
    const drop=left.filter(x=>!right.includes(x)),add=right.filter(x=>!left.includes(x))
    const same=JSON.stringify(left.slice(0,16))===JSON.stringify(right.slice(0,16))
    if(drop.length||add.length||!same){
      const order=same?{}:{prior:left.slice(0,16),current:right.slice(0,16)}
      deltas.push({i,query,drop,add,first16Changed:!same,...order})
    }
    if(!right.length)empty.push(query)
    if(i>=checks.length)targets.push({query,target,prior:left.indexOf(target),current:right.indexOf(target)})
  }
  for(const {query,hits,top} of [...last.extra,...recent.extra]){
    const current=await ids(b.index,query)
    assert.equal(current.length,hits)
    assert.deepEqual(current.slice(0,6),top)
  }
  for(const query of ['只用标准库找出第七条到底错在哪里','八题都对为什么没有总分','把搜索停在第一轮','把两条训练路线和两条生成路线放在一起查','量化推理先停一批再继续','重新训练并从第 5 步接着跑']){
    const hits=await ids(b.index,query)
    extra.push({query,hits:hits.length,top:hits.slice(0,6)})
  }
}finally{a.loader.clear();b.loader.clear()}
const report={script:sha(readFileSync(input('reader-score-search-20261215.mjs'))),extraChecked:last.extra.length+recent.extra.length,
  previous:sha(readFileSync(input('check-calls-search-ui-20261215.json'))),
  before:a.info,current:b.info,queries:saved.length,targets:targets.length,changedTargets:targets.filter(r=>r.prior!==r.current),
  unrouted:targets.filter(r=>r.current<0),empty,previouslyEmpty:previous.empty,deltas,extra}
writeFileSync(join(newer,'reader-score-search.json'),JSON.stringify(report,null,2)+'\n')
console.log(report.before.parts,report.current.parts,deltas.length,report.changedTargets.length,report.unrouted.length,extra.map(r=>r.hits))
