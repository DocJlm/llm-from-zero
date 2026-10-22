import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import {katex} from '@mdit/plugin-katex'
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs'
import {collectPages} from '../docs/.vitepress/content.mjs'
const pages=collectPages(),byId=new Map(pages.map(p=>[p.id,p])),rows=[]
assert.equal(pages.length,289)
const md=new MarkdownIt({html:true}).use(katex,{throwOnError:true,trust:false,transformer:checkMathOutput})
for(const name of ['docs/zh-cn/models/glmv.md','docs/zh-cn/papers/glmv.md','docs/zh-cn/labs/glmv-curriculum-sampling.md']){
 const raw=fs.readFileSync(name),{data,content}=matter(raw.toString()),tokens=md.parse(content,{}),html=md.render(content),links=[]
 assert.ok(!content.includes('制作状态'));assert.ok(!content.includes('candidate.md'))
 const walk=list=>{for(const t of list){if(t.type==='link_open')links.push(t.attrGet('href'));if(t.children)walk(t.children)}};walk(tokens)
 for(const link of links){if(link.startsWith('/labs/'))assert.ok(fs.existsSync('docs/public'+link),link)
  else if(link.startsWith('/zh-cn/'))assert.ok(pages.some(p=>p.link===link),link)
  else assert.match(link,/^https?:/,link)}
 for(const p of data.prerequisites)assert.equal(byId.get(p.id).link,p.link)
 for(const id of data.related)assert.ok(byId.has(id),id)
 if(data.code)assert.ok(fs.existsSync(data.code))
 rows.push({path:name,sha256:crypto.createHash('sha256').update(raw).digest('hex'),h2:tokens.filter(t=>t.type==='heading_open'&&t.tag==='h2').length,
  answers:(html.match(/<details>/g)||[]).length,formulas:(html.match(/class="katex"/g)||[]).length,components:(content.match(/<GlmvCurriculumLab /g)||[]).length,links:links.length})
}
assert.deepEqual(rows.map(r=>r.h2),[8,8,6]);assert.deepEqual(rows.map(r=>r.answers),[6,6,0]);assert.deepEqual(rows.map(r=>r.formulas),[0,4,0]);assert.deepEqual(rows.map(r=>r.components),[0,1,1])
for(const id of ['model-glm45','paper-glm45','course-group-relative-policy-optimization','course-visual-evidence-evaluation'])
 for(const newId of ['model-glmv','paper-glmv','lab-glmv-curriculum-sampling'])assert.ok(byId.get(id).related.includes(newId))
const downloads=JSON.parse(fs.readFileSync('research/glmv-formal-v1/downloads-v1.json'))
for(const d of downloads){const raw=fs.readFileSync('docs/public'+d.site);assert.equal(raw.length,d.bytes);assert.equal(crypto.createHash('sha256').update(raw).digest('hex'),d.sha256)}
const originals=JSON.parse(fs.readFileSync('research/glmv-formal-v1/lab-before.json'))
for(const d of originals)assert.equal(crypto.createHash('sha256').update(fs.readFileSync(d.path)).digest('hex'),d.sha256)
const result={passed:true,content:282,navigation:7,types:Object.fromEntries(['course','model','paper','lab','resource','navigation'].map(k=>[k,pages.filter(p=>p.kind===k).length])),pages:rows,assets:downloads.length,original_lab_files_unchanged:originals.length}
fs.writeFileSync('research/glmv-formal-v1/static-v1.json',JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(result))
