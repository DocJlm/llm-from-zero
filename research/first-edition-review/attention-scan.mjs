// Use VitePress's own Markdown search pass, with no network listener or HTML output.
import { createServer, resolveConfig } from 'vitepress'
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { readFileSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'
import assert from 'node:assert/strict'
import { bookBuildMemory } from '../../docs/.vitepress/book-build-memory.mjs'
import { makeLoader } from '../../docs/.vitepress/search-reuse.mjs'
import { openPostings } from '../../docs/.vitepress/search-postings.mjs'
import { tokenizeSearch } from '../../docs/.vitepress/search-tokenizer.mjs'
import { planDownloads, redirectDownloads } from '../../scripts/stage-pages.mjs'

const original = '0355489fdf78bbb67967f7a94a19630906e81055'
const revision = process.argv[3] ?? original
assert.match(revision,/^[0-9a-f]{40}$/)
const before = revision===original
const prefix = process.argv[4] ?? 'attention'
const additions = ['precision','boundaries','candidates','roles','adapters','optimizer','weights']
assert.ok(['attention','graph-paths',...additions].includes(prefix))
const graphPaths = prefix==='graph-paths'
const count = additions.indexOf(prefix) + 1
const precision = count > 0
if (graphPaths || precision) assert.ok(!before)
const file = name => new URL(name+'.json',import.meta.url)
const read = name => JSON.parse(readFileSync(file(name)))
const sha = bytes => createHash('sha256').update(bytes).digest('hex')
const kind = process.argv[2]
assert.ok(['normal','pages'].includes(kind))
const clean = () => {
  const git = (...args) => execFileSync('git',args,{encoding:'utf8'}).trim()
  const inputs = ['docs','scripts','package.json','package-lock.json']
  assert.equal(git('diff','--name-only',revision,'--',...inputs),'')
  assert.equal(git('ls-files','--others','--exclude-standard','--',...inputs),'')
}
clean()
const cfg = await resolveConfig(resolve('docs'))
assert.equal(cfg.site.base,'/llm-from-zero/')
assert.equal(cfg.pages.length,graphPaths || precision ? 557 : 556)
cfg.buildConcurrency = 2
cfg.vite.optimizeDeps = {noDiscovery:true,include:[]}
if (kind==='pages') {
  const {moves} = planDownloads('first-edition-rehearsal',read('../../scripts/pages-downloads'))
  const setup = cfg.markdown.config
  cfg.markdown.config = async md => { await setup(md); redirectDownloads(md,moves) }
}
const server = await createServer(cfg.root,{watch:null,middlewareMode:true,hmr:false},undefined,cfg)
const id = '/@localSearchIndexroot'
let source
try {
  assert.ok(!server.httpServer?.listening)
  const plugins = server.config.plugins.filter(p=>p.name==='vitepress:local-search')
  assert.equal(plugins.length,1)
  source = await plugins[0].load(id)
} finally { await server.close() }
const parseModule = code => JSON.parse(code.replace(/^export default /,'').replace(/;$/,''))
const raw = parseModule(source)
const assets = new Map()
const manifest = bookBuildMemory.transform.call({emitFile({fileName,source}) {
  assert.ok(!assets.has(fileName))
  assets.set(fileName,source)
}},source,id)
const packed = parseModule(manifest.code)
const data = JSON.parse(packed)
assert.equal(data.sourceSHA256,sha(raw))
assert.equal(assets.size,data.parts.length)
for (const part of data.parts) {
  const contents = assets.get(part.fileName)
  assert.equal(part.fileName,'assets/search/'+sha(contents).slice(0,32)+'.json')
  assert.equal(part.integrity,'sha256-'+createHash('sha256').update(contents).digest('base64'))
}
const basis = precision ? 'graph-paths' : 'code-review'
// Include even the shards no query fetched. Map transient MiniSearch IDs to URL order
// to distinguish a different split from a change to any indexed term or frequency.
function checkAllParts({parts,...meta}) {
  const byURL=Object.entries(meta.documentIds).map(([id,url])=>[url,id]).sort(([a],[b])=>a<b?-1:a>b?1:0)
  const rank=new Map(byURL.map(([,id],i)=>[id,i]))
  const docs=sha(JSON.stringify(byURL.map(([url,id])=>[url,meta.fieldLength[id],meta.storedFields[id]])))
  const source=createHash('sha256')
  const sample=JSON.stringify(openPostings({...meta,rows:[]})())
  const marker='"index":[]'
  const pos=sample.lastIndexOf(marker)+marker.length-1
  assert.ok(pos>=marker.length)
  source.update(sample.slice(0,pos))
  let postings=0
  const terms=new Map()
  for(const part of parts){
    const rows=JSON.parse(assets.get(part.fileName))
    assert.equal(rows.length,part.count)
    assert.equal([...new Set(rows.map(([term])=>term[0]))].join(''),part.initials)
    const {index}=openPostings({...meta,rows})()
    if(terms.size)source.update(',')
    source.update(JSON.stringify(index).slice(1,-1))
    for(const [term,fields] of index){
      assert.ok(!terms.has(term))
      const mapped=Object.entries(fields).map(([key,freq])=>[key,Object.entries(freq).map(([id,n])=>{
        assert.ok(rank.has(id))
        postings++
        return [rank.get(id),n]
      }).sort(([a],[b])=>a-b)])
      terms.set(term,sha(JSON.stringify(mapped)))
    }
  }
  source.update(sample.slice(pos))
  assert.equal(source.digest('hex'),meta.sourceSHA256)
  const byTerm=createHash('sha256')
  for(const key of [...terms.keys()].sort())byTerm.update(JSON.stringify([key,terms.get(key)])+'\n')
  return {docs,fields:meta.fieldIds,terms:terms.size,postings,frequencies:byTerm.digest('hex')}
}
const verifiedIndex=prefix==='weights'?checkAllParts(data):undefined
const old = read(basis+'-index')
const known = read(basis+'-search-cases')
const plan = read(prefix+'-search-cases')
if (graphPaths) {
  const previous = read('attention-search-cases')
  assert.deepEqual(plan.targets.slice(0,previous.targets.length),previous.targets)
}
assert.equal(plan.baseline,known.baseline)
assert.deepEqual(plan.targets.slice(0,known.targets.length),known.targets)
const baseline = JSON.parse(readFileSync(new URL(plan.baseline,import.meta.url)))
const added = new Set(plan.targets.slice(known.targets.length).map(t=>t.target))
const ids = new Map(Object.entries(data.documentIds).map(([k,id])=>[id,data.storedFields[k]]))
const hierarchy = names => sha(JSON.stringify(names.sort().map(k=>[k,ids.get(k)])))
const previous = [...ids.keys()].filter(k=>!added.has(k))
console.log('headings',ids.size,'prior',previous.length,'parts',assets.size)
assert.equal(ids.size,data.documentCount)
assert.equal(previous.length,old.pages.sections)
assert.equal(hierarchy(previous),old.pages.headingDigest)
assert.equal(ids.size,previous.length+(precision ? count : graphPaths ? 13 : 8))
if (count > 1) {
  const parent = additions[count-2]
  const prior = read(parent+'-search-cases')
  assert.deepEqual(plan.targets.slice(0,-1),prior.targets)
  const latest = plan.targets.at(-1).target
  assert.equal(hierarchy([...ids.keys()].filter(k=>k!==latest)),read(parent+'-scan-'+kind).headings)
}
if (graphPaths) {
  const priorScan = read('attention-scan-'+kind)
  const latest = new Set(plan.targets.slice(-5).map(t=>t.target))
  assert.equal(hierarchy([...ids.keys()].filter(k=>!latest.has(k))),priorScan.headings)
}
const options = {fields:['title','titles','text'],storeFields:['title','titles'],tokenize:tokenizeSearch,
  searchOptions:{fuzzy:false,prefix:true,combineWith:'AND',boost:{title:4,text:2,titles:1}}}
const seen = new Set()
const loader = makeLoader(globalThis, part=>{
  seen.add(part.fileName)
  return JSON.parse(assets.get(part.fileName))
})
const index = loader.loadJSON(packed,options)
const queries = [...baseline.checks,...plan.targets]
const empty = [], targets = [], results = []
try {
  for (const {query,target} of queries) {
    const found = await index.search(query)
    const top = found.slice(0,16).map(r=>r.id)
    assert.equal(new Set(found.map(r=>r.id)).size,found.length)
    assert.ok(found.every(r=>ids.has(r.id)&&Number.isFinite(r.score)))
    if (!found.length) empty.push(query)
    if (target) { // Record both the target rank and the leading page on a mismatch.
      const rank = top.indexOf(target)+1
      if (rank!==1) console.log('rank',query,rank,top.slice(0,3))
      targets.push({query,target,rank,...(rank!==1?{first:top[0]}:{})})
    }
    results.push([query,sha(JSON.stringify(found.map(r=>r.id).sort())),top])
  }
} finally { loader.clear() }
assert.deepEqual(empty,baseline.checks.filter(r=>r.hits===0).map(r=>r.query))
if (before) {
  assert.deepEqual(targets.filter(row=>row.rank!==1).map(row=>[row.query,row.rank,row.first]),
    [['为什么差了 1.5 分',2,'/llm-from-zero/zh-cn/papers/gpt62-system-cards#重算出来为什么差了-0-1-分']])
} else assert.ok(targets.every(row=>row.rank===1))
clean()
const out = {revision,kind,driver:sha(readFileSync(new URL(import.meta.url))),plan:sha(readFileSync(file(prefix+'-search-cases'))),
  basis:old.commit, inputs:cfg.pages.length,oldSections:previous.length,sections:ids.size,
  headings:hierarchy([...ids.keys()]), raw:sha(raw),packed:sha(packed),parts:assets.size,opened:seen.size,
  queries:results.length,empty,first:targets.filter(row=>row.rank===1).length,newTargets:targets.slice(precision ? -count : graphPaths ? -13 : -8),
  hitSets:sha(JSON.stringify(results.map(([query,digest])=>[query,digest]))),
  first16:sha(JSON.stringify(results.map(([query,,top])=>[query,top]))),
  verifiedIndex,productionBundle:false,htmlRendered:false,uploaded:false}
console.log(out.queries,out.first,out.hitSets,out.first16)
writeFileSync(file(prefix+'-scan-'+(before?'before-':'')+kind),JSON.stringify(out,null,2)+'\n')
