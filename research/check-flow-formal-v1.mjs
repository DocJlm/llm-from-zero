import fs from 'node:fs'
import crypto from 'node:crypto'
import { execFileSync } from 'node:child_process'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import { katex } from '@mdit/plugin-katex'
import { collectPages, buildSidebar } from '../docs/.vitepress/content.mjs'
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs'

const path='docs/zh-cn/course/16-multimodal/flow-matching.md'
const out='research/flow-formal-static-v1.json',parent='497e1564198260df21adeaf08d161a8ac0dfe2f1'
assert.ok(!fs.existsSync(out))
const identity=p=>{const b=fs.readFileSync(p);return {path:p,bytes:b.length,sha256:crypto.createHash('sha256').update(b).digest('hex')}}
const report={scope:'formal1615 integrated source/math/catalog/sidebar checks; whole-page runtime still separate',formal:identity(path),parent}
function main(){
  const bytes=fs.readFileSync(path),{data,content}=matter(bytes.toString('utf8'))
  const candidate=fs.readFileSync('research/reading/multimodal-flow-course-candidate.md','utf8')
  assert.equal(bytes.toString('utf8'),candidate.replace(/^> 制作状态：[^\r\n]*\r?\n\r?\n/m,''))
  assert.equal(data.id,'course-flow-matching');assert.equal(data.order,1615)
  assert.ok(!content.includes('> 制作状态：'))
  const warnings=[],warn=console.warn
  let html,tokens,formulas
  try{
    console.warn=(...args)=>warnings.push(args.join(' '))
    const md=new MarkdownIt({html:true}).use(katex,{throwOnError:true,trust:false,transformer:checkMathOutput})
    html=md.render(content);tokens=md.parse(content,{})
    formulas=[...content.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
    for(const m of formulas)KaTeX.renderToString(m[1]??m[2],{throwOnError:true,strict:'error',trust:false,displayMode:m[1]!==undefined})
  }finally{console.warn=warn}
  assert.deepEqual(warnings,[]);assert.equal((html.match(/class="katex"/g)||[]).length,781);assert.equal(formulas.length,781)
  assert.equal(formulas.filter(m=>m[1]!==undefined).length,99)
  const count=n=>tokens.filter(t=>t.type==='heading_open'&&t.tag===`h${n}`).length
  assert.equal(count(1),1);assert.equal(count(2),9);assert.equal(count(3),137)
  for(const tag of ['<details>','</details>','<summary>展开完整解答</summary>'])assert.equal(content.split(tag).length-1,6)
  const modes=[...content.matchAll(/<FlowMatchingLab mode="([a-z]+)" \/>/g)].map(m=>m[1])
  assert.deepEqual(modes,['path','average','convert','coupling','solver','denominator'])
  const pages=collectPages(),ids=new Set(pages.map(p=>p.id));assert.equal(pages.length,247)
  for(const p of data.prerequisites){assert.ok(ids.has(p.id));assert.ok(fs.existsSync('docs'+p.link+'.md'))}
  for(const id of data.related)assert.ok(ids.has(id))
  const local=[...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(m=>m[1])
  for(const p of local)assert.ok(fs.existsSync('docs'+p+'.md'))
  assert.equal(data.sources.length,15);assert.equal(data.code,'labs/111-flow-matching/README.md');assert.ok(fs.existsSync(data.code))
  const catalogPath='docs/.vitepress/theme/data/catalog.json'
  const old=JSON.parse(execFileSync('git',['show',`${parent}:${catalogPath}`]).toString('utf8'))
  const current=JSON.parse(fs.readFileSync(catalogPath)),before=Object.fromEntries(old.map(p=>[p.id,p])),after=Object.fromEntries(current.map(p=>[p.id,p]))
  assert.deepEqual(Object.keys(after).filter(id=>!before[id]),['course-flow-matching'])
  assert.deepEqual(Object.keys(before).filter(id=>!after[id]),[])
  assert.deepEqual(Object.keys(before).filter(id=>JSON.stringify(before[id])!==JSON.stringify(after[id])),['course-diffusion-transformer'])
  assert.deepEqual(after['course-diffusion-transformer'],{...before['course-diffusion-transformer'],related:['course-flow-matching',...before['course-diffusion-transformer'].related]})
  assert.equal(current.filter(p=>p.kind!=='navigation').length,240);assert.equal(current.filter(p=>p.kind==='navigation').length,7)
  const section=buildSidebar().flatMap(s=>s.items).find(g=>g.items.some(p=>p.link===data.prerequisites[0].link))
  const order=section.items.map(i=>i.link),i=order.indexOf('/zh-cn/course/16-multimodal/flow-matching')
  assert.equal(order[i-1],data.prerequisites[0].link)
  const uiPrevious=JSON.parse(fs.readFileSync('research/flow-interactions-static-v2.json'))
  assert.deepEqual(identity('docs/.vitepress/theme/components/FlowMatchingLab.vue'),uiPrevious.component)
  assert.deepEqual(identity('docs/.vitepress/theme/utils/flow.mjs'),uiPrevious.utils)
  Object.assign(report,{passed:true,component:uiPrevious.component,utils:uiPrevious.utils,catalog:identity(catalogPath),
    completed_sections:8,main_subsections:131,worked_exercises:6,subsections:137,math:781,display_math:99,
    tables:tokens.filter(t=>t.type==='table_open').length,sources:15,interaction_modes:modes,warnings,local_links:local,
    catalog_new_ids:['course-flow-matching'],catalog_updated_existing:['course-diffusion-transformer'],sidebar_order:order.slice(i-1,i+1),
    formal_page_absent:false,site_content_pages:240,site_navigation_pages:7})
}
try{main()}catch(error){report.passed=false;report.error=String(error.stack);process.exitCode=1}
fs.writeFileSync(out,JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report))
