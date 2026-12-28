// Check the sixteen revised pages using the same client bundle as the title tests.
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
  [
    "相关文件换位",
    "papers/codestral-embed#equal-gain"
  ],
  [
    "两道题怎么会改变",
    "papers/devstral-agents#sampling-unit"
  ],
  [
    "每个基准一票",
    "papers/shieldstral#dataset-f1"
  ],
  [
    "两柜的 F1",
    "labs/gallery-labels#pool-counts"
  ],
  [
    "净增 14",
    "papers/leanstral#newly-solved"
  ],
  [
    "凭空多出一次核验",
    "labs/proof-contract#verifier-denominator"
  ],
  [
    "票选出的值",
    "papers/numina-aimo#vote-filter"
  ],
  [
    "每批的和除以",
    "papers/magistral#uneven-microbatches"
  ],
  [
    "逐步抛签",
    "papers/maxproof#tie-branches"
  ],
  [
    "多补一个零",
    "papers/phi-speech-inputs#audio-boundary"
  ],
  [
    "九个胜率",
    "papers/voxtral-tts"
  ],
  [
    "共享专家为什么",
    "papers/mistral-general"
  ],
  [
    "留五个位",
    "labs/codec-packing"
  ],
  [
    "哪两条记录被接错",
    "labs/graph-paths#broken-link"
  ],
  [
    "先找最后一条记录",
    "labs/label-window"
  ],
  [
    "两种注意力保存方式",
    "labs/revision-ledger"
  ]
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
writeFileSync(join(work,'selection-terms.json'),JSON.stringify(output,null,2)+'\n')
for(const r of rows) console.log(r.query,r.rank,r.hits,r.first)
assert.equal(rows.length,16)
assert.ok(rows.every(row=>row.rank===1))
