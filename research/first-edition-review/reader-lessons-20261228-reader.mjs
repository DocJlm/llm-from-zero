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
const cases=[
  ['查到了新版','course/01-understanding-models/prompt-retrieval-finetuning#handbook-budget'],
  ['漏掉 v2','course/01-understanding-models/prompt-retrieval-finetuning#handbook-budget'],
  ['8B 要存多少','course/01-understanding-models/model-size-and-openness#qwen-weight-bytes'],
  ['第二个平方项','course/04-neural-networks/autograd#hold-one-branch'],
  ['差分算出 8','course/04-neural-networks/autograd#hold-one-branch'],
  ['同样六个目标','course/10-finetuning/choosing-adaptation#two-averages'],
  ['首个加号','labs/stock-infilling#stock-first-tie'],
  ['入库 平票','labs/stock-infilling#stock-first-tie'],
  ['语音SVIP','papers/seed-liveinterpret'],
  ['字幕末包实验','labs/stream-tail']
]
try {
  for (const [query,target] of cases) {
    const results=await engine.search(query)
    const rank=results.findIndex(r=>target.includes('#')?r.id===prefix+target:r.id.split('#')[0]===prefix+target)+1
    rows.push({query,target:prefix+target,rank,hits:results.length,first:results[0]?.id})
    console.log(query,rank,results.length,results[0]?.id)
  }
} finally { loader.clear() }
assert.equal(rows.length,10)
writeFileSync(join(work,'lesson-terms.json'),JSON.stringify({
  ...info,rows,script:hash(readFileSync(new URL(import.meta.url)))
},null,2)+'\n')
