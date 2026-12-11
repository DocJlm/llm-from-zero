// Compare title postings without requiring identical document IDs between builds.
import assert from 'node:assert/strict'
import {readFileSync,writeFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {join} from 'node:path'
import {pathToFileURL} from 'node:url'
import {openPostings} from '../../docs/.vitepress/search-postings.mjs'

const sha=bytes=>createHash('sha256').update(bytes).digest('hex')
const resource=name=>new URL('./'+name, import.meta.url)
async function decode(dir,name) {
  const receipt=JSON.parse(readFileSync(resource(name+'-index.json')))
  const path=join(dir,'assets/chunks',receipt.asset.name)
  assert.equal(sha(readFileSync(path)),receipt.asset.sha256)
  const {parts,...meta}=JSON.parse((await import(pathToFileURL(path))).default)
  const rows=[]
  for (const part of parts) {
    const raw=readFileSync(join(dir,part.fileName))
    assert.equal('sha256-'+createHash('sha256').update(raw).digest('base64'),part.integrity)
    rows.push(...JSON.parse(raw))
  }
  const data=openPostings({...meta,rows})()
  assert.equal(sha(JSON.stringify(data)),receipt.source)
  return {data,source:receipt.source}
}

const a=await decode(process.argv[2],'span-marks')
const b=await decode(process.argv[3],'han-titles')
const old=a.data, fresh=b.data
assert.deepEqual(old.fieldIds,fresh.fieldIds)
const title=old.fieldIds.title
const ids=new Map(Object.entries(fresh.documentIds).map(([k,v])=>[v,+k]))
assert.equal(ids.size,fresh.documentCount)
assert.equal(ids.size,old.documentCount)
const was=new Map(old.index), now=new Map(fresh.index)
let original=0, added=0, eligible=0, revised=0
const proposed=new Map()
const remap=[]
for (const [id,url] of Object.entries(old.documentIds)) {
  const target=ids.get(url)
  remap[id]=target
  assert.notEqual(target,undefined)
  const doc=old.storedFields[id]
  assert.deepEqual(doc,fresh.storedFields[target])
  // Independent check from the neighboring runs, without calling tokenizeSearch.
  const terms=new Set()
  const runs=doc.title.normalize('NFC').split(/[ \t]*[，、：；。！？,;:!?]+[ \t]*/u)
  for (let j=1;j<runs.length;j++) {
    const left=Array.from(runs[j-1]).at(-1),right=Array.from(runs[j])[0]
    if ([left,right].every(c=>c && /^\p{Script=Han}$/u.test(c))) terms.add(left+right)
  }
  if (terms.size) eligible++
  let extra=0
  for (const pair of terms) {
    if (was.get(pair)?.[title]?.[id]) continue
    const count=now.get(pair)?.[title]?.[target]
    assert.equal(count,1,JSON.stringify([url,pair,count]))
    if (!proposed.has(pair))proposed.set(pair,new Set())
    proposed.get(pair).add(target)
    extra++
  }
  const lengths=old.fieldLength[id].slice()
  lengths[title]+=extra
  assert.deepEqual(lengths,fresh.fieldLength[target],url)
  if(extra)revised++
}
assert.equal(new Set(remap).size,ids.size)
for (const [token,fields] of was) {
  const other=now.get(token)
  for (const [k,freq] of Object.entries(fields)) {
    for (const [i,n] of Object.entries(freq)) {
      assert.equal(other[k][remap[i]],n,token)
      original++
    }
  }
}
let total=0
for (const [term,fields] of now) {
  for (const [k,freq] of Object.entries(fields)) {
    total+=Object.keys(freq).length
    if(+k===title && proposed.has(term))added+=proposed.get(term).size
  }
}
assert.equal(total,original+added)
const result={checker:sha(readFileSync(new URL(import.meta.url))),before:a.source,after:b.source,
  documents:ids.size, eligible, revised, oldTerms:was.size, newTerms:now.size,
  distinctPairs:proposed.size, original, added, total, dropped:0,
  scope:'Mapped by URL and fragment. Each old term/field/document count is unchanged. Every extra posting is a previously absent pair in the title field with count one.'}
writeFileSync(resource('han-titles-delta.json'),JSON.stringify(result,null,2)+'\n')
console.log(result)
