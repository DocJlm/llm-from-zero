// Audit the actual result order separately from equivalence of tied rankings.
// Neither the index nor the scores are rounded or sorted for this comparison.
import assert from 'node:assert/strict'
import { readFileSync, realpathSync, writeFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { dirname, join } from 'node:path'
import { pathToFileURL } from 'node:url'
import { makeLoader } from '../../docs/.vitepress/search-reuse.mjs'
import { tokenizeSearch } from '../../docs/.vitepress/search-tokenizer.mjs'

const sha = b => createHash('sha256').update(b).digest('hex')
const review = process.argv[3] ?? 'heading-return'
assert.ok(['heading-return','span-marks','han-titles'].includes(review))
const local = name => new URL('./'+review+'-'+name+'.json', import.meta.url)
const read = name => JSON.parse(readFileSync(local(name)))
const options = {fields:['title','titles','text'],storeFields:['title','titles'],tokenize:tokenizeSearch,
  searchOptions:{fuzzy:false,prefix:true,combineWith:'AND',boost:{title:4,text:2,titles:1}}}

function compare(left, right, limit=16) {
  // A moved item must tie with the item occupying its old slot in BOTH builds.
  const maps = [left,right].map(rows => new Map(rows.map((r,i)=>[r.id,i])))
  for (const [i,rows] of [left,right].entries()) {
    assert.equal(maps[i].size, rows.length)
    assert.ok(rows.every((r,j) => Number.isFinite(r.score) && (!j || rows[j-1].score>=r.score)))
  }
  assert.deepEqual(new Set(maps[0].keys()), new Set(maps[1].keys()))
  assert.deepEqual(new Set(left.slice(0,limit).map(r=>r.id)), new Set(right.slice(0,limit).map(r=>r.id)))
  const moved = []
  for (const [i,a] of left.slice(0,limit).entries()) {
    const b = right[i]
    if (a.id === b.id) continue
    const j = maps[1].get(a.id), k = maps[0].get(b.id)
    assert.equal(left[k].score, a.score)
    assert.equal(right[j].score, b.score)
    moved.push({id:a.id, from:i+1, to:j+1, original:a.score, staged:right[j].score})
  }
  return moved
}

const mock = (...scores) => scores.map((score,id)=>({score,id}))
const two=mock(4,3,3), swapped=[two[0],two[2],two[1]]
assert.equal(compare(two,swapped).length,2)
assert.throws(()=>compare(mock(4,3,2.9999999999999996),swapped))
assert.throws(()=>compare(swapped,mock(4,3,2)))
assert.throws(()=>compare(two,swapped,2))
assert.throws(()=>compare(two,swapped.slice(0,2)))
assert.throws(()=>compare(two,[two[0],two[1],two[1]]))

async function load(folder, asset) {
  const path = join(folder,'assets/chunks',asset.name)
  assert.equal(sha(readFileSync(path)),asset.sha256)
  const json = (await import(pathToFileURL(path))).default
  const loader = makeLoader(globalThis, p => {
    const raw=readFileSync(join(folder,p.fileName))
    assert.equal(p.fileName,'assets/search/'+sha(raw).slice(0,32)+'.json')
    assert.equal(p.integrity,'sha256-'+createHash('sha256').update(raw).digest('base64'))
    return JSON.parse(raw)
  })
  return {index:loader.loadJSON(json,options), clear:loader.clear}
}

const folder = realpathSync(process.argv[2])
const root = realpathSync(process.env.LLM_BOOK_REVIEW_DIR)
assert.equal(dirname(folder),root)
const pages = read('pages'), normal = read('index'), stage = read('stage')
assert.equal(sha(readFileSync(join(folder,'manifest.json'))),stage.manifest_sha256)
assert.equal(stage.commit,pages.commit)
const a = await load(join(root,'normal'),normal.asset)
const b = await load(join(folder,'pages'),pages.asset)
const changes=[], hash=createHash('sha256')
try {
  for (const r of pages.checks) {
    const before=await a.index.search(r.query), after=await b.index.search(r.query)
    hash.update(JSON.stringify([r.query,before])+'\n')
    assert.equal(sha(JSON.stringify(after)),r.sha256)
    const moved=compare(before,after)
    assert.equal(moved.length===0, r.top16)
    if (moved.length) changes.push({query:r.query, moved})
  }
} finally {
  a.clear()
  b.clear()
}
assert.equal(hash.digest('hex'),normal.result_sha256)
assert.deepEqual(changes.map(c=>c.query),pages.changedTop16)
assert.equal(pages.probes,pages.checks.length)
const report={commit:stage.commit, checker:sha(readFileSync(new URL(import.meta.url))),
  ordinary:sha(readFileSync(local('index'))), staged:sha(readFileSync(local('pages'))),
  probes:pages.probes, identicalTop16:pages.probes-changes.length, changes,
  negativeCases:5, scope:'Compare top 16 IDs without reordering. Reject an unequal-score move in either build, missing IDs, repeated IDs or a changed cutoff set.'}
writeFileSync(local('ties'),JSON.stringify(report,null,2)+'\n')
console.log(report.identicalTop16, report.changes)
