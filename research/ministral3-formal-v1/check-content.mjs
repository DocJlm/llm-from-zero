import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import katex from 'katex'
import {collectPages} from '../../docs/.vitepress/content.mjs'
const D='research/ministral3-formal-v1/',start=JSON.parse(fs.readFileSync(D+'start.json')),all=collectPages(),known=new Map(all.map(p=>[p.id,p]))
assert.equal(all.length,423);assert.equal(all.filter(p=>p.kind!=='navigation').length,416)
assert.equal(new Set(all.map(p=>p.id)).size,423)
let formulas=0,links=0,answers=0;const pages=[]
for(const slug of start.slugs){
 const file='docs/zh-cn/'+slug+'.md',raw=fs.readFileSync(file),{data,content}=matter(raw.toString('utf8'))
 assert.equal((content.match(/<details class="check-question">/g)||[]).length,6);answers+=6
 for(const id of [...data.related,...data.prerequisites.map(x=>x.id)])assert(known.has(id),id)
 for(const p of data.prerequisites){assert.equal(p.title,known.get(p.id).title);assert.equal(p.link,known.get(p.id).link)}
 assert(!/\uFFFD|TODO|未在本机|候选稿|私有备份/.test(content))
 for(const m of content.matchAll(/\$\$([\s\S]*?)\$\$/g)){katex.renderToString(m[1],{throwOnError:true,strict:'error'});formulas++}
 for(const m of content.matchAll(/\]\(([^)]+)\)/g)){
  const href=m[1];if(/^(https?:|#)/.test(href))continue
  const [url,anchor]=href.split('#'),target=url.startsWith('/zh-cn/')?'docs'+url+'.md':'docs/public'+url
  assert(fs.existsSync(target),href);if(anchor)assert(fs.readFileSync(target,'utf8').includes(`id="${anchor}"`),href);links++
 }
 pages.push({file,id:data.id,sections:(content.match(/^## /gm)||[]).length,answers:6,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex')})
}
const old=JSON.parse(fs.readFileSync(D+'before/docs/.vitepress/theme/data/catalog.json'))
const catalog=new Map(JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/catalog.json')).map(x=>[x.id,x]))
for(const p of old)assert.deepEqual(catalog.get(p.id),p,'old catalog '+p.id)
for(const rel of start.append_only)assert(fs.readFileSync(rel).subarray(0,fs.readFileSync(D+'before/'+rel).length).equals(fs.readFileSync(D+'before/'+rel)))
assert(fs.readFileSync('docs/.vitepress/theme/index.js').equals(fs.readFileSync(D+'before/docs/.vitepress/theme/index.js')))
for(const [slug,component] of [['papers/ministral3','MinistralLayerLab'],['models/mistral-small-models','MinistralCascadeLab']]){
 const text=fs.readFileSync('docs/zh-cn/'+slug+'.md','utf8');assert(text.includes('import '+component+' from'));assert(text.includes('<'+component+' />'))
}
const kinds={};for(const p of all)kinds[p.kind]=(kinds[p.kind]??0)+1
const result={passed:true,pages,sections:pages.reduce((s,p)=>s+p.sections,0),answers,strict_formulas:formulas,local_links:links,old_catalog_entries:old.length,kinds,markdown_files:423,formal_content:416,global_theme_index_preserved:true,new_reading_credit:0}
const output=process.argv[2]||'content-check.json';assert(/^content-check(?:-v\d+)?\.json$/.test(output))
fs.writeFileSync(D+output,JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(result))
