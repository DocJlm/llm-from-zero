// Use the client loader and the exact bundle whose full-title checks were recorded.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync, readdirSync, writeFileSync} from 'node:fs'
import {join, resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
import {makeLoader} from '../../docs/.vitepress/search-reuse.mjs'
import {tokenizeSearch} from '../../docs/.vitepress/search-tokenizer.mjs'

const hash = bytes => createHash('sha256').update(bytes).digest('hex')
const work = resolve(process.argv[2])
const load = name => JSON.parse(readFileSync(join(work, name+'.json')))
const {info} = load('checked-queries')
const [dir] = readdirSync(work).filter(name=>name.startsWith('pages-'))
const folder = join(work, dir)
assert.equal(hash(readFileSync(join(folder,'manifest.json'))), info.manifest)
const pages = join(folder,'pages')
const chunks = join(pages,'assets','chunks')
const names = readdirSync(chunks).filter(n=>/^@localSearchIndexroot\..+\.js$/.test(n))
assert.equal(names.length, 1)
const source = join(chunks,names[0])
assert.equal(hash(readFileSync(source)),info.index)
const loader = makeLoader(globalThis,part=>{
  const raw=readFileSync(join(pages,part.fileName))
  assert.equal(part.fileName,'assets/search/'+hash(raw).slice(0,32)+'.json')
  return JSON.parse(raw)
})
const engine = loader.loadJSON((await import(pathToFileURL(source))).default,{
  fields:['title','titles','text'],storeFields:['title','titles'],tokenize:tokenizeSearch,
  searchOptions:{fuzzy:false,prefix:true,combineWith:'AND',boost:{title:4,text:2,titles:1}}
})
const before=JSON.parse(readFileSync(new URL('reader-paired-20261228.json',import.meta.url)))
const phase=load('build')
assert.equal(phase.private,'cd0f0c44679a00602755e4da15ca2051caa83f0e')
assert.equal(phase.source,info.commit)
const prior=before.revision.search.extra.rows
assert.equal(prior.length,44)
const target='/llm-from-zero/zh-cn/course/'
const lesson='15-applications/task-state-and-memory#screen-and-messages'
const service='13-inference-deployment/model-service'
const added=[
  ['模型还能读到上一轮吗',lesson],
  ['上一轮问答从屏幕上藏起来',lesson],
  ['撤回笔记',lesson],
  ['resolved_source_refs',lesson],
  ['结构记录 重复放入',lesson],
  ['浏览器只告诉你第一站',service],
  ['笔记本 转发程序',service],
  ['模型一定在这台电脑上吗',service]
].map(([query,slug])=>({query,target:target+slug}))
const results=[]
try{
  for(const {query,target} of prior.concat(added)){
    const hits=await engine.search(query)
    const rank=hits.findIndex(r=>target.includes('#')?r.id===target:r.id.split('#')[0]===target)+1
    results.push({query,target,rank,hits:hits.length,first:hits[0]?.id??null})
  }
}finally{loader.clear()}
const seen=results.slice(0,prior.length)
const fresh=results.slice(prior.length)
const changed=seen.filter((r,i)=>r.rank!==prior[i].rank || r.hits!==prior[i].hits || r.first!==prior[i].first)
assert.ok(seen.every(r=>r.rank>0))
const record={...info,script:hash(readFileSync(new URL(import.meta.url))),seen,changed,fresh}
writeFileSync(join(work,'message-terms.json'),JSON.stringify(record,null,2)+'\n')
for(const row of fresh)console.log(row.query,row.rank,row.hits,row.first)
console.log('prior',seen.length,'changed',changed.length)
