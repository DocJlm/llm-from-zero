// Compare the actual site loaders. The prior receipt supplies the unchanged query list.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync, readdirSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import { makeLoader } from '../../docs/.vitepress/search-reuse.mjs'
import { tokenizeSearch } from '../../docs/.vitepress/search-tokenizer.mjs'

const base = new URL('.', import.meta.url)
const receipt = name => JSON.parse(readFileSync(new URL(name,base)))
const hash = raw => createHash('sha256').update(raw).digest('hex')
const [stageFolder, name] = process.argv.slice(2)
assert.ok(stageFolder && /^[a-z][a-z0-9-]*$/.test(name))
// Local-only variant of paired-site-search.mjs. No deployment manifest is produced.
import { localPreview } from './local-preview-stamps.mjs'
const root = resolve(stageFolder)
const stage = localPreview(root)
const plan = receipt(name+'-search-cases.json')
const prior = receipt(plan.baseline)
const queries = [...prior.checks.map(row=>row.query), ...plan.targets.map(row=>row.query)]
const options = {fields:['title','titles','text'], storeFields:['title','titles'], tokenize:tokenizeSearch,
  searchOptions:{fuzzy:false,prefix:true,combineWith:'AND',boost:{title:4,text:2,titles:1}}}

async function load(folder) {
  const dir = join(folder,'assets/chunks')
  const names = readdirSync(dir).filter(file=>file.startsWith('@localSearchIndexroot.') && file.endsWith('.js'))
  assert.equal(names.length,1)
  const file = join(dir,names[0])
  const data = (await import(pathToFileURL(file))).default
  const opened = new Set()
  const loader = makeLoader(globalThis, part=>{
    const raw = readFileSync(join(folder,part.fileName))
    assert.equal(part.fileName,'assets/search/'+hash(raw).slice(0,32)+'.json')
    assert.equal(part.integrity,'sha256-'+createHash('sha256').update(raw).digest('base64'))
    opened.add(part.fileName)
    return JSON.parse(raw)
  })
  return {index:loader.loadJSON(data,options), clear:loader.clear, sha256:hash(readFileSync(file)), opened}
}

const normal = await load(join(root,'normal'))
const staged = await load(join(stageFolder,'pages'))
const orderChanges=[], empty=[], targets=[]
let scoreChanges=0, maxScoreDifference=0
try {
  for (const [i,query] of queries.entries()) {
    const [a,b] = await Promise.all([normal.index.search(query),staged.index.search(query)])
    const byID = new Map(b.map((row,index)=>[row.id,{...row,index}]))
    assert.equal(byID.size,b.length)
    assert.equal(new Set(a.map(r=>r.id)).size,a.length)
    assert.equal(a.length,b.length)
    let changed = false
    for (const [index,row] of a.entries()) {
      const other = byID.get(row.id)
      assert.ok(other,query+' '+row.id)
      const diff = Math.abs(row.score-other.score)
      assert.ok(Number.isFinite(diff))
      if (diff) {scoreChanges++; maxScoreDifference=Math.max(maxScoreDifference,diff)}
      if (index<16 && other.index!==index) {
        changed=true
        assert.equal(b[index].score,other.score,query+' rank in staged result')
        assert.equal(a.find(r=>r.id===b[index].id).score,row.score,query+' rank in normal result')
      }
    }
    if (!a.length) empty.push(query)
    if (changed) orderChanges.push(query)
    if (i>=prior.checks.length) {
      const wanted=plan.targets[i-prior.checks.length].target
      assert.equal(a[0]?.id,wanted,query)
      assert.equal(b[0]?.id,wanted,query)
      targets.push({query,first:wanted,hits:a.length})
    }
  }
} finally {normal.clear(); staged.clear()}
assert.deepEqual(empty,prior.checks.filter(r=>r.hits===0).map(r=>r.query))
const result={localPreview:stage,commit:stage.commit,checker:hash(readFileSync(new URL(import.meta.url))),
  plan:hash(readFileSync(new URL(name+'-search-cases.json',base))),baseline:hash(readFileSync(new URL(plan.baseline,base))),
  total:queries.length, identicalHitSets:queries.length, first16Identical:queries.length-orderChanges.length,
  tiedOrderChanges:orderChanges, empty,targets,scoreChanges,maxScoreDifference,
  indexes:[normal,staged].map(r=>({asset:r.sha256,partsOpened:r.opened.size}))}
writeFileSync(new URL(name+'-search.json',base),JSON.stringify(result,null,2)+'\n')
console.log(result.total,result.first16Identical,result.tiedOrderChanges,result.targets.slice(-2))
