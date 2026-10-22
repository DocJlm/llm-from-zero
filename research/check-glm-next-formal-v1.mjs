import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import {katex} from '@mdit/plugin-katex'
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs'
import {collectPages} from '../docs/.vitepress/content.mjs'
import {reuse} from '../docs/.vitepress/theme/utils/index-reuse.mjs'
const pages=collectPages(),byId=new Map(pages.map(p=>[p.id,p])),rows=[]
assert.equal(pages.length,295)
const md=new MarkdownIt({html:true}).use(katex,{throwOnError:true,trust:false,transformer:checkMathOutput})
for(const name of ['docs/zh-cn/models/glm51-glm52.md','docs/zh-cn/papers/bebop.md','docs/zh-cn/labs/bebop-rejection.md']){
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
  answers:(html.match(/<details>/g)||[]).length,formulas:(html.match(/class="katex"/g)||[]).length,components:(content.match(/<(?:RejectionSamplingLab |IndexReuseLab )/g)||[]).length,links:links.length})
}
assert.deepEqual(rows.map(r=>r.h2),[8,8,6]);assert.deepEqual(rows.map(r=>r.answers),[6,6,0]);assert.deepEqual(rows.map(r=>r.formulas),[0,4,0]);assert.deepEqual(rows.map(r=>r.components),[1,2,2])
for(const id of ['model-glm5','course-inference-speculative-decoding','course-rotary-long-context','course-logarithms-entropy-cross-entropy'])
 for(const newId of ['model-glm51-glm52','paper-bebop','lab-bebop-rejection'])assert.ok(byId.get(id).related.includes(newId))
const downloads=JSON.parse(fs.readFileSync('research/glm-next-formal-v1/downloads-v1.json'))
for(const d of downloads){const raw=fs.readFileSync('docs/public'+d.site);assert.equal(raw.length,d.bytes);assert.equal(crypto.createHash('sha256').update(raw).digest('hex'),d.sha256)}
const originals=JSON.parse(fs.readFileSync('research/glm-next-formal-v1/original-lab-lock.json'))
for(const d of originals)assert.equal(crypto.createHash('sha256').update(fs.readFileSync(d.path)).digest('hex'),d.sha256)
const reference=JSON.parse(fs.readFileSync('research/glm-next-formal-v1/indexcache-math-v1.json'));let scalarChecks=0
for(const item of reference.index_ui_reference){
 const actual=reuse(item.pattern)
 item.rows.forEach((r,i)=>{assert.equal(actual.rows[i].anchor,r.anchor);assert.deepEqual(actual.rows[i].indices,r.indices);for(const key of ['baseline','actual']){assert.ok(Math.abs(actual.rows[i][key]-r[key])<1e-12);scalarChecks++}})
}
const result={passed:true,content:288,navigation:7,types:Object.fromEntries(['course','model','paper','lab','resource','navigation'].map(k=>[k,pages.filter(p=>p.kind===k).length])),pages:rows,assets:downloads.length,original_lab_files_unchanged:originals.length,index_math_patterns:reference.index_ui_reference.length,index_scalar_checks:scalarChecks}
fs.writeFileSync('research/glm-next-formal-v1/static-v1.json',JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(result))
