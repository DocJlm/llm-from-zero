// Check the actual rehearsal files and HTTP responses, allowing for different document IDs.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync, readdirSync, realpathSync, writeFileSync } from 'node:fs'
import { resolve, join, dirname, basename } from 'node:path'
import { pathToFileURL } from 'node:url'
import MiniSearch from 'minisearch'
import { openPostings } from '../../docs/.vitepress/search-postings.mjs'
import { tokenizeSearch } from '../../docs/.vitepress/search-tokenizer.mjs'
import { makeLoader } from '../../docs/.vitepress/search-reuse.mjs'

const sha = bytes => createHash('sha256').update(bytes).digest('hex')
const read = name => JSON.parse(readFileSync(new URL(name,import.meta.url)))
const parent = realpathSync(process.argv[2])
const alt = process.env.LLM_BOOK_REVIEW_DIR
assert.equal(dirname(parent),realpathSync(alt || 'tmp'))
assert.match(basename(parent),/^pages-[a-zA-Z0-9]+$/)
// A subsequent review can supply a different pair of receipts and frozen queries.
const review = process.argv[3] ?? 'search-parts'
const supplemental = {
  'split-ties-fit': ['split-ties',3],
  'joint-evidence': ['joint-evidence',32],
  'bind-result': ['bind-result',35],
  'feedback-agreement': ['feedback-agreement',37],
  'paper-titles': ['paper-titles',41],
  'word-diversity': ['word-diversity',43],
  'reader-inputs': ['reader-inputs',54],
  'batch-curvature': ['batch-curvature',64],
  'topic-project': ['topic-project',72],
  'shifted-windows': ['shifted-windows',75],
  'gpt4-omni': ['gpt4-omni',79],
  'shelf-chart': ['shelf-chart',93],
  'tulu-reader': ['tulu-reader',109],
  'smol-views': ['smol-views',115],
  'site-notices': ['site-notices',116],
  'pythia-release': ['pythia-release',119],
  'm4-cache': ['m4-cache',125],
  'teacher-guard': ['teacher-guard',127],
  'probe-storage': ['probe-storage',132],
  'nemotron-width': ['nemotron-width',136],
  'history-state': ['history-state',142],
  'dsa-reader': ['dsa-reader',147],
  'claude-repairs': ['claude-repairs',157],
  'scoring-evidence': ['scoring-evidence',164],
  'token-fields': ['token-fields',169],
  'study-controls': ['study-controls',174],
  'answer-units': ['answer-units',183],
  'view-controls': ['view-controls',189],
  'gradient-steps': ['gradient-steps',197],
  'rank-shares': ['rank-shares',204],
  'glm-windows': ['glm-windows',207],
  'glm-outputs': ['glm-outputs',212],
  'room-study': ['room-study',215],
  'project-walk': ['project-walk',219],
  'adapter-reload': ['adapter-reload',222],
  'factuality-units': ['factuality-units',228],
  'record-weights': ['record-weights',232],
  'study-routes': ['study-routes',238],
  'heading-return': ['heading-return',238],
  'span-marks': ['span-marks',241],
  'han-titles': ['han-titles',244]
}
assert.ok(review === 'search-parts' || Object.hasOwn(supplemental,review))
const receipt = read('./'+review+'-stage.json')
assert.equal(sha(readFileSync(join(parent,'manifest.json'))),receipt.manifest_sha256)
const original = read('./search-parts-index.json')
const normal = review === 'search-parts' ? original : read('./'+supplemental[review][0]+'-index.json')
const queries = normal.checks ?? [
  ...original.checks.map(({query})=>({query})),
  ...normal.hits.map(({q})=>({query:q}))
]
if (!normal.checks) {
  assert.equal(normal.priorChecks,original.checks.length)
  assert.equal(normal.hits.length,supplemental[review][1])
}
const address = 'http://127.0.0.1:4268/llm-from-zero/'

async function check(root, serve) {
  const chunks = join(root,'assets/chunks')
  const names = readdirSync(chunks).filter(f=>f.includes('localSearchIndexroot') && f.endsWith('.js'))
  assert.equal(names.length,1)
  const name = names[0], path = join(chunks,name), bytes = readFileSync(path)
  const asset = {name,bytes:bytes.length,sha256:sha(bytes)}
  if (serve) {
    const response = await fetch(address+'assets/chunks/'+name,{redirect:'error'})
    assert.equal(response.status,200)
    assert.ok(bytes.equals(Buffer.from(await response.arrayBuffer())))
  } else {
    for(const [k,v] of Object.entries(asset)) assert.equal(v,normal.asset[k])
  }
  const json = (await import(pathToFileURL(path))).default
  const {parts,...header} = JSON.parse(json)
  const files = readdirSync(join(root,'assets/search')).map(n=>'assets/search/'+n)
  assert.deepEqual(parts.map(p=>p.fileName).sort(),files.sort())
  const responses = new Map(), resources = []
  async function get({fileName,count,integrity,initials}) {
    const raw = readFileSync(join(root,fileName))
    assert.equal(fileName,'assets/search/'+sha(raw).slice(0,32)+'.json')
    assert.equal(integrity,'sha256-'+createHash('sha256').update(raw).digest('base64'))
    if(serve){
      const r = await fetch(address+fileName,{integrity,redirect:'error'})
      assert.equal(r.status,200)
      assert.ok(raw.equals(Buffer.from(await r.arrayBuffer())))
    }
    const rows = JSON.parse(raw)
    assert.equal(rows.length,count)
    assert.equal([...new Set(rows.map(([term])=>term[0]))].join(''),initials)
    responses.set(fileName,rows)
    return {fileName,count,bytes:raw.length,sha256:sha(raw)}
  }
  for(let i=0;i<parts.length;i+=6) resources.push(...await Promise.all(parts.slice(i,i+6).map(get)))
  const rows = parts.flatMap(p=>responses.get(p.fileName))
  const all = openPostings({...header,rows})()
  assert.equal(sha(JSON.stringify(all)),header.sourceSHA256)
  return {json,asset,resources,responses,all,source:header.sourceSHA256}
}

const dist = alt ? resolve(alt,'normal') : resolve('docs/.vitepress/dist')
const [a,b] = await Promise.all([check(dist,false),check(join(parent,'pages'),true)])
assert.equal(a.source,normal.sourceSHA256 ?? normal.source)
const old = a.all, fresh = b.all
const ids = new Map(Object.entries(fresh.documentIds).map(([id,url])=>[url,Number(id)]))
assert.equal(ids.size,fresh.documentCount)
assert.equal(ids.size,old.documentCount)
assert.deepEqual(old.fieldIds,fresh.fieldIds)
const convert = Object.values(old.documentIds).map((url,i)=>{
  const j = ids.get(url)
  assert.notEqual(j,undefined)
  assert.deepEqual(old.fieldLength[i],fresh.fieldLength[j])
  assert.deepEqual(old.storedFields[i],fresh.storedFields[j])
  return j
})
assert.equal(new Set(convert).size,ids.size)
const terms = new Map(fresh.index)
assert.equal(terms.size,old.index.length)
let postings = 0
for(const [word,fields] of old.index) {
  const other = terms.get(word)
  assert.deepEqual(Object.keys(fields),Object.keys(other))
  for(const [key,freq] of Object.entries(fields)) {
    assert.equal(Object.keys(freq).length,Object.keys(other[key]).length)
    for(const [id,n] of Object.entries(freq)) {
      assert.equal(n,other[key][convert[id]])
      postings++
    }
  }
  terms.delete(word)
}
assert.equal(terms.size,0)

const options={fields:['title','titles','text'],storeFields:['title','titles'],tokenize:tokenizeSearch,
  searchOptions:{fuzzy:false,prefix:true,combineWith:'AND',boost:{title:4,text:2,titles:1}}}
const left=MiniSearch.loadJS(old,options), right=MiniSearch.loadJS(fresh,options)
const loader=makeLoader(globalThis,p=>b.responses.get(p.fileName))
const parts=loader.loadJSON(b.json,options)
const checks=[], aggregate=createHash('sha256')
try {
  for(const {query,sha256} of queries) {
    const before=left.search(query), full=right.search(query), actual=await parts.search(query)
    if (normal.checks) assert.equal(sha(JSON.stringify(before)),sha256)
    aggregate.update(JSON.stringify([query,before])+'\n')
    assert.deepEqual(actual,full,query)
    const expected=normal.hits?.find(row=>row.q===query)
    if (expected) assert.equal(actual.findIndex(row=>row.id===expected.id)+1,expected.rank,query)
    assert.equal(before.length,full.length)
    assert.deepEqual(new Set(before.map(r=>r.id)),new Set(full.map(r=>r.id)))
    const top16=before.slice(0,16).every((row,i)=>row.id===full[i].id)
    checks.push({query,hits:actual.length,top16,sha256:sha(JSON.stringify(actual))})
  }
} finally {loader.clear()}
if (!normal.checks) assert.equal(aggregate.digest('hex'),normal.result_sha256)
const result={commit:receipt.commit,asset:b.asset,sourceSHA256:b.source,terms:old.index.length,postings,
  documents:ids.size,remapped:convert.filter((j,i)=>i!==j).length,probes:checks.length,
  changedTop16:checks.filter(r=>!r.top16).map(r=>r.query),parts:b.resources.length,
  checker:sha(readFileSync(new URL(import.meta.url))),resources:b.resources,checks,
  scope:'普通构建与预演版按锚点逐项比对词频、字段长度、标题和命中集合。预演版清单和各分组逐个核 HTTP 字节，完整检索与按需检索对照使用同一预演输出。'}
writeFileSync(new URL(review+'-pages.json',import.meta.url),JSON.stringify(result,null,2)+'\n')
console.log(result.parts,result.probes,result.changedTop16,result.postings,result.remapped)
