import fs from 'node:fs'
import path from 'node:path'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import {katex} from '@mdit/plugin-katex'
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs'
import {collectPages} from '../docs/.vitepress/content.mjs'
const output='research/tinystories-formal-v1/static-v1.json'
assert.ok(!fs.existsSync(output))
const pages=collectPages(),byId=new Map(pages.map(p=>[p.id,p]))
assert.equal(pages.length,276);assert.equal(byId.size,276)
const md=new MarkdownIt({html:true}).use(katex,{throwOnError:true,trust:false,transformer:checkMathOutput})
const names=['docs/zh-cn/models/tinystories.md','docs/zh-cn/papers/tinystories.md','docs/zh-cn/labs/tinystories-audit.md']
const rows=[]
for(const name of names){
  const raw=fs.readFileSync(name),{data,content}=matter(raw.toString('utf8')),tokens=md.parse(content,{}),html=md.render(content)
  for(const item of data.prerequisites)assert.equal(byId.get(item.id)?.link,item.link)
  for(const id of data.related)assert.ok(byId.has(id),id)
  assert.ok(fs.existsSync(data.code))
  const links=[]
  const walk=list=>{for(const t of list){if(t.type==='link_open')links.push(t.attrGet('href'));if(t.children)walk(t.children)}}
  walk(tokens)
  for(const link of links){
    if(link.startsWith('/labs/'))assert.ok(fs.existsSync('docs/public'+link),link)
    else if(link.startsWith('/zh-cn/'))assert.ok(pages.some(p=>p.link===link),link)
    else if(!/^(https?:|#)/.test(link))assert.ok(fs.existsSync(path.resolve(path.dirname(name),link.split('#')[0])),link)
  }
  rows.push({path:name,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex'),h2:tokens.filter(t=>t.type==='heading_open'&&t.tag==='h2').length,
    answers:(html.match(/<details>/g)||[]).length,formulas:(html.match(/class="katex"/g)||[]).length,components:(content.match(/<TinyStoriesLab /g)||[]).length,
    local_links:links.filter(l=>l.startsWith('/')).length,download_links:links.filter(l=>l.startsWith('/labs/')).length})
}
assert.deepEqual(rows.map(r=>r.h2),[7,8,7]);assert.deepEqual(rows.map(r=>r.answers),[6,6,0]);assert.deepEqual(rows.map(r=>r.formulas),[2,3,0]);assert.deepEqual(rows.map(r=>r.components),[1,2,0])
const assets=JSON.parse(fs.readFileSync('research/tinystories-formal-v1/downloads-v2.json'))
for(const asset of assets){const b=fs.readFileSync('docs/public'+asset.site);assert.equal(b.length,asset.bytes);assert.equal(crypto.createHash('sha256').update(b).digest('hex'),asset.sha256)}
for(const id of ['model-tinystories','paper-tinystories','lab-tinystories-audit'])assert.ok(byId.get('course-small-language-model-project').related.includes(id))
assert.ok(byId.get('model-pythia').related.includes('model-tinystories'));assert.ok(byId.get('lab-small-language-model-project').related.includes('lab-tinystories-audit'))
const result={passed:true,catalog:276,formal_content:269,navigation:7,pages:rows,assets:assets.length,scope:'formal Markdown, exact download bytes, catalog identities and backlinks; build/browser checks separate'}
fs.writeFileSync(output,JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(result))
