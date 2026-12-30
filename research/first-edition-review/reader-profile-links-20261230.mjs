import {readFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {createMarkdownRenderer} from 'vitepress'
import config from '../../docs/.vitepress/config.mjs'
import {collectPages} from '../../docs/.vitepress/content.mjs'
import {execFileSync} from 'node:child_process'
import matter from 'gray-matter'
import assert from 'node:assert/strict'

const pin='d8cf8f225d65953db81fe4e80d548f2c21a3d820'
const git=(...args)=>execFileSync('git',args,{maxBuffer:30*1024*1024,encoding:'utf8'})
const files=new Set(git('ls-tree','-rtz','--name-only',pin).split('\0'))
const pages=collectPages()
let directories
const target='docs/.vitepress/theme/data/catalog.json'
for(const page of pages) if(page.code){
  assert.ok(page.code.startsWith('labs/') && files.has(page.code),page.code)
  const kind=gitKind(page.code)
  page.codeLink='https://github.com/DocJlm/llm-from-zero/'+kind+'/main/'+page.code.split('/').map(encodeURIComponent).join('/')
}
function gitKind(name){
  if(!directories){
    directories=new Set()
    for(const path of files) if(path.startsWith('labs/')) directories.add(path.slice(0,path.lastIndexOf('/')))
  }
  return directories.has(name)?'tree':'blob'
}
assert.equal(pages.length,560)
const catalog=git('show',pin+':'+target)
assert.equal(readFileSync(target,'utf8'),catalog)
const next=JSON.stringify(pages,null,2)+'\n'
if(next!==catalog){
  const old=JSON.parse(catalog)
  for(let i=0;i<pages.length;i++)assert.deepEqual(JSON.parse(JSON.stringify(pages[i])),old[i])
  throw Error('catalog serialization changed')
}
const md=await createMarkdownRenderer(resolve('docs'),config.markdown,config.base)
const html=new Map()
function body(name){
  assert.match(name,/^zh-cn\//)
  const relativePath=name+'.md'
  const path='docs/'+relativePath
  assert.ok(files.has(path),path)
  if(!html.has(name)){
    const raw=git('show',pin+':'+path)
    const text=md.render(matter(raw).content,{path:resolve(path),relativePath,cleanUrls:true})
    assert.ok(!text.includes('katex-error'))
    html.set(name,text)
  }
  return html.get(name)
}
const details=[]
for(const [slug,ids] of [['course/12-training-systems/training-profiling',['260c1020baa5','0412ad72cdb7']],
                          ['labs/failure-evidence',['bac69d4ec693','4ca1c395241d']]]){
  const name='zh-cn/'+slug
  const doc=body(name)
  for(const id of ids)assert.ok(doc.includes(id))
  let local=0,anchors=0,repo=0,assets=0
  for(const [,tag,attrs] of doc.matchAll(/<(a|img)\b([^<>]*)>/g)){
    if(attrs.includes('header-anchor'))continue
    const dest=/\b(?:src|href)="([^"]+)"/.exec(attrs)?.[1]
    if(!dest)continue
    const u=new URL(dest,'https://test.invalid'+config.base+name)
    const path=decodeURIComponent(u.pathname)
    if(u.host==='github.com'&&path.startsWith('/DocJlm/llm-from-zero/')){
      const match=/^\/DocJlm\/llm-from-zero\/(?:tree|blob)\/main\/(.+)$/.exec(path)
      if(match){assert.ok(files.has(match[1]),path);repo++}
    }
    if(u.host!=='test.invalid')continue
    let link=path.replace(/^\/(llm-from-zero\/)?/,'').replace(/\.html$/,'')
    if(files.has('docs/public/'+link)){assets++;continue}
    if(link.endsWith('/'))link+='index'
    assert.ok(files.has('docs/'+link+'.md'),link)
    if(u.hash){
      assert.ok(body(link).includes('id="'+decodeURIComponent(u.hash.slice(1))+'"'),link+u.hash)
      anchors++
    }
    local++
  }
  details.push({slug,local,anchors,assets,repo})
}
console.log(JSON.stringify({pin,catalog:pages.length,details}))
