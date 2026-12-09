import { strict as assert } from 'node:assert'
import { test } from 'node:test'
import { createHash } from 'node:crypto'
import MiniSearch from 'minisearch'
import { packSearch, openPostings } from '../docs/.vitepress/search-postings.mjs'
import { splitPostings } from '../docs/.vitepress/search-split.mjs'
import { makeLoader } from '../docs/.vitepress/search-reuse.mjs'
import { tokenizeSearch } from '../docs/.vitepress/search-tokenizer.mjs'

const options = {fields:['title','titles','text'],storeFields:['title','titles'],tokenize:tokenizeSearch,
  searchOptions:{fuzzy:false,prefix:true,combineWith:'AND',boost:{title:4,text:2,titles:1}}}
const src = new MiniSearch(options)
src.addAll([
  {id:'a',title:'GPU显存',titles:['算例'],text:'test tests 临时 𠀀甲 memory'},
  {id:'b',title:'GPU显存',titles:['算例'],text:'test tests 临时 𠀁乙 memory'},
  {id:'c',title:'CPU内存',titles:['空白'],text:'临时 𠀀丙 hello'}
])
const data = JSON.parse(JSON.stringify(src))
const original = MiniSearch.loadJS(data,options)
const files = new Map()
const manifest = splitPostings(packSearch(data),asset=>{
  const sha = createHash('sha256').update(asset.source).digest()
  assert.equal(asset.fileName,'assets/search/'+sha.toString('hex').slice(0,32)+'.json')
  files.set(asset.fileName,asset.source)
},1)
const json = JSON.stringify(manifest)
function read(part) {
  const raw = files.get(part.fileName)
  assert.equal(part.integrity,'sha256-'+createHash('sha256').update(raw).digest('base64'))
  return JSON.parse(raw)
}
function setup(t,request=read,config=options){
  const loader=makeLoader(globalThis,request)
  t.after(loader.clear)
  return loader.loadJSON(json,config)
}

test('every serialized row occurs once, including large groups and supplementary Han',()=>{
  const {parts,...header}=manifest
  const rows=parts.flatMap(read)
  assert.ok(parts.length>3)
  assert.equal(parts.filter(p=>p.initials.includes('𠀀'[0])).length,1)
  assert.deepEqual(openPostings({...header,rows})(),data)
})

test('lazy queries keep the full result objects and load only relevant groups',async t=>{
  const requested=[]
  const search=setup(t,p=>{requested.push(p);return read(p)})
  assert.deepEqual(await search.search('  '),[])
  assert.deepEqual(await search.search('猫'),[])
  assert.equal(requested.length,0)
  for(const q of ['GPU显存','GPU显存','te test','test te','𠀀','𠀀甲','算例','显','临时','GPU 显 显存']){
    assert.deepEqual(await search.search(q),original.search(q))
  }
  assert.equal(new Set(requested).size,requested.length)
  assert.ok(requested.length<files.size)
  assert.deepEqual(await search.search(MiniSearch.wildcard),original.search(MiniSearch.wildcard))
  assert.equal(requested.length,files.size)
})

test('simultaneous requests share work, a failed part rejects the entire query and can retry',async t=>{
  let failures=0
  const counts=new Map()
  const search=setup(t,p=>{
    counts.set(p.fileName,(counts.get(p.fileName)||0)+1)
    if(p.initials.includes('显')&&failures++===0)throw Error('offline')
    return read(p)
  })
  const [a,b]=await Promise.allSettled([search.search('gpu显存'),search.search('显存')])
  assert.equal(a.status,'rejected')
  assert.equal(b.status,'rejected')
  assert.deepEqual([...counts.values()],[1,1])
  assert.deepEqual(await search.search('显存 GPU'),original.search('显存 GPU'))
  assert.deepEqual([...counts.values()].sort(),[1,2])
})

test('incomplete payloads cannot masquerade as zero hits or remain cached',async t=>{
  let calls=0
  const search=setup(t,p=>++calls===1?[]:read(p))
  await assert.rejects(search.search('GPU'),/Incomplete/)
  assert.deepEqual(await search.search('GPU'),original.search('GPU'))
  assert.equal(calls,2)
})

test('query overrides, custom processing and fuzzy search can reach other starting letters',async t=>{
  const fuzzy={fuzzy:1,prefix:false}
  assert.deepEqual(await setup(t).search('xpu',fuzzy),original.search('xpu',fuzzy))
  for(const o of [{...options,processTerm:()=> 'gpu'},{...options,searchOptions:fuzzy}]){
    const ref=MiniSearch.loadJS(data,o)
    assert.deepEqual(await setup(t,read,o).search('xpu'),ref.search('xpu'))
    assert.ok(ref.search('xpu').length)
  }
})
