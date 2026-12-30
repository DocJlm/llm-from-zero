// Rebuild both versions of the full local search index without materializing any ZIP.
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync } from 'node:fs'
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
const baseline=read(ref('reader-integrated-20261230'))
const pin=baseline.build.private
const old=baseline.search
const git=(...args)=>execFileSync('git',['--no-replace-objects',...args],{encoding:'utf8',maxBuffer:20<<20})
const intermediate='5b671ded4ea662009b95fdf7a1bdbaff94edb99a'
const subject='24a7295db5e8106dc9367b08419c2e56ca6d3fd3'
const files=git('diff','--name-only',pin,subject,'--','docs/zh-cn').trim().split('\n')
const course='docs/zh-cn/course/05-text-language/perplexity.md'
assert.equal(files.length,6)
assert.ok(files.includes(course))
const additions=new Map(files.map(f=>[f,f===course?['last-batch-rank']:[]]))
const review={files:Object.fromEntries(files.map(f=>[f,{
    before:hash(git('show',pin+':'+f)),source:hash(git('show',subject+':'+f))}]))}
const extra=[
 ['把难样本放在最后，模型的名次会变吗？','course/05-text-language/perplexity#last-batch-rank'],
 ['难样本 权重','course/05-text-language/perplexity#last-batch-rank'],
 ['40,960 个编号','course/09-modern-architectures/scaling-laws#one-size-many-points'],
 ['82 行的旧清单','course/02-computer-python/python-install-environments#three-environment-records'],
 ['连接失效 按钮','labs/multimodal-evidence-assistant'],
 ['连接已失效 按钮','labs/multimodal-evidence-assistant'],
 ['browser-MIT.txt','resources/']
]
const anchors=html=>[...html.matchAll(/<h[1-6][^>]+\bid="([^"]+)"/g)].map(m=>m[1])
const priorHtml=new Map()
async function replay(before,middle=false) {
  const replacements=new Map(), checked=[]
  for(const [path,entry] of Object.entries(review.files)) {
    const stored=execFileSync('git',['--no-replace-objects','show',pin+':'+path],{encoding:'utf8'})
    const current=middle?git('show',intermediate+':'+path):readFileSync(path,'utf8')
    assert.equal(hash(stored),entry.before)
    if(middle&&path==='docs/zh-cn/labs/multimodal-evidence-assistant.md')assert.notEqual(hash(current),entry.source)
    else assert.equal(hash(current),entry.source)
    assert.notEqual(hash(current),entry.before)
    assert.equal(current.split("\n---\n")[0],stored.split("\n---\n")[0])
    replacements.set(resolve(path),before?stored:current)
    checked.push({path,before:hash(stored),after:hash(current)})
  }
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

  assert.equal(docs.size,old.semantic.sections+(before?0:1))
  const index=new MiniSearch(opts)
  for(const doc of docs.values())index.add(doc)
  const raw=JSON.stringify(index)
  if(before)assert.equal(hash(raw),old.semantic.serial.sha256)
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
  const titles=[],full=[],ranks=[],empty=[],carry=[],fresh=[]
  try{
    for(const {title,link} of catalog){
      const hits=await lookup(title)
      assert.equal(hits[0]?.split('#')[0],prefix+link,title)
      titles.push(hits[0])
    }
    const cases=JSON.parse(git('show',subject+':research/first-edition-review/'+plan.baseline))
    for(const {query} of [...cases.checks,...plan.targets]){
      const ids=await lookup(query)
      if(!ids.length)empty.push(query)
      full.push([query,ids.length,ids[0]])
    }
    assert.equal(full.length,old.queries.queries)
    assert.deepEqual(empty,old.queries.empty)
    for(const {query,target} of plan.targets){
      const ids=await lookup(query)
      assert.equal(ids.indexOf(target),0,query)
      ranks.push([query,target,0])
    }
    assert.equal(hash(JSON.stringify(ranks)),old.queries.ranks)
    async function queryResult(query,target){
      const ids=await lookup(query)
      const rank=ids.findIndex(id=>target.includes('#')?id===target:id.split('#')[0]===target)+1
      return {query,target,rank,hits:ids.length,first:ids[0]??null}
    }
    for(const entry of [...old.extra.seen,...old.extra.fresh]){
      const found=await queryResult(entry.query,entry.target)
      assert.ok(found.rank>0,found.query)
      if(before)assert.equal(found.rank,entry.rank,found.query)
      carry.push(found)
    }
    if(!before)for(const [q,url] of extra){
      const row=await queryResult(q,prefix+'/zh-cn/'+url)
      console.log(q,row.rank,row.hits,row.first)
      fresh.push(row)
    }
  }finally{loader.clear()}
  const summary={before,pages:catalog.length,files:checked,documents:docs.size,serial:hash(raw),
    parts:meta.parts.length,segments,empty,titleCount:titles.length,targets:ranks.length,
    first:carry.filter(e=>e.rank===1).length,older:carry.length,queries:full.length,
    queryDigest:hash(JSON.stringify([full,carry,titles])),fresh}
  console.log('checked',summary.before,summary.pages,summary.documents,summary.parts,summary.first)
  return {summary,titles,full,carry}
}

const a=await replay(true)
globalThis.gc?.()
const m=await replay(false,true)
assert.deepEqual(a.titles,m.titles)
globalThis.gc?.()
const b=await replay(false)
assert.deepEqual(a.titles,b.titles)
const changed=a.full.flatMap(([q,count,first],i)=>{
  const [query,n,id]=b.full[i]
  assert.equal(q,query)
  return n===count&&first===id?[]:[{query:q,hitsBefore:count,hitsAfter:n,firstBefore:first,firstAfter:id}]
})
const shifted=b.carry.filter((r,i)=>r.rank!==a.carry[i].rank)
assert.equal(m.summary.fresh.find(r=>r.query==='连接失效 按钮').hits,0)
assert.equal(b.summary.fresh.length,7)
assert.equal(b.summary.fresh.find(r=>r.query==='连接失效 按钮').rank,1)
assert.ok(b.summary.fresh.every(r=>r.rank===1),'check new queries')
assert.equal(changed.length,10)
assert.ok(changed.every(r=>r.hitsAfter>r.hitsBefore&&r.firstBefore===r.firstAfter))
assert.deepEqual(shifted,[])
const report={pin,subject,intermediate,trial:m.summary,source:hash(readFileSync(self)),before:a.summary,after:b.summary,changed,shifted,
  baseline:hash(readFileSync(ref('reader-integrated-20261230'))),ordinaryBuild:false,uploaded:false}
const out=ref('batch-perplexity-20261230-search')
if(process.argv[2]==='--record')writeFileSync(out,JSON.stringify(report,null,2)+'\n',{flag:'wx'})
assert.deepEqual(read(out),report)
console.log('changes',changed.length,'rank changes',shifted.length)
