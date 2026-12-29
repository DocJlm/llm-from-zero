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
const info = load('rebuilt-search')
const [dir] = readdirSync(work).filter(name=>name.startsWith('pages-'))
const folder = join(work, dir)
assert.equal(hash(readFileSync(join(folder,'manifest.json'))), info.manifest)
const pages = join(folder,'pages')
const chunks = join(pages,'assets','chunks')
const names = readdirSync(chunks).filter(n=>/^@localSearchIndexroot\..+\.js$/.test(n))
assert.equal(names.length, 1)
const source = join(chunks,names[0])
assert.equal(hash(readFileSync(source)),info.entry)
const loader = makeLoader(globalThis,part=>{
  const raw=readFileSync(join(pages,part.fileName))
  assert.equal(part.fileName,'assets/search/'+hash(raw).slice(0,32)+'.json')
  return JSON.parse(raw)
})
const engine = loader.loadJSON((await import(pathToFileURL(source))).default,{
  fields:['title','titles','text'],storeFields:['title','titles'],tokenize:tokenizeSearch,
  searchOptions:{fuzzy:false,prefix:true,combineWith:'AND',boost:{title:4,text:2,titles:1}}
})
const build=load('build')
assert.equal(info.commit,build.source)
assert.equal(build.uploaded,false)

const earlier=JSON.parse(readFileSync(new URL('reader-standalone-20261228.json',import.meta.url))).search.extra
const teaching=JSON.parse(readFileSync(new URL('mistral-five-20261229-site.json',import.meta.url))).search.terms
const prefix='/llm-from-zero/zh-cn/'
const previous=[...earlier.seen,...earlier.fresh,...teaching.rows.map(r=>({...r,target:prefix+r.path}))]
assert.equal(previous.length,62)
const lessons=[
  ['05-text-language/sampling#greedy-rounding','本来该停','并列 编号 6','直接比较这两个分数','FP16 换成 FP32'],
  ['06-transformer/residual-normalization-ffn#variance-divisor','为什么方差会从','两个检查各把同一份平方和','1.499978','分母 倍数'],
  ['06-transformer/decoder-block#count-dropout-calls','会不会丢两次','同一个模块可以被调用两次','修改量 81','两次独立 存活概率'],
  ['14-evaluation-reliability/calibrating-confidence#calibration-rounding','给校准程序做一次数值检查','下游读到的两个值','多少次新并列','标签 改判']
]
const tests=lessons.flatMap(([path,...queries])=>queries.map((query,i)=>({query,target:prefix+'course/'+path,landing:i===0})))
const results=[]
try {
  for(const {query,target} of previous.concat(tests)){
    const hits=await engine.search(query)
    const rank=hits.findIndex(r=>target.includes('#')?r.id===target:r.id.split('#')[0]===target)+1
    results.push({query,target,rank,hits:hits.length,first:hits[0]?.id??null})
  }
}finally{loader.clear()}
const seen=results.slice(0,previous.length)
const fresh=results.slice(previous.length)
const changed=seen.filter((r,i)=>['rank','hits','first'].some(key=>r[key]!==previous[i][key]))
const record={commit:build.source,manifest:build.manifest,index:info.entry,seen,changed,fresh,
  script:hash(readFileSync(new URL(import.meta.url)))}
writeFileSync(join(work,'update-terms.json'),JSON.stringify(record,null,2)+'\n')
console.log('old',seen.length,'changes',changed.length)
for(const row of fresh) console.log(row.query,row.rank,row.hits,row.rank===1?'':row.first)
assert.ok(seen.every(row=>row.rank>0))
assert.ok(fresh.every((row,i)=>!tests[i].landing||row.rank===1))
