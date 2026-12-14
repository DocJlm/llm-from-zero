// Compare the actual site loaders. The prior receipt supplies the unchanged query list.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync, readdirSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import { openPostings } from '../../docs/.vitepress/search-postings.mjs'
import { makeLoader } from '../../docs/.vitepress/search-reuse.mjs'
import { tokenizeSearch } from '../../docs/.vitepress/search-tokenizer.mjs'

const base = new URL('.', import.meta.url)
const receipt = name => JSON.parse(readFileSync(new URL(name,base)))
const hash = raw => createHash('sha256').update(raw).digest('hex')
const [work,stageFolder]=process.argv.slice(2).map(s=>resolve(s))
const physical=JSON.parse(readFileSync(join(stageFolder,'manifest.json')))
const record=JSON.parse(readFileSync(join(stageFolder,'../build.json')))
const root=work
const reference=receipt('routes-postings.json')
const original=receipt('routes-search.json')
const name='routes'
assert.equal(physical.tag,'first-edition-rehearsal')
assert.equal(physical.uploaded,false)
assert.equal(hash(readFileSync(join(stageFolder,'manifest.json'))),record.manifest)
assert.equal(reference.commit,original.commit)
assert.equal(original.localPreview.normal,hash(readFileSync(join(work,'normal-preview.json'))))
const verified={}
const sha=hash

function checkAllParts({parts,...meta},dir) {
  const byURL=Object.entries(meta.documentIds).map(([id,url])=>[url,id]).sort(([a],[b])=>a<b?-1:a>b?1:0)
  const rank=new Map(byURL.map(([,id],i)=>[id,i]))
  const docs=sha(JSON.stringify(byURL.map(([url,id])=>[url,meta.fieldLength[id],meta.storedFields[id]])))
  const source=createHash('sha256')
  const sample=JSON.stringify(openPostings({...meta,rows:[]})())
  const marker='"index":[]'
  const pos=sample.lastIndexOf(marker)+marker.length-1
  assert.ok(pos>=marker.length)
  source.update(sample.slice(0,pos))
  let postings=0
  const terms=new Map()
  for(const part of parts){
    assert.match(part.fileName,/^assets\/search\/[0-9a-f]{32}\.json$/)
    const raw=readFileSync(join(dir,part.fileName))
    assert.equal(part.fileName,'assets/search/'+sha(raw).slice(0,32)+'.json')
    assert.equal(part.integrity,'sha256-'+createHash('sha256').update(raw).digest('base64'))
    const rows=JSON.parse(raw)
    assert.equal(rows.length,part.count)
    assert.equal([...new Set(rows.map(([term])=>term[0]))].join(''),part.initials)
    const {index}=openPostings({...meta,rows})()
    if(terms.size)source.update(',')
    source.update(JSON.stringify(index).slice(1,-1))
    for(const [term,fields] of index){
      assert.ok(!terms.has(term))
      const mapped=Object.entries(fields).map(([key,freq])=>[key,Object.entries(freq).map(([id,n])=>{
        assert.ok(rank.has(id))
        postings++
        return [rank.get(id),n]
      }).sort(([a],[b])=>a-b)])
      terms.set(term,sha(JSON.stringify(mapped)))
    }
  }
  source.update(sample.slice(pos))
  assert.equal(source.digest('hex'),meta.sourceSHA256)
  const byTerm=createHash('sha256')
  for(const key of [...terms.keys()].sort())byTerm.update(JSON.stringify([key,terms.get(key)])+'\n')
  return {docs,fields:meta.fieldIds,terms:terms.size,postings,frequencies:byTerm.digest('hex')}
}

const plan = receipt(name+'-search-cases.json')
const prior = receipt(plan.baseline)
const queries = [...prior.checks.map(row=>row.query), ...plan.targets.map(row=>row.query)]
const options = {fields:['title','titles','text'], storeFields:['title','titles'], tokenize:tokenizeSearch,
  searchOptions:{fuzzy:false,prefix:true,combineWith:'AND',boost:{title:4,text:2,titles:1}}}

async function load(folder) {
  const dir = join(folder,'assets/chunks')
  const names = readdirSync(dir).filter(file=>file.startsWith('@localSearchIndexroot.') && file.endsWith('.js'))
  assert.equal(names.length,1)
  const file = join(dir,names[0])
  const data = (await import(pathToFileURL(file))).default
  const dataRoot=JSON.parse(data)
  const kind=folder===join(root,'normal')?'normal':'pages'
  assert.deepEqual(dataRoot.parts.map(p=>p.fileName).sort(),readdirSync(join(folder,'assets/search')).map(n=>'assets/search/'+n).sort())
  verified[kind]={parts:dataRoot.parts.length,source:dataRoot.sourceSHA256}
  if(kind==='normal') {
    assert.equal(hash(readFileSync(file)),original.indexes[0].asset)
    assert.equal(dataRoot.sourceSHA256,reference.normal.source)
  } else {
    verified[kind].normalized=checkAllParts(dataRoot,folder)
    assert.deepEqual(verified[kind].normalized,reference.normal.verified)
    assert.deepEqual(verified[kind].normalized,reference.pages.verified)
  }
  const opened = new Set()
  const loader = makeLoader(globalThis, part=>{
    const raw = readFileSync(join(folder,part.fileName))
    assert.equal(part.fileName,'assets/search/'+hash(raw).slice(0,32)+'.json')
    assert.equal(part.integrity,'sha256-'+createHash('sha256').update(raw).digest('base64'))
    opened.add(part.fileName)
    return JSON.parse(raw)
  })
  return {index:loader.loadJSON(data,options), clear:loader.clear, sha256:hash(readFileSync(file)), opened}
}

const normal = await load(join(root,'normal'))
const staged = await load(join(stageFolder,'pages'))
const orderChanges=[], empty=[], targets=[]
let scoreChanges=0, maxScoreDifference=0
try {
  for (const [i,query] of queries.entries()) {
    const [a,b] = await Promise.all([normal.index.search(query),staged.index.search(query)])
    const byID = new Map(b.map((row,index)=>[row.id,{...row,index}]))
    assert.equal(byID.size,b.length)
    assert.equal(new Set(a.map(r=>r.id)).size,a.length)
    assert.equal(a.length,b.length)
    let changed = false
    for (const [index,row] of a.entries()) {
      const other = byID.get(row.id)
      assert.ok(other,query+' '+row.id)
      const diff = Math.abs(row.score-other.score)
      assert.ok(Number.isFinite(diff))
      if (diff) {scoreChanges++; maxScoreDifference=Math.max(maxScoreDifference,diff)}
      if (index<16 && other.index!==index) {
        changed=true
        assert.equal(b[index].score,other.score,query+' rank in staged result')
        assert.equal(a.find(r=>r.id===b[index].id).score,row.score,query+' rank in normal result')
      }
    }
    if (!a.length) empty.push(query)
    if (changed) orderChanges.push(query)
    if (i>=prior.checks.length) {
      const wanted=plan.targets[i-prior.checks.length].target
      assert.equal(a[0]?.id,wanted,query)
      assert.equal(b[0]?.id,wanted,query)
      targets.push({query,first:wanted,hits:a.length})
    }
  }
} finally {normal.clear(); staged.clear()}
assert.deepEqual(empty,prior.checks.filter(r=>r.hits===0).map(r=>r.query))
const result={commit:record.source,reference:original.commit,manifest:record.manifest,verified,checker:hash(readFileSync(new URL(import.meta.url))),
  plan:hash(readFileSync(new URL(name+'-search-cases.json',base))),baseline:hash(readFileSync(new URL(plan.baseline,base))),
  total:queries.length, identicalHitSets:queries.length, first16Identical:queries.length-orderChanges.length,
  tiedOrderChanges:orderChanges, empty,targets,scoreChanges,maxScoreDifference,
  indexes:[normal,staged].map(r=>({asset:r.sha256,partsOpened:r.opened.size}))}
assert.equal(result.total,758)
assert.deepEqual(result.targets,original.targets)
assert.equal(result.first16Identical,result.total)
assert.equal(result.plan,original.plan)
assert.equal(result.baseline,original.baseline)
const file=new URL('physical-search-20261214.json',base)
writeFileSync(file,JSON.stringify(result,null,2)+'\n')
console.log(result.total,result.first16Identical,result.targets.length,result.verified.pages)
