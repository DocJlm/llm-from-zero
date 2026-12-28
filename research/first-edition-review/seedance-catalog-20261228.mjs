// Check exactly the reviewed files against their recorded pre-edit versions.
import {createHash} from 'node:crypto'
import {readFileSync,writeFileSync,existsSync} from 'node:fs'
import {execFileSync} from 'node:child_process'
import {resolve} from 'node:path'
import {fileURLToPath} from 'node:url'
import {createMarkdownRenderer} from 'vitepress'
import { collectPages } from '../../docs/.vitepress/content.mjs'
import { statSync } from 'node:fs'
import data from '../../docs/.vitepress/theme/data/reader-catalog.data.js'
import config from '../../docs/.vitepress/config.mjs'
import {renderForSearch} from '../../docs/.vitepress/search-markdown.mjs'
import assert from 'node:assert/strict'

const here=fileURLToPath(import.meta.url)
const hash=bytes=>createHash('sha256').update(bytes).digest('hex')
const file=name=>new URL('./'+name,import.meta.url)
const read=name=>JSON.parse(readFileSync(file(name)))
const catalog=new Map(JSON.parse(readFileSync('docs/.vitepress/theme/data/catalog.json')).map(r=>[r.link,r]))
const md=await createMarkdownRenderer(resolve('docs'),config.markdown,config.base)
const headings=s=>[...s.matchAll(/<h[1-6][^>]+\bid="([^"]+)"/g)].map(m=>m[1])
const git=(pin,path)=>execFileSync('git',['--no-replace-objects','show',pin+':'+path],{maxBuffer:16*1024*1024})
const name=process.argv[2]
assert.ok(/^[a-z0-9-]+$/.test(name))
const {programs,terms}=read(name+'-probes.json')
const primary=read(name+'-probes.json').originals
const master='docs/.vitepress/theme/data/catalog.json'
const pin=read(programs[0]+'.json').author
const initial=JSON.parse(git(pin,master))
const beforeMap=new Map(initial.map(p=>[p.id,p]))
const pages=JSON.parse(JSON.stringify(collectPages()))
const article=slug=>'paper-'+slug
const update=[]
for(const p of pages){
  const prior=beforeMap.get(p.id)
  if(p.code){
    const kind=statSync(p.code).isDirectory()?'tree':'blob'
    p.codeLink='https://github.com/DocJlm/llm-from-zero/'+kind+'/main/'+p.code.split('/').map(encodeURIComponent).join('/')
  }
  const label=primary[p.slug.replace(/^papers\//,'')]
  if(label){
    assert.equal(p.originalTitle,label.title)
    assert.equal(p.originalUrl,label.url)
    assert.ok(p.sources.some(x=>x.url===label.url))
    if(p.originalUrl!==prior.originalUrl)update.push(p.slug)
    assert.deepEqual(p,{...prior,originalTitle:label.title,originalUrl:label.url})
  }else assert.deepEqual(p,prior)
}
assert.deepEqual(update,['papers/seedance','papers/seedance-audio-video'])
assert.deepEqual(pages.map(p=>p.id),initial.map(p=>p.id))
const bytes=JSON.stringify(pages,null,2)+'\n'
if(process.argv[3]==='--write'){
  assert.equal(readFileSync(master,'utf8'),JSON.stringify(initial,null,2)+'\n')
  writeFileSync(master,bytes)
}
assert.equal(readFileSync(master,'utf8'),bytes)
const compact=await data.load([resolve(master)])
for(const [slug,{title,url}] of Object.entries(primary)){
  const row=compact.find(x=>x.id===article(slug))
  assert.equal(row.originalUrl,url)
  assert.equal(row.originalTitle,title)
}
const entries={}
const tasks=new Map()
for(const [needle,slug] of terms) {
  const [paper,anchor]=slug.split('#')
  const key='docs/zh-cn/papers/'+paper+'.md'
  if(!tasks.has(key))tasks.set(key,[])
  tasks.get(key).push({needle,anchor})
}
for(const stem of programs){
  const row=read(stem+'.json')
  assert.equal(hash(readFileSync(file(stem+'.py'))),row.program)
  for(const [key,before] of Object.entries(row.pages)){
    assert.ok(!entries[key]&&tasks.has(key),key)
    const old=git(row.author,key),current=readFileSync(key)
    assert.equal(hash(old),before)
    assert.notEqual(hash(current),before)
    const raw=old.toString(),source=current.toString()
    const meta=s=>s.match(/^---\r?\n[\s\S]*?\r?\n---\r?\n/)[0]
    const label=primary[key.split('/').at(-1).slice(0,-3)]
    const oldInfo=primary['seedance-evaluation']
    assert.equal(meta(source),meta(raw).replace(oldInfo.title,label.title).replace(oldInfo.url,label.url))
    assert.equal(source.includes('\r\n'),raw.includes('\r\n'))
    assert.ok(!source.includes('\r\n') || !source.replaceAll('\r\n','').includes('\n'))
    const env={path:resolve(key),relativePath:key.slice(5),cleanUrls:true}
    const render=async text=>md.renderAsync(text,{...env})
    const prev=await render(raw),html=await render(source),search=await renderForSearch(source,{...env},md)
    const prior=headings(prev),ids=headings(html),extra=tasks.get(key).map(x=>x.anchor)
    assert.deepEqual(ids.filter(x=>!extra.includes(x)),prior,key)
    assert.equal(new Set(ids).size,ids.length)
    assert.deepEqual(headings(search),ids)
    for(const output of [html,search]){
      assert.ok(!output.includes('katex-error'),key)
      for(const {needle,anchor} of tasks.get(key)){
        assert.ok(ids.includes(anchor),key+' '+anchor)
        assert.ok(output.includes(needle),key+' '+needle)
      }
    }
    for(const match of source.matchAll(/\]\((\/zh-cn\/[^)]+)\)/g))
      assert.ok(catalog.has(match[1].split('#')[0]),match[1])
    const questions=(source.match(/<summary>/g)||[]).length
    assert.equal(questions,6,key)
    assert.equal((raw.match(/<summary>/g)||[]).length,questions)
    entries[key]={review:stem,author:row.author,before,after:hash(current),normal:hash(html),search:hash(search),extra,questions}
  }
}
assert.equal(tasks.size,Object.keys(entries).length)
const boat='zh-cn/labs/turning-boat.md'
const other=await md.renderAsync(readFileSync('docs/'+boat,'utf8'),{relativePath:boat,path:resolve('docs/'+boat),cleanUrls:true})
assert.ok(headings(other).includes('_6-静止的好看画面为什么不能过关'))
const result={index:{before:hash(git(pin,master)),after:hash(readFileSync(master)),updated:update,verified:pages.length},program:hash(readFileSync(here)),queries:hash(readFileSync(file(name+'-probes.json'))),entries}
const target=file(name+'-render.json')
if(!existsSync(target))writeFileSync(target,JSON.stringify(result,null,2)+'\n',{flag:'wx'})
assert.deepEqual(read(name+'-render.json'),result)
console.log('pages',tasks.size,'additional sections',terms.length,'questions',Object.values(entries).reduce((a,r)=>a+r.questions,0))
