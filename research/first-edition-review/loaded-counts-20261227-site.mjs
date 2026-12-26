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
const options='course/02-computer-python/command-line-and-config#twice-rate'
const counts='course/04-neural-networks/data-and-batches#which-three'
const ddp='course/12-training-systems/data-parallel-training#count-presentations'
const threshold='labs/practice-audit#two-thresholds'
const cases=[
  ['同一个选项写两次，报告会用哪一个？',options],
  ['没有歧义的长选项缩写',options],
  ['交换两个门槛，答对的题会变少吗？',threshold],
  ['结果恰好是 0.75，程序就算对了吗？',counts],
  ['which_three.py',counts],
  ['补了一条又丢了两条，分母写几？',ddp],
  ['同叫 35B-A3B，为什么多了四十多 GB？','models/qwen-hybrid-state#same-label'],
  ['Qwen4 的 FP8 版为什么比一半还大？','labs/qwen3#qwen4-scales']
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
writeFileSync(join(work,'counts-sections.json'),JSON.stringify({
  ...info,rows,script:hash(readFileSync(new URL(import.meta.url)))
},null,2)+'\n')
