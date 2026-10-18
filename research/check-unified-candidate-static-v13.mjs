import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import { katex as plugin } from '@mdit/plugin-katex'
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs'
import { collectPages } from '../docs/.vitepress/content.mjs'

const file='research/reading/multimodal-unified-course-candidate.md',bytes=fs.readFileSync(file)
const {data,content}=matter(bytes.toString('utf8'))
assert.equal(data.id,'course-unified-multimodal');assert.equal(data.order,1617)
const warnings=[],oldWarn=console.warn;console.warn=(...args)=>warnings.push(args.join(' '))
const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput})
const html=md.render(content),tokens=md.parse(content,{})
const formulas=[...content.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
for(const m of formulas)KaTeX.renderToString(m[1]??m[2],{throwOnError:true,strict:'error',trust:false,displayMode:m[1]!==undefined})
console.warn=oldWarn;assert.deepEqual(warnings,[])
assert.equal((html.match(/class="katex"/g)??[]).length,formulas.length)
const heading=n=>tokens.filter(t=>t.type==='heading_open'&&t.tag===`h${n}`).length
assert.deepEqual([heading(1),heading(2),heading(3)],[1,8,110]);assert.equal(data.sources.length,44)
const pages=collectPages(),byId=new Map(pages.map(p=>[p.id,p]))
assert.equal(pages.length,249);assert.ok(!byId.has(data.id))
for(const p of data.prerequisites){assert.ok(byId.has(p.id));assert.equal(byId.get(p.id).link,p.link)}
for(const id of data.related)assert.ok(byId.has(id))
const links=[...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(m=>m[1])
for(const link of links)assert.ok(fs.existsSync('docs'+link+'.md'))
const out='research/unified-candidate-static-v13.json';assert.ok(!fs.existsSync(out))
const report={passed:true,scope:'1617 candidate sections1-8 only; not full chapter or site acceptance',candidate:{path:file,bytes:bytes.length,sha256:crypto.createHash('sha256').update(bytes).digest('hex')},sections:8,subsections:110,math:formulas.length,display_math:formulas.filter(m=>m[1]!==undefined).length,tables:tokens.filter(t=>t.type==='table_open').length,sources:44,links,warnings,formal_page:false,site_content_pages:242,site_navigation_pages:7}
fs.writeFileSync(out,JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report,null,2))
