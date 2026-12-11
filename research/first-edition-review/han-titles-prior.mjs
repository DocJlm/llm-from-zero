// Compare the same 663 reader queries on the old and new ordinary outputs.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync,writeFileSync} from 'node:fs'
import {join} from 'node:path'
import {pathToFileURL} from 'node:url'
import {makeLoader} from '../../docs/.vitepress/search-reuse.mjs'
import {tokenizeSearch} from '../../docs/.vitepress/search-tokenizer.mjs'

const sha=b=>createHash('sha256').update(b).digest('hex')
const path=name=>new URL('./'+name,import.meta.url)
const read=name=>JSON.parse(readFileSync(path(name)))
const prior=read('span-marks-pages.json').checks.map(row=>row.query)
const config={fields:['title','titles','text'],storeFields:['title','titles'],tokenize:tokenizeSearch,
              searchOptions:{fuzzy:false,prefix:true,combineWith:'AND',boost:{title:4,text:2,titles:1}}}
async function test(dir, name, extra) {
  const index=read(name+'-index.json')
  const file=join(dir,'assets/chunks',index.asset.name)
  assert.equal(sha(readFileSync(file)),index.asset.sha256)
  const loader=makeLoader(globalThis, p=>{
    const raw=readFileSync(join(dir,p.fileName))
    assert.equal('sha256-'+createHash('sha256').update(raw).digest('base64'),p.integrity)
    return JSON.parse(raw)
  })
  const client=loader.loadJSON((await import(pathToFileURL(file))).default,config)
  const all=[], hash=createHash('sha256')
  const append=extra ? index.hits.slice(-extra).map(r=>r.q):[]
  assert.equal(prior.length+append.length,index.priorChecks+index.hits.length)
  try {
    for (const q of prior.concat(append)) {
      const result=await client.search(q)
      hash.update(JSON.stringify([q,result])+'\n')
      all.push(result.map(r=>r.id))
    }
    assert.equal(hash.digest('hex'),index.result_sha256)
  } finally {loader.clear()}
  return {index, all}
}

const a=await test(process.argv[2],'span-marks',0)
const b=await test(process.argv[3],'han-titles',3)
assert.deepEqual(a.index.hits,b.index.hits.slice(0,-3))
const expanded=[], first=[], order=[], cutoff=[]
for (let i=0;i<prior.length;i++) {
  const x=a.all[i], y=b.all[i], matches=new Set(y), q=prior[i]
  assert.equal(matches.size,y.length)
  assert.ok(x.every(id=>matches.has(id)),q)
  if(x.length!==y.length) expanded.push({q,from:x.length,to:y.length})
  if(x[0]!==y[0]) first.push({q,from:x[0]??null,to:y[0]??null})
  const old=x.slice(0,16), fresh=y.slice(0,16)
  if(JSON.stringify(old)!==JSON.stringify(fresh)) order.push(q)
  if(JSON.stringify(old.sort())!==JSON.stringify(fresh.sort())) cutoff.push(q)
}
const result={checker:sha(readFileSync(new URL(import.meta.url))),before:a.index.source,after:b.index.source,
  queries:prior.length,fixedRanks:a.index.hits.length,lost:0,expanded,first,order,cutoff}
writeFileSync(path('han-titles-prior.json'),JSON.stringify(result,null,2)+'\n')
console.log(prior.length,expanded.length,first.length,order.length,cutoff.length)
