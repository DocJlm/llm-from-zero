// Check exactly the reviewed files against their recorded pre-edit versions.
import {createHash} from 'node:crypto'
import {readFileSync,writeFileSync,existsSync} from 'node:fs'
import {execFileSync} from 'node:child_process'
import {resolve} from 'node:path'
import {fileURLToPath} from 'node:url'
import {createMarkdownRenderer} from 'vitepress'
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
const git=(pin,path)=>execFileSync('git',['--no-replace-objects','show',pin+':'+path])
const name=process.argv[2]
assert.ok(/^[a-z0-9-]+$/.test(name))
const {programs,terms}=read(name+'-probes.json')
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
    assert.equal(meta(source),meta(raw))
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
const result={program:hash(readFileSync(here)),queries:hash(readFileSync(file(name+'-probes.json'))),entries}
const target=file(name+'-render.json')
if(!existsSync(target))writeFileSync(target,JSON.stringify(result,null,2)+'\n',{flag:'wx'})
assert.deepEqual(read(name+'-render.json'),result)
console.log('pages',tasks.size,'additional sections',terms.length,'questions',Object.values(entries).reduce((a,r)=>a+r.questions,0))
