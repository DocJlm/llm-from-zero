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
 ['把北京拆成两块','models/kimi-k3#word-pieces'],
 ['装进两个文字块','course/05-text-language/tokenizers-and-bpe'],
 ['同一段对话 昨天是哪天','models/mistral-general-models#template-calendar'],
 ['两个答案 五个字符','models/mistral-general-models#template-calendar'],
 ['八个分片都没换','models/molmo-grounding#processor-location'],
 ['落选的六组','models/mistral-early#selected-denominator'],
 ['固定前两名 只调落选者','papers/mixtral#route-two']
]
try {
  for (const [query,target] of cases) {
    const results=await engine.search(query)
    const rank=results.findIndex(r=>target.includes('#')?r.id===prefix+target:r.id.split('#')[0]===prefix+target)+1
    rows.push({query,target:prefix+target,rank,hits:results.length,first:results[0]?.id})
    console.log(query,rank,results.length,results[0]?.id)
  }
} finally { loader.clear() }
for (const row of rows) assert.equal(row.rank,1,row.query)
writeFileSync(join(work,'revisions-model.json'),JSON.stringify({
  ...info,rows,script:hash(readFileSync(new URL(import.meta.url)))
},null,2)+'\n')
