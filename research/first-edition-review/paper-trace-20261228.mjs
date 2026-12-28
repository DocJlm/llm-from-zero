// Rebuild both versions of the full local search index without materializing any ZIP.
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync, existsSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { resolve, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { makeLoader } from '../../docs/.vitepress/search-reuse.mjs'
import assert from 'node:assert/strict'
import { createMarkdownRenderer } from 'vitepress'
import MiniSearch from 'minisearch'
import config from '../../docs/.vitepress/config.mjs'
import { renderForSearch } from '../../docs/.vitepress/search-markdown.mjs'
import { packSearch } from '../../docs/.vitepress/search-postings.mjs'
import { splitPostings } from '../../docs/.vitepress/search-split.mjs'
import { tokenizeSearch } from '../../docs/.vitepress/search-tokenizer.mjs'

const self=fileURLToPath(import.meta.url)
const read=p=>JSON.parse(readFileSync(p))
const ref=name=>new URL(name+'.json',import.meta.url)
const hash=b=>createHash('sha256').update(b).digest('hex')
const baseline=read(ref('selection-site-20261228'))
const old=baseline.search
const prev=read(ref('sampling-search-20261228-after'))
const pin='6dd4555addba0aca41784b24ce72b944dbd96860'
const batches=["block-and-picture-20261228","surface-and-motion-20261228","seedance-editions-20261228","three-world-reports-20261228","gemini-comparisons-20261228"]
const editions=read(ref('seedance-editions-20261228-probes')).originals
const header=source=>source.match(/^---\r?\n[\s\S]*?\r?\n---\r?\n/)[0]
const beforeCatalog=execFileSync('git',['--no-replace-objects','show',pin+':docs/.vitepress/theme/data/catalog.json'],{maxBuffer:16*1024*1024})
const indexProof=read(ref('seedance-editions-20261228-render')).index
assert.equal(hash(beforeCatalog),indexProof.before)
assert.equal(hash(readFileSync('docs/.vitepress/theme/data/catalog.json')),indexProof.after)
const additional=batches.flatMap(name=>read(ref(name+'-probes')).terms.map(([q,k])=>[q,'papers/'+k]))
const additions=new Map()
for(const [,slug] of additional){
  const [page,anchor]=slug.split('#')
  const file='docs/zh-cn/'+page+'.md'
  if(!additions.has(file))additions.set(file,[])
  additions.get(file).push(anchor)
}
const anchors=html=>[...html.matchAll(/<h[1-6][^>]+\bid="([^"]+)"/g)].map(m=>m[1])
const priorHtml=new Map()
const review={files:{}}
for(const name of batches){
  const {entries}=read(ref(name+'-render'))
  for(const [path,row] of Object.entries(entries)){
    assert.ok(!review.files[path])
    assert.deepEqual(row.extra,additions.get(path))
    review.files[path]={before:row.before,source:row.after}
  }
}
assert.deepEqual([...additions.keys()].sort(),Object.keys(review.files).sort())
async function replay(before) {
  const replacements=new Map(), checked=[]
  for(const [path,entry] of Object.entries(review.files)) {
    const stored=execFileSync('git',['--no-replace-objects','show',pin+':'+path],{encoding:'utf8'})
    const current=readFileSync(path,'utf8')
    assert.equal(hash(stored),entry.before)
    if(entry.source)assert.equal(hash(current),entry.source)
    assert.notEqual(hash(current),entry.before)
    const item=editions[path.split('/').at(-1).slice(0,-3)]
    const prevEdition=editions['seedance-evaluation']
    const expected=item?header(stored).replace(prevEdition.title,item.title).replace(prevEdition.url,item.url):header(stored)
    assert.equal(header(current),expected)
    replacements.set(resolve(path),before?stored:current)
    checked.push({path,before:hash(stored),after:hash(current)})
  }
  const root=resolve('docs')
  const catalog=before?JSON.parse(beforeCatalog):read(join(root,'.vitepress/theme/data/catalog.json'))
  const md=await createMarkdownRenderer(root,config.markdown,config.base)
  const fields=['title','titles','text']
  const opts={fields,storeFields:['title','titles'],tokenize:tokenizeSearch}
  const docs=new Map()
  const clean=v=>v.replace(/<[^>]*>/g,'')
  const prefix=config.base.replace(/\/$/,'')
  for(const row of catalog) {
    const relativePath='zh-cn/'+row.slug+'.md'
    const path=join(root,relativePath)
    const input=replacements.get(path)??readFileSync(path,'utf8')
    assert.ok(!input.includes('<!--@include:'))
    const html=await renderForSearch(input,{relativePath,path,cleanUrls:true},md)
    if(replacements.has(path)){
      assert.ok(!html.includes('katex-error'))
      const key='docs/'+relativePath
      const normal=await md.renderAsync(input,{relativePath,path,cleanUrls:true})
      assert.ok(!normal.includes('katex-error'),key)
      const ids=anchors(normal)
      assert.deepEqual(anchors(html),ids)
      assert.equal(new Set(ids).size,ids.length)
      const file=checked.find(v=>v.path===key)
      Object.assign(file,{normal:hash(normal),search:hash(html),headings:ids.length,questions:(input.match(/<summary>/g)||[]).length})
      if(before)priorHtml.set(key,ids)
      else {
        const extra=additions.get(key)
        assert.deepEqual(ids.filter(id=>!extra.includes(id)),priorHtml.get(key))
        for(const id of extra)assert.ok(ids.includes(id),id)
        for(const m of input.matchAll(/\]\((\/zh-cn\/[^)]+)\)/g)){
          const [link,anchor]=m[1].split('#')
          assert.ok(catalog.some(c=>c.link===link),link)
          const other='docs'+link+'.md'
          if(anchor&&additions.has(other)&&additions.get(other).includes(anchor))
            assert.ok(readFileSync(other,'utf8').includes('{#'+anchor+'}'),m[1])
        }
      }
    }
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

  assert.equal(docs.size,prev.documents+(before?0:additional.length))
  const index=new MiniSearch(opts)
  for(const doc of docs.values())index.add(doc)
  const raw=JSON.stringify(index)
  if(before)assert.equal(hash(raw),prev.serial)
  const assets=new Map()
  const packed=packSearch(JSON.parse(raw))
  const meta=splitPostings(packed,part=>assets.set(part.fileName,part.source))
  let off=0,bytes=0
  const lengths=[]
  for(const part of meta.parts){
    const content=assets.get(part.fileName)
    const expected=JSON.stringify(packed.rows.slice(off,off+part.count))
    assert.ok(content===expected)
    assert.equal(part.fileName,'assets/search/'+hash(content).slice(0,32)+'.json')
    assert.equal(part.integrity,'sha256-'+createHash('sha256').update(content).digest('base64'))
    lengths.push(Buffer.byteLength(content))
    bytes+=lengths.at(-1)
    off+=part.count
  }
  assert.equal(off,packed.rows.length)
  assert.equal(assets.size,meta.parts.length)
  const segments={terms:off,bytes,smallest:Math.min(...lengths),largest:Math.max(...lengths),
    digest:hash(JSON.stringify(meta.parts))}
  const loader=makeLoader(globalThis,part=>{
    const text=assets.get(part.fileName)
    assert.equal('assets/search/'+hash(text).slice(0,32)+'.json',part.fileName)
    return JSON.parse(text)
  })
  const live=loader.loadJSON(JSON.stringify(meta),{...opts,searchOptions:{fuzzy:false,prefix:true,combineWith:'AND',
    boost:{title:4,text:2,titles:1}}})
  const lookup=async query=>(await live.search(query)).map(r=>r.id)
  const plan=read(ref('routes-search-cases'))
  const saved=read(ref('course-finder-20261226')).search
  const prior=read(ref('catalog-edition-20261227')).search.sections
  const shared=[],rows=[],titles=[],ranks=[],older=[],full=[],empty=[]
  try{
    for(const {title,link} of catalog){
      const hits=await lookup(title)
      assert.equal(hits[0]?.split('#')[0],prefix+link,title)
      titles.push(hits[0])
    }
    const checks=read(new URL(plan.baseline,import.meta.url)).checks
    for(const item of [...checks,...plan.targets]){
      const ids=await lookup(item.query)
      if(!ids.length)empty.push(item.query)
      full.push([item.query,ids.length,ids[0]])
    }
    assert.deepEqual(empty,saved.empty)
    for(const {query,target} of plan.targets){
      const ids=await lookup(query)
      assert.equal(ids.indexOf(target),0,query)
      ranks.push([query,target,0])
    }
    assert.equal(hash(JSON.stringify(ranks)),old.queries.ranks)
    for(const section of Object.values(prior)){
      for(const entry of section.observations) {
        const ids=await lookup(entry.query)
        if(entry.query.includes('每种语言等权')){
          const rank=ids.indexOf(entry.target)+1
          shared.push({query:entry.query,first:ids[0],rank,target:entry.target})
          assert.equal(rank,entry.rank)
        }
        older.push([entry.query,ids.length,ids[0]])
        assert.equal(ids[0],entry.first,entry.query)
      }
    }
    const more=additional.map(([query,target])=>({query,target:'/llm-from-zero/zh-cn/'+target}))
    for(const item of [...prev.rows,...more]) {
      const {query,target}=item
      const hits=await lookup(query)
      const rank=hits.findIndex(id=>target.includes('#')?id===target:id.split('#')[0]===target)+1
      rows.push({query,target,rank,hits:hits.length,first:hits[0]??null})
      console.log(query,rank,hits.length)
      if(item.rank)assert.equal(rank,1,query)
      if(!before)assert.equal(rank,1,query)
    }
  } finally {loader.clear()}
  const receipt={program:hash(readFileSync(self)),source:pin,prior:prev.serial,before,checked,
    pages:catalog.length,documents:docs.size,parts:meta.parts.length,serial:hash(raw),titles:titles.length,
    rows,shared,segments,queries:full.length,empty,targets:ranks.length,priorQueries:older.length,
    queryDigest:hash(JSON.stringify([full,older,titles]))}
  return {receipt,full,older,titles}
}

const a=await replay(true)
const b=await replay(false)
assert.deepEqual(a.titles,b.titles)
function difference(left,right) {
  assert.equal(left.length,right.length)
  const changes=[]
  for(const [i,[query,hits,first]] of left.entries()){
    const [q,n,f]=right[i]
    assert.equal(query,q)
    if(hits!==n||first!==f)changes.push({query,hits,now:n,first,nowFirst:f})
  }
  return changes
}
b.receipt.delta={queries:difference(a.full,b.full),sections:difference(a.older,b.older)}
for(const {receipt} of [a,b]){
  const dest=ref('paper-trace-20261228-'+(receipt.before?'before':'after'))
  if(!existsSync(dest))writeFileSync(dest,JSON.stringify(receipt,null,2)+'\n',{flag:'wx'})
  assert.deepEqual(read(dest),receipt)
  console.log(receipt.pages,receipt.documents,receipt.targets,receipt.priorQueries)
}
console.log('query changes',b.receipt.delta.queries.length,'section changes',b.receipt.delta.sections.length)
