// Look up every title in the actual sharded Pages index and verify the matching landing page.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync, readdirSync, writeFileSync} from 'node:fs'
import {join, resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
import {makeLoader} from '../../docs/.vitepress/search-reuse.mjs'
import {tokenizeSearch} from '../../docs/.vitepress/search-tokenizer.mjs'

const sha = bytes => createHash('sha256').update(bytes).digest('hex')
const data = file => JSON.parse(readFileSync(file))
const catalogFile = new URL('../../docs/.vitepress/theme/data/catalog.json', import.meta.url)
const catalog = data(catalogFile)
const work = resolve(process.argv[2])
const [dir,...others] = readdirSync(work).filter(name => name.startsWith('pages-'))
assert.equal(others.length,0)
const build = data(join(work,'build.json'))
assert.equal(build.uploaded,false)
assert.equal(build.manifest,sha(readFileSync(join(work,dir,'manifest.json'))))
const site = join(work,dir,'pages')
const chunks = join(site,'assets','chunks')
const indexFile = readdirSync(chunks).filter(n=>n.startsWith('@localSearchIndexroot.') && n.endsWith('.js'))
assert.equal(indexFile.length,1)
const entry = join(chunks,indexFile[0])
const raw = (await import(pathToFileURL(entry))).default
const options = {fields:['title','titles','text'],storeFields:['title','titles'],tokenize:tokenizeSearch,
  searchOptions:{fuzzy:false,prefix:true,combineWith:'AND',boost:{title:4,text:2,titles:1}}}
const loader = makeLoader(globalThis,part=>{
  assert.match(part.fileName,/^assets\/search\/[0-9a-f]{32}\.json$/)
  const bytes=readFileSync(join(site,part.fileName))
  assert.equal('sha256-'+createHash('sha256').update(bytes).digest('base64'),part.integrity)
  return JSON.parse(bytes)
})
const index = loader.loadJSON(raw,options)
const totals={}, outcomes=[], exceptions=[]
try {
  for (const {title,slug,link,kind} of catalog) {
    const route='/llm-from-zero'+link
    const html=readFileSync(join(site,'zh-cn',slug+'.html'),'utf8')
    const hits=await index.search(title)
    const rank=hits.findIndex(h=>h.id.split('#')[0]===route)
    const row=totals[kind]??={pages:0,first:0,visible:0,found:0}
    row.pages++
    if (rank>=0) {
      const id=decodeURIComponent(hits[rank].id.split('#')[1])
      assert.ok(html.includes('id="'+id+'"'),[slug,id].join(' '))
      row.found++
      if (rank===0) row.first++
      if (rank<16) row.visible++
    }
    outcomes.push([slug,rank,rank===-1?null:hits[rank].id])
    if (rank!==0) exceptions.push({title,slug,rank1:rank<0?null:rank+1,hits:hits.length,top:hits[0]?.id??null})
  }
} finally {
  loader.clear()
}
assert.equal(outcomes.length,catalog.length)
assert.equal(outcomes.length,558)
assert.equal(new Set(outcomes.map(([slug])=>slug)).size,catalog.length)
const result={commit:build.source,manifest:build.manifest,script:sha(readFileSync(new URL(import.meta.url))),
  catalog:sha(readFileSync(catalogFile)),entry:sha(readFileSync(entry)),pages:outcomes.length,
  results:sha(JSON.stringify(outcomes)),totals,exceptions}
writeFileSync(join(work,'catalog-title-check.json'),JSON.stringify(result,null,2)+'\n')
console.log(totals,exceptions.length,exceptions.slice(0,4))
