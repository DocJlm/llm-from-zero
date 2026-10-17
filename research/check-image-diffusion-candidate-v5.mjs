import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import { katex } from '@mdit/plugin-katex'
import { collectPages } from '../docs/.vitepress/content.mjs'
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs'

const file='research/reading/multimodal-image-diffusion-course-candidate.md'
const bytes=fs.readFileSync(file),{data,content}=matter(bytes.toString('utf8'))
assert.equal(data.id,'course-image-diffusion');assert.equal(data.order,1612)
const warnings=[],old=console.warn;console.warn=(...args)=>warnings.push(args.join(' '))
const md=new MarkdownIt({html:true}).use(katex,{throwOnError:true,trust:false,transformer:checkMathOutput})
const html=md.render(content),tokens=md.parse(content,{})
const formulas=[...content.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
// Enforce the established display delimiters so MarkdownIt actually renders the math.
assert.equal((content.match(/\\\[/g)||[]).length,0,'Use the established $$ display convention')
for(const m of formulas)KaTeX.renderToString(m[1]??m[2],{throwOnError:true,strict:'error',trust:false,displayMode:m[1]!==undefined})
console.warn=old
assert.deepEqual(warnings,[])
assert.equal((html.match(/class="katex"/g)||[]).length,formulas.length)
const heading=n=>tokens.filter(t=>t.type==='heading_open'&&t.tag===`h${n}`).length
assert.equal(heading(1),1);assert.equal(heading(2),7);assert.equal(heading(3),84)
const pages=collectPages(),ids=new Set(pages.map(p=>p.id))
assert.equal(pages.length,243);assert.ok(!ids.has(data.id));assert.equal(data.sources.length,26)
for(const item of data.prerequisites){assert.ok(ids.has(item.id));assert.ok(fs.existsSync('docs'+item.link+'.md'))}
for(const id of data.related)assert.ok(ids.has(id),id)
const local=[...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(m=>m[1])
for(const link of local)assert.ok(fs.existsSync('docs'+link+'.md'))
assert.ok(!fs.existsSync('docs/zh-cn/course/16-multimodal/image-diffusion.md'))
const report={scope:'Partial1612 candidate sections1-7 only, not complete chapter or browser acceptance',
 candidate:{path:file,bytes:bytes.length,sha256:crypto.createHash('sha256').update(bytes).digest('hex')},
 completed_candidate_sections:7,subsections:84,planned_total_sections:8,math:formulas.length,
 display_math:formulas.filter(m=>m[1]!==undefined).length,tables:tokens.filter(t=>t.type==='table_open').length,
 sources:26,prerequisites:data.prerequisites.length,related:data.related.length,local_links:local,warnings,
 formal_page_absent:true,site_content_pages:236,site_navigation_pages:7}
const out='research/image-diffusion-candidate-static-v5.json'
assert.ok(!fs.existsSync(out));fs.writeFileSync(out,JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report,null,2))
