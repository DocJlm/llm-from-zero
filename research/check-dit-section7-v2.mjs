import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import { katex } from '@mdit/plugin-katex'
import { collectPages } from '../docs/.vitepress/content.mjs'
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs'

const path='research/reading/multimodal-dit-course-candidate.md',out='research/dit-section7-static-v2.json'
assert.ok(!fs.existsSync(out))
const bytes=fs.readFileSync(path),{data,content}=matter(bytes.toString('utf8'))
assert.equal(data.id,'course-diffusion-transformer');assert.equal(data.order,1614)
const warnings=[],old=console.warn;console.warn=(...args)=>warnings.push(args.join(' '))
const md=new MarkdownIt({html:true}).use(katex,{throwOnError:true,trust:false,transformer:checkMathOutput})
const html=md.render(content),tokens=md.parse(content,{})
const formulas=[...content.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
for(const m of formulas)KaTeX.renderToString(m[1]??m[2],{throwOnError:true,strict:'error',trust:false,displayMode:m[1]!==undefined})
console.warn=old
assert.deepEqual(warnings,[]);assert.equal((html.match(/class="katex"/g)||[]).length,formulas.length)
const heading=n=>tokens.filter(t=>t.type==='heading_open'&&t.tag===`h${n}`).length
assert.equal(heading(1),1);assert.equal(heading(2),7);assert.equal(heading(3),92)
const headings=[...content.matchAll(/^### (\d+)\.(\d+) /gm)]
for(const [sec,count] of [[1,12],[2,13],[3,12],[4,12],[5,14],[6,16],[7,13]]){
 const numbers=headings.filter(x=>Number(x[1])===sec).map(x=>Number(x[2]))
 assert.deepEqual(numbers,Array.from({length:count},(_,i)=>i+1))
}
const pages=collectPages(),ids=new Set(pages.map(p=>p.id))
assert.equal(pages.length,245);assert.ok(!ids.has(data.id))
for(const p of data.prerequisites){assert.ok(ids.has(p.id));assert.ok(fs.existsSync('docs'+p.link+'.md'))}
for(const id of data.related)assert.ok(ids.has(id),id)
const local=[...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(m=>m[1])
for(const link of local)assert.ok(fs.existsSync('docs'+link+'.md'))
assert.equal(data.sources.length,17);assert.ok(fs.existsSync(data.code))
const report={scope:'1614 candidate sections1-7 only; not complete chapter, full experiment design or browser acceptance',
 candidate:{path,bytes:bytes.length,sha256:crypto.createHash('sha256').update(bytes).digest('hex')},
 completed_sections:7,planned_sections:8,subsections:92,worked_exercises:0,
 math:formulas.length,display_math:formulas.filter(m=>m[1]!==undefined).length,
 tables:tokens.filter(t=>t.type==='table_open').length,sources:data.sources.length,
 local_links:local,warnings,formal_page_absent:true,site_content_pages:238,site_navigation_pages:7}
fs.writeFileSync(out,JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report))
