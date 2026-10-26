import fs from 'node:fs'
import path from 'node:path'
import assert from 'node:assert/strict'
import crypto from 'node:crypto'
import matter from 'gray-matter'
import katex from 'katex'
import { collectPages } from '../../docs/.vitepress/content.mjs'
const D='research/seed-vision-formal-v1/'
const slugs=['models/seed-vision','papers/seed-vl','papers/bagel']
const all=collectPages(),known=new Map(all.map(x=>[x.id,x]))
assert.equal(all.length,396);assert.equal(all.filter(x=>x.kind!=='navigation').length,389)
let formulas=0,links=0,answers=0;const pages=[]
for(const slug of slugs){
  const file='docs/zh-cn/'+slug+'.md',raw=fs.readFileSync(file),{data,content}=matter(raw.toString('utf8'))
  assert.equal((content.match(/<details class="check-question">/g)||[]).length,6);answers+=6
  for(const id of [...data.related,...data.prerequisites.map(x=>x.id)])assert(known.has(id),id)
  for(const p of data.prerequisites)assert.equal(p.title,known.get(p.id).title)
  assert(!/\uFFFD|TODO|未在本机|候选稿|私有备份/.test(content))
  const prose=content.replace(/```[\s\S]*?```/g,'')
  for(const m of [...prose.matchAll(/\$\$([\s\S]*?)\$\$/g),...prose.replace(/\$\$[\s\S]*?\$\$/g,'').matchAll(/\$([^$\n]+)\$/g)]){
    katex.renderToString(m[1],{throwOnError:true,strict:'error'});formulas++
  }
  for(const m of content.matchAll(/\]\(([^)]+)\)/g)){
    const href=m[1];if(/^(https?:|#)/.test(href))continue
    const [url,anchor]=href.split('#');const target=url.startsWith('/zh-cn/')?'docs'+url+'.md':'docs/public'+url
    assert(fs.existsSync(target),href)
    if(anchor)assert(fs.readFileSync(target,'utf8').includes(`id="${anchor}"`),href)
    links++
  }
  pages.push({file,id:data.id,sections:(content.match(/^## /gm)||[]).length,answers:6,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex')})
}
assert(fs.readFileSync('docs/zh-cn/papers/seed-vl.md','utf8').includes('<div id="vision-budget">\n\n<VisionBudgetLab />\n\n</div>'))
assert(fs.readFileSync('docs/zh-cn/papers/bagel.md','utf8').includes('<div id="bagel-mechanisms">\n\n<BagelMechanismLab />\n\n</div>'))
const kinds={};for(const p of all)kinds[p.kind]=(kinds[p.kind]??0)+1
const result={passed:true,pages,strict_formulas:formulas,local_links:links,answers,markdown_files:396,kinds,new_reading_credit:0}
fs.writeFileSync(D+(process.argv[2]??'content-check-v1.json'),JSON.stringify(result,null,2)+'\n',{flag:'wx'})
console.log(JSON.stringify(result,null,2))
