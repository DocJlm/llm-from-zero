// Render only the search input. Four dated source files differ from the tested reader site.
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
const baseline=read(ref('reader-lessons-20261228'))
const old=baseline.search
const pin=baseline.build.private
const changes=[
  [
    "docs/zh-cn/course/01-understanding-models/prompt-retrieval-finetuning.md",
    "### 查到了新版，模型怎么只看到了旧版？ {#handbook-budget}",
    "### 查到了新版却装不下，和漏掉 v2 有什么区别？ {#handbook-budget}"
  ],
  [
    "docs/zh-cn/course/04-neural-networks/autograd.md",
    "上面断开一条路径后，试着再用中心差分检查。先别急着改步长。把 $x$ 从 2 改成 2.01 时，第二项用 $2^2$，还是也要换成 $2.01^2$？",
    "上面断开一条路径后，试着再用中心差分检查。先别急着改步长。把 $x$ 从 2 改成 2.01 时，第二个平方项用 $2^2$，还是也要换成 $2.01^2$？"
  ],
  [
    "docs/zh-cn/papers/bge-m3.md",
    "假设只看 Dense 一行中的两列。阿拉伯语是 78.4，英语是 56.9。把两门课当成两张等重的成绩单，平均为 67.65。现在换个问题，从这两种语言的全部题里等概率抽一道，平均成绩大约是多少？",
    "假设只看 Dense 一行中的两列。阿拉伯语是 78.4，英语是 56.9。抛一枚公平的硬币，正面从阿拉伯语题库里随机抽一道，反面从英语题库里随机抽一道。两种语言各有一半机会，平均分估计为 $(78.4+56.9)/2=67.65$。如果先把两套题混在一起，再等概率抽一道，平均分还一样吗？\n\n[算词错率时也会碰到这个问题](./minimax-speech#weights)。那里每组有多少个参考词，决定了按词汇总时这组占多少。这里要数的是每种语言有多少道检索题。"
  ],
  [
    "docs/zh-cn/papers/minimax-speech.md",
    "再把丙组改成两份。A 还是 6 次，B 变成 6 次，两边都除以 220。为什么这次刚好追平？甲、乙两组给 B 攒下的优势共 4 次，每加一份丙组，B 就多错 2 次。若把同一份丙抄五次，统计权重变了，独立证据一条也没增加。",
    "再把丙组改成两份。A 还是 6 次，B 变成 6 次，两边都除以 220。为什么这次刚好追平？甲、乙两组给 B 攒下的优势共 4 次，每加一份丙组，B 就多错 2 次。若把同一份丙抄五次，统计权重变了，独立证据一条也没增加。\n\n换到[检索评测的两种抽题方法](./bge-m3#query-weights)，试着把这里的“参考词数”换成“题数”。两套题的平均分都不变，只因一套有 2896 题、另一套有 799 题，混在一起抽一道和先抛硬币选语言就会得到不同的平均分。"
  ]
]
async function replay(before) {
  const replacements=new Map(), checked=[]
  for(const [path,a,b] of changes) {
    const stored=execFileSync('git',['--no-replace-objects','show',pin+':'+path],{encoding:'utf8'})
    const current=readFileSync(path,'utf8')
    assert.equal(stored.split(a).length,2)
    assert.equal(stored.replace(a,b),current)
    checked.push({path,before:hash(stored),after:hash(current)})
    replacements.set(resolve(path),before?stored:current)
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
      const anchor=['handbook-budget','hold-one-branch','query-weights','weights'][checked.findIndex(v=>resolve(v.path)===path)]
      assert.ok(html.includes('id="'+anchor+'"'))
      if(!before&&relativePath.startsWith('zh-cn/papers/')){
        const wanted=anchor==='weights'?'bge-m3#query-weights':'minimax-speech#weights'
        assert.ok(html.includes(wanted+'"'),relativePath)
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

  assert.equal(docs.size,old.rebuilt.documents)
  const index=new MiniSearch(opts)
  for(const doc of docs.values())index.add(doc)
  const raw=JSON.stringify(index)
  if(before)assert.equal(hash(raw),old.equivalentContent.serial.sha256)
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
    for(const {query,target,rank:initial} of old.added.rows) {
      const hits=await lookup(query)
      const rank=hits.findIndex(id=>target.includes('#')?id===target:id.split('#')[0]===target)+1
      rows.push({query,rank,hits:hits.length,first:hits[0]??null})
      console.log(query,rank,hits.length)
      assert.equal(rank,before?initial:1,query)
    }
  } finally {loader.clear()}
  const receipt={program:hash(readFileSync(self)),source:pin,prior:baseline.source,before,checked,
    pages:catalog.length,documents:docs.size,parts:meta.parts.length,serial:hash(raw),titles:titles.length,
    rows,shared,segments,queries:full.length,empty,targets:ranks.length,priorFirst:older.length,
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
  const dest=ref('find-the-section-20261228-'+(receipt.before?'before':'after'))
  if(!existsSync(dest))writeFileSync(dest,JSON.stringify(receipt,null,2)+'\n',{flag:'wx'})
  assert.deepEqual(read(dest),receipt)
  console.log(receipt.pages,receipt.documents,receipt.targets,receipt.priorFirst)
}
console.log('query changes',b.receipt.delta.queries.length,'section changes',b.receipt.delta.sections.length)
