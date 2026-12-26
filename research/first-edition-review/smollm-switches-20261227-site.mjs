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
const rows=[]
const prefix='/llm-from-zero/zh-cn/'
const chat='course/10-finetuning/chat-templates-and-labels#assistant-span'
const cache='course/13-inference-deployment/kv-cache#four-plus-three'
const model='models/smollm#switches'
const cases=[
  ['编号一个没变，计分位置为什么少了七个？',chat],
  ['inspect_labels',chat],
  ['后版的三个目标里，哪一个最容易被误删',chat],
  ['同一份模型，缓存到底开没开？',model],
  ['model.generation_config.use_cache',model],
  ['输入四个，再生成三个，为什么只存六个？',cache],
  ['第四层没做位置旋转',cache],
  ['能再减掉 384 字节吗',cache]
]
try {
  for (const [query,target] of cases) {
    const results=await engine.search(query)
    const rank=results.findIndex(r=>r.id===prefix+target)+1
    rows.push({query,rank,hits:results.length,first:results[0]?.id})
    console.log(query,rank,results.length,results[0]?.id)
  }
} finally { loader.clear() }
for (const row of rows) assert.equal(row.rank,1,row.query)
writeFileSync(join(work,'switch-sections.json'),JSON.stringify({
  ...info,rows,script:hash(readFileSync(new URL(import.meta.url)))
},null,2)+'\n')
