// Reconstruct both MiniSearch indexes without retaining millions of postings at once.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import { localPreview } from './local-preview-stamps.mjs'
import { openPostings } from '../../docs/.vitepress/search-postings.mjs'

const sha=bytes=>createHash('sha256').update(bytes).digest('hex')
const file=name=>new URL(name+'.json',import.meta.url)
const read=name=>JSON.parse(readFileSync(file(name)))
const [work,old]=process.argv.slice(2).map(p=>resolve(p))
const index=read('weights-index')
const expected=read('weights-expected')
const prior=read('graph-paths-index')
assert.deepEqual(localPreview(work),index.localPreview)
assert.deepEqual(localPreview(old),prior.localPreview)
assert.equal(expected.prior,prior.commit)
const catalog=read('../../docs/.vitepress/theme/data/catalog')
const opt = 'course/10-finetuning/lora-low-rank-updates'
const next = 'models/hunyuan-a13b'
const score = 'course/14-evaluation-reliability/designing-task-evaluation'
const name = 'models/chatglm-glm4'
const vectors = 'course/15-applications/retrieval-vectors'
const labels = 'course/10-finetuning/chat-templates-and-labels'
const previous = 'course/15-applications/retrieval-answer-evaluation'
const neighbor = 'course/15-applications/retrieval-grounded-answers'

const sample=[labels,previous,neighbor,vectors,name,next,opt,score]
const changed=sample.filter(k=>k!==neighbor)
assert.deepEqual(changed.map(s=>'docs/zh-cn/'+s+'.md').sort(),expected.changed)

function checkAllParts({parts,...meta},dir) {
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
    assert.match(part.fileName,/^assets\/search\/[0-9a-f]{32}\.json$/)
    const raw=readFileSync(join(dir,part.fileName))
    assert.equal(part.fileName,'assets/search/'+sha(raw).slice(0,32)+'.json')
    assert.equal(part.integrity,'sha256-'+createHash('sha256').update(raw).digest('base64'))
    const rows=JSON.parse(raw)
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
function inspect(dir,k) {
  const html=readFileSync(join(dir,'zh-cn',k+'.html'),'utf8')
  return html.match(/<main\b[^>]*>([\s\S]+?)<\/main>/)[1]
}

const proof={commit:index.commit,driver:sha(readFileSync(new URL(import.meta.url))),
  inputs:Object.fromEntries(['graph-paths-index','weights-index','weights-expected'].map(k=>[k,sha(readFileSync(file(k)))]))}
for(const kind of ['normal','pages']){
  const dir=join(work,kind),chunks=join(dir,'assets/chunks')
  const scripts=readdirSync(chunks).filter(n=>/^@localSearchIndexroot\.[^.]+\.js$/.test(n))
  assert.equal(scripts.length,1)
  const script=join(chunks,scripts[0])
  assert.equal(sha(readFileSync(script)),index[kind].index)
  const db=JSON.parse((await import(pathToFileURL(script))).default)
  assert.deepEqual(db.parts.map(p=>p.fileName).sort(),readdirSync(join(dir,'assets/search')).map(n=>'assets/search/'+n).sort())
  const verified=checkAllParts(db,dir)
  assert.deepEqual(verified,expected.verifiedIndex)
  const bodies=new Map(),delta=[]
  for(const {slug:k} of catalog){
    let main=inspect(dir,k)
    if(main!==inspect(join(old,kind),k))delta.push(k)
    if(kind==='pages' && [labels,opt,vectors,previous,neighbor].includes(k)){
      const lab=[labels,opt].includes(k)?'finetuning-experiments':'application-retrieval'
      const remote='<a href="https://github.com/DocJlm/llm-from-zero/releases/download/first-edition-rehearsal/'+lab+'.zip" target="_blank" rel="noreferrer">'
      assert.equal(main.split(remote).length,2)
      main=main.replace(remote,'<a href="/llm-from-zero/labs/'+lab+'/'+lab+'.zip">')
    }
    bodies.set(k,sha(main))
  }
  assert.deepEqual(delta.sort(),changed.slice().sort())
  assert.deepEqual(sample.map(k=>bodies.get(k)),expected.bodies)
  proof[kind]={parts:db.parts.length,source:db.sourceSHA256,verified,pages:bodies.size,delta,
               unchanged:bodies.size-delta.length,sample:Object.fromEntries(sample.map(k=>[k,bodies.get(k)]))}
  console.log(kind,proof[kind].parts,verified.terms,verified.postings,proof[kind].unchanged)
}
writeFileSync(file('weights-postings'),JSON.stringify(proof,null,2)+'\n')
