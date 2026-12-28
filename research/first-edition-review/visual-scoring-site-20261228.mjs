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
const read=name=>JSON.parse(readFileSync(new URL(name+'.json',import.meta.url)))
const prior=read('catalog-edition-20261227').search.sections
const lessons=read('reader-lessons-20261228').search.added.rows
const goals=[
  ['同样加一分','papers/pixtral#turn-weight'],
  ['第四轮影响更大','papers/pixtral#turn-weight'],
  ['写成整数后','papers/glimmer-grounding#point-precision'],
  ['0.16 像素','papers/glimmer-grounding#point-precision'],
  ['两组胜率','papers/mistral-ocr#two-votes'],
  ['两张卡的分数','labs/document-blocks#combine-regions'],
  ['一个多出的预测框','papers/hunyuan-ocr10#box-order'],
  ['只换提交顺序','papers/hunyuan-ocr10#box-order'],
  ['两条回答一长一短','papers/hunyuan-ocr15#answer-denominators'],
  ['甲留下三项','papers/hunyuan-ocr15#answer-denominators'],
  ['B 放在前面','labs/seat-map-packing#seat-first-b'],
  ['裁切顺序换算','labs/crop-coordinates#crop-to-original'],
  ['三路投影共用','course/10-finetuning/lora-low-rank-updates#packed-input-rank'],
  ['17,891,328','course/10-finetuning/lora-low-rank-updates#packed-input-rank']
]
async function probe(query,target) {
  const hits=await engine.search(query)
  const rank=hits.findIndex(r=>target.includes('#')?r.id===target:r.id.split('#')[0]===target)+1
  return {query,target,rank,hits:hits.length,first:hits[0]?.id??null}
}
const differences=[],replayed=[],old=[]
try{
  for (const {observations} of Object.values(prior)) {
    for (const ref of observations) {
      assert.ok(ref.target||ref.rank===1)
      const obs=await probe(ref.query,ref.target||ref.first)
      old.push(obs)
      if (obs.rank!==ref.rank||obs.first!==ref.first||obs.hits!==ref.hits)differences.push({query:ref.query,
        previous:[ref.rank,ref.hits,ref.first],current:[obs.rank,obs.hits,obs.first]})
    }
  }
  for(const item of lessons)replayed.push(await probe(item.query,item.target))
  for(const [q,slug] of goals)rows.push(await probe(q,prefix+slug))
}finally{loader.clear()}
assert.equal(old.length,97)
assert.equal(replayed.length,10)
assert.ok(old.every(r=>r.rank>0))
assert.ok(replayed.every(r=>r.rank===1))
const output={...info,script:hash(readFileSync(new URL(import.meta.url))),
  previous:old.length,priorFirst:old.filter(v=>v.rank===1).length,
  oldDigest:hash(JSON.stringify(old)),differences,replayed,rows}
writeFileSync(join(work,'visual-terms.json'),JSON.stringify(output,null,2)+'\n')
for(const r of rows)console.log(r.query,r.rank,r.hits,r.first)
console.log('prior',output.priorFirst,'differences',differences.length)
