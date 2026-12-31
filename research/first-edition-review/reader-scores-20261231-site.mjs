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

const groups=['batch-perplexity-20261230','rag-prefix-20261230','signal-sources-20261230',
  'position-rows-20261231','log-settings-20261231','score-counts-20261231'].map(key=>
  JSON.parse(readFileSync(new URL(key+'-search.json',import.meta.url))).after.fresh)
const tests=groups.flat()
assert.deepEqual(groups.map(v=>v.length),[7,4,4,6,6,5])
const results=[]
try {
  for(const {query,target} of tests){
    const hits=await engine.search(query)
    const rank=hits.findIndex(r=>target.includes('#')?r.id===target:r.id.split('#')[0]===target)+1
    results.push({query,target,rank,hits:hits.length,first:hits[0]?.id??null})
  }
}finally{loader.clear()}
assert.deepEqual(results.map(r=>r.rank),tests.map(r=>r.rank))
assert.deepEqual(results.slice(-5),groups[5])
const record={commit:build.source,manifest:build.manifest,index:info.entry,fresh:results,
  script:hash(readFileSync(new URL(import.meta.url)))}
writeFileSync(join(work,'latest-terms.json'),JSON.stringify(record,null,2)+'\n')
console.log('latest',results.length)
