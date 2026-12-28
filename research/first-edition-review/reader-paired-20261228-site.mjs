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
const expected = JSON.parse(readFileSync(new URL('paired-index-20261228.json',import.meta.url)))
const phase = load('build')
assert.equal(phase.private,'55d0c6f1ae901f9476d90a5fd16ead320b0ad22c')
assert.equal(phase.projection.pairs.at(-2)[0],expected.pin)
const prior = JSON.parse(readFileSync(new URL('reader-voice-20261228.json',import.meta.url))).search.added.rows
try {
  for (const {query,target} of [...prior,...expected.fresh]) {
    const hits = await engine.search(query)
    const rank=hits.findIndex(r=>target.includes('#')?r.id===target:r.id.split('#')[0]===target)+1
    rows.push({query,target,rank,hits:hits.length,first:hits[0]?.id??null})
  }
} finally {loader.clear()}
assert.equal(rows.length,18)
assert.ok(rows.every(r=>r.rank===1),JSON.stringify(rows.filter(r=>r.rank!==1)))
assert.deepEqual(rows.slice(prior.length),expected.fresh)
const output={...info,script:hash(readFileSync(new URL(import.meta.url))),rows}
writeFileSync(join(work,'paired-terms.json'),JSON.stringify(output,null,2)+'\n')
console.log('old and new probes',rows.length)
