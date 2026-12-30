import {readFileSync,existsSync} from 'node:fs'
import {resolve} from 'node:path'
import {createMarkdownRenderer} from 'vitepress'
import config from '../../docs/.vitepress/config.mjs'
import {execFileSync} from 'node:child_process'
import matter from 'gray-matter'
const md=await createMarkdownRenderer(resolve('docs'),config.markdown,config.base)
const articles=JSON.parse(readFileSync('docs/.vitepress/theme/data/catalog.json','utf8')).filter(x=>x.kind==='course'&&x.order>=1701&&x.order<=1710)
const render=new Map()
const missing=[]
const objects=new Set(execFileSync('git',['ls-tree','-r','--name-only','-z','HEAD','docs/public/labs'],{encoding:'utf8',maxBuffer:12*1024*1024}).split('\0'))
let images=0
let links=0,frags=0,zip=0,png=0,other=0
function body(rel) {
 if(!render.has(rel)){
   const doc=matter(readFileSync('docs/'+rel+'.md','utf8')).content
   const env={path:resolve('docs/'+rel+'.md'),relativePath:rel+'.md',cleanUrls:true}
   const html=md.render(doc,env)
   if(/katex-error/.test(html))throw Error(rel)
   render.set(rel,html)
 }
 return render.get(rel)
}
for(const row of articles) {
 const path='zh-cn/'+row.slug
 for(const [,url] of body(path).matchAll(/<img\b[^<>]*?\bsrc="([^"]+)"/g)){
   if(!url.startsWith('/'))continue
   const asset=decodeURIComponent(url).replace(/^\/(llm-from-zero\/)?/,'')
   if(!objects.has('docs/public/'+asset)&&!existsSync('docs/public/'+asset))missing.push([row.order,url])
   images++
 }
 for(const match of body(path).matchAll(/<a\b([^<>]*)>/g)){
  const attrs=match[1]
  if(attrs.includes('header-anchor')) continue
  const href=/\bhref="([^"]+)"/.exec(attrs)?.[1]
  if(!href||href.startsWith('http')||href.startsWith('mailto:')) continue
  const url=new URL(href,'https://book.test'+config.base+path)
  let name=decodeURIComponent(url.pathname).replace(/^\/(llm-from-zero\/)?/,'').replace(/\.html$/,'')
  if(name.endsWith('/'))name+='index'
  if(name.startsWith('labs/')&&name.endsWith('.png')){
    if(!objects.has('docs/public/'+name))missing.push([row.order,name])
    png++;continue
  }
  if(name.startsWith('labs/')&&/\.(wav|txt|csv)$/.test(name)){
    if(!objects.has('docs/public/'+name))missing.push([row.order,name]);other++;continue
  }
  if(name.endsWith('.zip')){
    if(!objects.has('docs/public/'+name))missing.push([row.order,name]);zip++;continue
  }
  if(!name.startsWith('zh-cn/') || !existsSync('docs/'+name+'.md')) {missing.push([row.order,href,name]);continue}
  links++
  if(url.hash) {
   frags++
   const id=decodeURIComponent(url.hash.slice(1))
   if(!body(name).includes('id="'+id+'"'))missing.push([row.order,name,id])
  }
 }
}
console.log(JSON.stringify({pages:articles.length,links,frags,zip,png,other,images,rendered:render.size,missing}))
if(articles.length!==10||missing.length||zip!==19)process.exitCode=1
