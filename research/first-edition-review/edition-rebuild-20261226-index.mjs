// Independently render the author Markdown, then compare to the physically shipped MiniSearch 7 index.
// The VitePress heading rules are checked against the installed 2.0.0-alpha.16 release.
import { createHash } from 'node:crypto'
import { readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { resolve, join } from 'node:path'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'
import { createMarkdownRenderer } from 'vitepress'
import MiniSearch from 'minisearch'
import config from '../../docs/.vitepress/config.mjs'
import { renderForSearch } from '../../docs/.vitepress/search-markdown.mjs'
import { packSearch, openPostings } from '../../docs/.vitepress/search-postings.mjs'
import { splitPostings } from '../../docs/.vitepress/search-split.mjs'
import { tokenizeSearch } from '../../docs/.vitepress/search-tokenizer.mjs'

const work=resolve(process.argv[2])
const read=f=>JSON.parse(readFileSync(f))
const hash=b=>createHash('sha256').update(b).digest('hex')
const mark=read(join(work,'build.json'))
const [folder,...others]=readdirSync(work).filter(s=>s.startsWith('pages-'))
assert.equal(others.length,0)
const site=join(work,folder)
assert.equal(hash(readFileSync(join(site,'manifest.json'))),mark.manifest)
const dir=join(site,'pages/assets/chunks')
const indices=readdirSync(dir).filter(k=>k.startsWith('@localSearchIndexroot.')&&k.endsWith('.js'))
assert.equal(indices.length,1)
const encoded=(await import(pathToFileURL(join(dir,indices[0])))).default
const {parts,...head}=JSON.parse(encoded)
const root=resolve('docs')
const catalog=read(join(root,'.vitepress/theme/data/catalog.json'))
const md=await createMarkdownRenderer(root,config.markdown,config.base)
const fields=['title','titles','text']
const opts={fields,storeFields:['title','titles'],tokenize:tokenizeSearch}
const docs=new Map()
const clean=v=>v.replace(/<[^>]*>/g,'')
const prefix=config.base.replace(/\/$/,'')
for(const row of catalog) {
  const relativePath='zh-cn/'+row.slug+'.md'
  const path=join(root,relativePath)
  const input=readFileSync(path,'utf8')
  assert.ok(!input.includes('<!--@include:'))
  const html=await renderForSearch(input,{relativePath,path,cleanUrls:true},md)
  const headers=[...html.matchAll(/<h([1-6])\b[^>]*>(.*?)<\/h\1>/gi)]
    .map(h=>({depth:Number(h[1]),start:h.index,end:h.index+h[0].length,
      match:h[2].match(/^(.*)<a\b[^>]* href="#([^"]+)"[^>]*>.*?<\/a>$/i)})).filter(h=>h.match)
  let stack=[]
  for(let j=0;j<headers.length;j++){
    const {depth,end,match}=headers[j]
    const title=clean(match[1]).trim()
    const body=html.slice(end,headers[j+1]?.start??html.length)
    if(!title||!body)continue
    if(depth===1)stack=[]
    const id=prefix+row.link+'#'+match[2]
    assert.ok(!docs.has(id),id)
    docs.set(id,{id,title,titles:stack.slice(0,depth-1).filter(Boolean),text:clean(body)})
    stack[depth-1]=title
  }
}
const shipped=Object.values(head.documentIds)
const order=[...docs.keys()]
const unique=new Set(shipped)
const minus=order.filter(id=>!unique.has(id))
const plus=shipped.filter(id=>!docs.has(id))
console.log('section identity',order.length,shipped.length,minus.length,plus.length,minus.slice(0,2),plus.slice(0,2))
assert.equal(unique.size,shipped.length)
assert.ok(!minus.length&&!plus.length&&order.length===shipped.length)
const stable=new Map([...unique].sort().map((id,i)=>[id,i]))

function reduce(data){
  const fingerprint=createHash('sha256')
  const ids=Object.values(data.documentIds)
  const normalized=ids.map(id=>stable.get(id))
  assert.equal(new Set(normalized).size,order.length)
  const sections=ids.map((id,k)=>[normalized[k],id,data.storedFields[k],data.fieldLength[k]]).sort((x,y)=>x[0]-y[0])
  fingerprint.update(JSON.stringify([data.documentCount,data.dirtCount,data.fieldIds,sections]))
  const terms=data.index.slice().sort(([a],[b])=>a<b?-1:a>b?1:0)
  let edges=0,occurrences=0
  for(const [term,fields] of terms){
    const row=[term]
    for(const [field,docs] of Object.entries(fields)){
      const entries=Object.entries(docs).map(([k,count])=>[normalized[k],count]).sort((x,y)=>x[0]-y[0])
      for(const [,count] of entries)occurrences+=count
      edges+=entries.length
      row.push([field,entries])
    }
    fingerprint.update(JSON.stringify(row))
    fingerprint.update('\n')
  }
  return {terms:terms.length,edges,occurrences,canonical:fingerprint.digest('hex')}
}

function generate(sequence){
  const engine=new MiniSearch(opts)
  for(const id of sequence)engine.add(docs.get(id))
  const raw=JSON.stringify(engine)
  const data=JSON.parse(raw)
  const split=splitPostings(packSearch(data),()=>{})
  const stats={rawBytes:Buffer.byteLength(raw),sha256:hash(raw),parts:split.parts.length,
    averages:data.averageFieldLength,first:sequence[0],last:sequence.at(-1)}
  return {...stats,...reduce(data)}
}

function decode(){
  const rows=[]
  for(const part of parts){
    const data=readFileSync(join(site,'pages',part.fileName))
    assert.equal(part.fileName,'assets/search/'+hash(data).slice(0,32)+'.json')
    rows.push(...JSON.parse(data))
  }
  const full=openPostings({...head,rows})()
  const raw=JSON.stringify(full)
  assert.equal(hash(raw),head.sourceSHA256)
  return {rawBytes:Buffer.byteLength(raw),sha256:hash(raw),parts:parts.length,averages:full.averageFieldLength,...reduce(full)}
}
const received=decode()
console.log('received',received)
globalThis.gc?.()
const serial=generate(order)
console.log('catalog',serial)
globalThis.gc?.()
const aligned=generate(shipped)
console.log('matched order',aligned)
assert.equal(received.canonical,serial.canonical)
assert.equal(received.sha256,aligned.sha256)
assert.equal(received.parts,aligned.parts)
const diff=serial.averages.map((a,i)=>Math.abs(a-received.averages[i]))
assert.ok(Math.max(...diff)<1e-9)
const result={manifest:mark.manifest,source:mark.source,program:hash(readFileSync(new URL(import.meta.url))),
  received,serial,aligned,pages:catalog.length,sections:docs.size,
  renumbered:order.filter((id,i)=>id!==shipped[i]).length,averageDifferences:diff}
writeFileSync(join(work,'semantic.json'),JSON.stringify(result,null,2)+'\n')
