import fs from 'node:fs'
import path from 'node:path'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import {katex} from '@mdit/plugin-katex'
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs'
import {collectPages} from '../docs/.vitepress/content.mjs'
const output='research/glm130b-formal-v1/static-v1.json';assert.ok(!fs.existsSync(output))
const pages=collectPages(),byId=new Map(pages.map(p=>[p.id,p]))
assert.equal(pages.length,280);assert.equal(byId.size,280)
const md=new MarkdownIt({html:true}).use(katex,{throwOnError:true,trust:false,transformer:checkMathOutput})
const rows=[]
for(const name of ['docs/zh-cn/papers/glm130b.md','docs/zh-cn/labs/glm130b-gradient-shrink.md']){
  const raw=fs.readFileSync(name),{data,content}=matter(raw.toString('utf8')),tokens=md.parse(content,{}),html=md.render(content)
  for(const item of data.prerequisites)assert.equal(byId.get(item.id)?.link,item.link)
  for(const id of data.related)assert.ok(byId.has(id),id)
  assert.ok(fs.existsSync(data.code));const links=[]
  const walk=list=>{for(const t of list){if(t.type==='link_open')links.push(t.attrGet('href'));if(t.children)walk(t.children)}};walk(tokens)
  for(const link of links){
    if(link.startsWith('/labs/'))assert.ok(fs.existsSync('docs/public'+link),link)
    else if(link.startsWith('/zh-cn/'))assert.ok(pages.some(p=>p.link===link),link)
    else if(!/^(https?:|#)/.test(link))assert.ok(fs.existsSync(path.resolve(path.dirname(name),link.split('#')[0])),link)
  }
  rows.push({path:name,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex'),h2:tokens.filter(t=>t.type==='heading_open'&&t.tag==='h2').length,
   answers:(html.match(/<details>/g)||[]).length,formulas:(html.match(/class="katex"/g)||[]).length,components:(content.match(/<GradientShrinkLab /g)||[]).length,
   local_links:links.filter(l=>l.startsWith('/')).length,download_links:links.filter(l=>l.startsWith('/labs/')).length})
}
assert.deepEqual(rows.map(r=>r.h2),[8,6]);assert.deepEqual(rows.map(r=>r.answers),[6,0]);assert.deepEqual(rows.map(r=>r.formulas),[4,0]);assert.deepEqual(rows.map(r=>r.components),[1,1])
const assets=JSON.parse(fs.readFileSync('research/glm130b-formal-v1/downloads-v1.json'))
for(const asset of assets){const b=fs.readFileSync('docs/public'+asset.site);assert.equal(b.length,asset.bytes);assert.equal(crypto.createHash('sha256').update(b).digest('hex'),asset.sha256)}
for(const course of ['course-torch-autograd','course-training-stability','course-optimizers-learning-rate','paper-glm'])for(const id of ['paper-glm130b','lab-glm130b-gradient-shrink'])assert.ok(byId.get(course).related.includes(id))
const result={passed:true,catalog:280,formal_content:273,navigation:7,pages:rows,assets:assets.length,scope:'Markdown, exact download bytes, catalog identities and backlinks; build/browser separate'}
fs.writeFileSync(output,JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(result))
