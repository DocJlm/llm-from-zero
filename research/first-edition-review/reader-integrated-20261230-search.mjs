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

const earlier=JSON.parse(readFileSync(new URL('reader-ten-20261229.json',import.meta.url))).search.extra
const prefix='/llm-from-zero/zh-cn/'
const previous=[...earlier.seen,...earlier.fresh]
assert.equal(previous.length,169)
const records=load('section-plan')
assert.equal(records.manifest,build.manifest)
assert.equal(records.source,build.source)
const tests=Object.entries(records.revised).flatMap(([slug,row])=>
  Object.entries(row.anchors).map(([tag,query])=>({query,target:prefix+slug+'#'+tag})))
assert.equal(tests.length,45)
tests.push({query:'同样填入 10⁻⁸，第一步为什么差了五倍多？',
  target:prefix+'course/04-neural-networks/optimizers-and-learning-rate#adam-epsilon'})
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
assert.ok(fresh.every(row=>row.rank===1), JSON.stringify(fresh.filter(row=>row.rank!==1)))
