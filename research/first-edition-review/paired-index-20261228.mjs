// Use the same catalog-order renderer and split index as paper-layout-20261228.
// This check needs the working markdown, not the downloadable experiment bundles.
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
const catalogFile='docs/.vitepress/theme/data/catalog.json'
const pin='a86841ee7f820f976c51dfed8dc48578202b291c'
const prefix='course/15-applications/'
const extra=[
  ['两张表差 10 题',prefix+'retrieval-answer-evaluation#paired-hits'],
  ['第一名还是上次的',prefix+'retrieval-answer-evaluation#fresh-index'],
  ['两种切法怎样分开记',prefix+'traceable-index#chunk-comparison'],
  ['78 层 为什么会走', 'models/glm53#loop-banks'],
  ['位置为什么在分母里出现两次','models/glm53#loop-softmax'],
  ['少选了三个位置','models/hunyuan-hy4#flash-budget'],
  ['词组表也只占四位吗','models/hunyuan-hy4#flash-tables'],
  ['Glimmer 四位权重','models/meta-muse#glimmer-storage']
]
const git=(...args)=>execFileSync('git',args,{encoding:'utf8',maxBuffer:8000000})
const fileMap=new Map(git('ls-tree','-r','-z',pin,'--',catalogFile,'docs/zh-cn').split('\0').filter(Boolean)
  .map(x=>{const [left,file]=x.split('\t');return [file,left.split(' ')[2]]}))
function checkedText(file) {
  const bytes=readFileSync(file)
  assert.equal(createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex'),fileMap.get(file),file)
  return bytes.toString('utf8')
}
async function run() {
  const catalog=JSON.parse(checkedText(catalogFile))
  const root=resolve('docs')
  const md=await createMarkdownRenderer(root,config.markdown,config.base)
  const fields=['title','titles','text']
  const opts={fields,storeFields:['title','titles'],tokenize:tokenizeSearch}
  const docs=new Map()
  const clean=v=>v.replace(/<[^>]*>/g,'')
  const prefix=config.base.replace(/\/$/,'')
  for(const row of catalog) {
    const relativePath='zh-cn/'+row.slug+'.md'
    const path=join(root,relativePath)
    const input=checkedText('docs/'+relativePath)
    assert.ok(!input.includes('<!--@include:'))
    const html=await renderForSearch(input,{relativePath,path,cleanUrls:true},md)
    assert.ok(!html.includes('katex-error'),relativePath)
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

  const index=new MiniSearch(opts)
  for(const doc of docs.values())index.add(doc)
  const raw=JSON.stringify(index)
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
  const prev=read(ref('paper-layout-20261228-after'))
  const prior=read(ref('catalog-edition-20261227')).search.sections
  const targets=plan.targets.concat(prev.rows)
  const titles=[], general=[], empty=[], errors=[], older=[], fresh=[]
  try {
    for(const {title,link} of catalog){
      const ids=await lookup(title)
      if(ids[0]?.split('#')[0]!==prefix+link)errors.push([title,ids[0]??null])
      titles.push(ids[0])
    }
    for(const {query} of [...read(new URL(plan.baseline,import.meta.url)).checks,...plan.targets]){
      const ids=await lookup(query)
      if(!ids.length)empty.push(query)
      general.push([query,ids.length,ids[0]])
    }
    assert.deepEqual(empty,prev.empty)
    for(const {query,target} of targets){
      const ids=await lookup(query)
      const rank=ids.findIndex(id=>target.includes('#')?id===target:id.split('#')[0]===target)+1
      if(rank!==1)errors.push([query,target,rank,ids[0]])
    }
    for(const section of Object.values(prior))for(const entry of section.observations){
      const ids=await lookup(entry.query)
      older.push([entry.query,ids.length,ids[0]])
      if(ids[0]!==entry.first || (entry.target && ids.indexOf(entry.target)+1!==entry.rank))
        errors.push([entry.query,entry.first,ids[0]])
    }
    for(const [query,key] of extra){
      const target=prefix+'/zh-cn/'+key
      const ids=await lookup(query)
      fresh.push({query,target,hits:ids.length,first:ids[0]??null,rank:ids.indexOf(target)+1})
    }
  } finally {loader.clear()}
  console.log(JSON.stringify({pages:catalog.length,sections:docs.size,errors,newRanks:fresh.map(x=>[x.query,x.rank,x.hits,x.first])}))
  assert.equal(errors.length,0)
  assert.ok(fresh.every(x=>x.rank===1))
  const receipt={pin,program:hash(readFileSync(self)),catalog:hash(readFileSync(catalogFile)),pages:catalog.length,
    sections:docs.size,serial:hash(raw),parts:meta.parts.length,segments,titles:titles.length,
    planned:plan.targets.length,earlier:prev.rows.length,firstResults:older.length,queries:general.length,empty,
    digest:hash(JSON.stringify([general,older,titles])),fresh,uploaded:false}
  const file=ref('paired-index-20261228')
  if(existsSync(file))assert.deepEqual(read(file),receipt)
  else writeFileSync(file,JSON.stringify(receipt,null,2)+'\n',{flag:'wx'})
}
await run()
