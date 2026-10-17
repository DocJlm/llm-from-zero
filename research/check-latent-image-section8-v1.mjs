import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import { execFileSync } from 'node:child_process'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import { katex } from '@mdit/plugin-katex'
import { collectPages } from '../docs/.vitepress/content.mjs'
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs'

const file='research/reading/multimodal-latent-image-course-candidate.md'
const out=process.argv[2]??'research/latent-image-section8-static-v1.json'
assert.ok(!fs.existsSync(out))
const bytes=fs.readFileSync(file),{data,content}=matter(bytes.toString('utf8'))
assert.equal(data.id,'course-latent-image-generation');assert.equal(data.order,1613)
const warnings=[],old=console.warn;console.warn=(...args)=>warnings.push(args.join(' '))
const md=new MarkdownIt({html:true}).use(katex,{throwOnError:true,trust:false,transformer:checkMathOutput})
const html=md.render(content),tokens=md.parse(content,{})
const formulas=[...content.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
for(const m of formulas)KaTeX.renderToString(m[1]??m[2],{throwOnError:true,strict:'error',trust:false,displayMode:m[1]!==undefined})
console.warn=old
assert.deepEqual(warnings,[])
assert.equal((html.match(/class="katex"/g)||[]).length,formulas.length)
const heading=n=>tokens.filter(t=>t.type==='heading_open'&&t.tag===`h${n}`).length
assert.equal(heading(1),1);assert.equal(heading(2),9);assert.equal(heading(3),147)
const pages=collectPages(),ids=new Set(pages.map(p=>p.id))
assert.equal(pages.length,244);assert.ok(!ids.has(data.id))
for(const p of data.prerequisites){assert.ok(ids.has(p.id));assert.ok(fs.existsSync('docs'+p.link+'.md'))}
for(const id of data.related)assert.ok(ids.has(id),id)
const local=[...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(m=>m[1])
for(const link of local)assert.ok(fs.existsSync('docs'+link+'.md'))
assert.equal(data.sources.length,38)
assert.equal(data.code,'labs/109-latent-image-generation/README.md');assert.ok(fs.existsSync(data.code))
assert.equal((content.match(/<details>/g)||[]).length,6);assert.equal((content.match(/<summary>展开完整解答<\/summary>/g)||[]).length,6);assert.equal((content.match(/<\/details>/g)||[]).length,6)
const oldCandidate=execFileSync('git',['show','522d90b9147b9093572560d6b4b67c7b249f4e14:'+file],{encoding:'utf8'}).replace(/\r\n/g,'\n')
const firstSeven=bytes.toString('utf8').replace(/\r\n/g,'\n').split('## 1. ')[1].split('## 8. ')[0].trimEnd()
assert.equal(firstSeven,oldCandidate.split('## 1. ')[1].trimEnd())
const report={scope:'1613 candidate eight sections and six answers; no whole-chapter/browser acceptance',sections1_7_body_preserved:true,
 candidate:{path:file,bytes:bytes.length,sha256:crypto.createHash('sha256').update(bytes).digest('hex')},
 completed_sections:8,planned_sections:8,subsections:141,worked_exercises:6,
 math:formulas.length,display_math:formulas.filter(m=>m[1]!==undefined).length,
 tables:tokens.filter(t=>t.type==='table_open').length,sources:data.sources.length,
 prerequisites:data.prerequisites.length,related:data.related.length,local_links:local,warnings,
 formal_page_absent:true,site_content_pages:237,site_navigation_pages:7}
fs.writeFileSync(out,JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report))
