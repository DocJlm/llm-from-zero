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
const goals=[
  ['至少几题换了对错','papers/phi-textbooks#paired-passes'],
  ['从减了三分','labs/catalog-neighbors#which-cards'],
  ['代码占多少','papers/granite-early#code-share'],
  ['参照一减','labs/label-mixture#largest-gap'],
  ['多出的 4.2 分','papers/minitron#equal-budget'],
  ['速度调到 1.2','course/16-multimodal/speech-generation-dialogue#speech-clock'],
  ['六次请求','course/16-multimodal/speech-generation-dialogue#wave-requests'],
  ['第一段安静','papers/seed-full-duplex#last-played-frame'],
  ['八组的预算','labs/glmv-curriculum-sampling#group-budget'],
  ['验证标签各选了谁','labs/label-channel-pruning#two-losses']
]
async function probe(query,target) {
  const hits=await engine.search(query)
  const rank=hits.findIndex(r=>target.includes('#')?r.id===target:r.id.split('#')[0]===target)+1
  return {query,target,rank,hits:hits.length,first:hits[0]?.id??null}
}
try {
  for (const [q,slug] of goals) rows.push(await probe(q,prefix+slug))
} finally {loader.clear()}
const output={...info,script:hash(readFileSync(new URL(import.meta.url))),rows}
writeFileSync(join(work,'paired-terms.json'),JSON.stringify(output,null,2)+'\n')
for(const r of rows) console.log(r.query,r.rank,r.hits,r.first)
