import fs from 'node:fs'
import {execFileSync} from 'node:child_process'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import { katex } from '@mdit/plugin-katex'
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs'

const path='research/reading/multimodal-flow-course-candidate.md'
const out='research/flow-candidate-static-v4-reviewed.json'
assert.ok(!fs.existsSync(out))
const bytes=fs.readFileSync(path),{data,content}=matter(bytes.toString('utf8'))
assert.equal(data.id,'course-flow-matching');assert.equal(data.order,1615)
const warnings=[],warn=console.warn;console.warn=(...a)=>warnings.push(a.join(' '))
const md=new MarkdownIt({html:true}).use(katex,{throwOnError:true,trust:false,transformer:checkMathOutput})
const html=md.render(content),tokens=md.parse(content,{})
const formulas=[...content.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
for(const m of formulas)KaTeX.renderToString(m[1]??m[2],{throwOnError:true,strict:'error',trust:false,displayMode:m[1]!==undefined})
console.warn=warn;assert.deepEqual(warnings,[])
assert.equal((html.match(/class="katex"/g)||[]).length,formulas.length)
const count=n=>tokens.filter(t=>t.type==='heading_open'&&t.tag===`h${n}`).length
assert.equal(count(1),1);assert.equal(count(2),8);assert.equal(count(3),131)
const pages=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/catalog.json'))
const ids=new Set(pages.map(p=>p.id));assert.equal(pages.filter(p=>p.kind!=='navigation').length,239)
for(const p of data.prerequisites){assert.ok(ids.has(p.id));assert.ok(fs.existsSync('docs'+p.link+'.md'))}
for(const id of data.related)assert.ok(ids.has(id))
const local=[...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(m=>m[1])
for(const p of local)assert.ok(fs.existsSync('docs'+p+'.md'))
assert.equal(data.sources.length,15);assert.ok(fs.existsSync(data.code))
assert.ok(!fs.existsSync('docs/zh-cn/course/16-multimodal/flow-matching.md'))
const identity=p=>{const b=fs.readFileSync(p);return {path:p,bytes:b.length,sha256:crypto.createHash('sha256').update(b).digest('hex')}}
const parent='18ea0165078e98c29b31b4645165ecbeaa21e50f'
const previous=execFileSync('git',['show',`${parent}:${path}`])
const marker=Buffer.from('## 1. 给当前数组配上此刻该走的方向')
assert.ok(previous.indexOf(marker)>=0);assert.ok(bytes.indexOf(marker)>=0)
const previousBody=previous.subarray(previous.indexOf(marker))
const currentBody=bytes.subarray(bytes.indexOf(marker))
assert.ok(currentBody.subarray(0,previousBody.length).equals(previousBody),'previous sections1-6 bytes changed')
const report={scope:'candidate sections1-8 only; no formal integration/build/browser review',candidate:identity(path),
 completed_sections:8,subsections:131,math:formulas.length,display_math:formulas.filter(m=>m[1]!==undefined).length,
 tables:tokens.filter(t=>t.type==='table_open').length,sources:15,local_links:local,warnings,
 sections16_preserved:true,baseline:parent,sections16_bytes:previousBody.length,formal_page_absent:true,site_content_pages:239,site_navigation_pages:7}
fs.writeFileSync(out,JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report))
