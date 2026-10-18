import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import { katex } from '@mdit/plugin-katex'
import { parse, compileScript, compileTemplate } from '@vue/compiler-sfc'
import { collectPages } from '../docs/.vitepress/content.mjs'
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs'

const path='docs/zh-cn/course/16-multimodal/diffusion-transformer.md'
const out='research/dit-formal-static-v1.json'
assert.ok(!fs.existsSync(out))
const bytes=fs.readFileSync(path),{data,content}=matter(bytes.toString('utf8'))
const candidate=fs.readFileSync('research/reading/multimodal-dit-course-candidate.md','utf8')
assert.equal(bytes.toString('utf8'),candidate.replace(/^> 制作状态：[^\r\n]*\r?\n\r?\n/m,''))
assert.equal(data.id,'course-diffusion-transformer');assert.equal(data.order,1614)
const warnings=[],warn=console.warn;console.warn=(...args)=>warnings.push(args.join(' '))
const md=new MarkdownIt({html:true}).use(katex,{throwOnError:true,trust:false,transformer:checkMathOutput})
const html=md.render(content),tokens=md.parse(content,{})
const formulas=[...content.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
assert.equal((content.match(/\\\[/g)||[]).length,0)
for(const m of formulas)KaTeX.renderToString(m[1]??m[2],{throwOnError:true,strict:'error',trust:false,displayMode:m[1]!==undefined})
console.warn=warn;assert.deepEqual(warnings,[])
assert.equal((html.match(/class="katex"/g)||[]).length,568);assert.equal(formulas.length,568)
assert.equal(formulas.filter(m=>m[1]!==undefined).length,96)
const count=n=>tokens.filter(t=>t.type==='heading_open'&&t.tag===`h${n}`).length
assert.equal(count(1),1);assert.equal(count(2),9);assert.equal(count(3),116)
for(const tag of ['<details>','</details>','<summary>展开完整解答</summary>'])assert.equal(content.split(tag).length-1,6)
const modes=[...content.matchAll(/<DiffusionTransformerLab mode="([a-z]+)" \/>/g)].map(m=>m[1])
assert.deepEqual(modes,['patch','attention','modulation','gradient','budget','guidance'])
const component='docs/.vitepress/theme/components/DiffusionTransformerLab.vue',sfc=fs.readFileSync(component,'utf8'),parsed=parse(sfc)
assert.deepEqual(parsed.errors,[])
const script=compileScript(parsed.descriptor,{id:'dit-formal'})
const compiled=compileTemplate({source:parsed.descriptor.template.content,filename:component,id:'dit-formal',compilerOptions:{bindingMetadata:script.bindings}})
assert.deepEqual(compiled.errors,[])
const pages=collectPages(),ids=new Set(pages.map(p=>p.id));assert.equal(pages.length,246);assert.ok(ids.has(data.id))
for(const p of data.prerequisites){assert.ok(ids.has(p.id));assert.ok(fs.existsSync('docs'+p.link+'.md'))}
for(const id of data.related)assert.ok(ids.has(id),id)
const local=[...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(m=>m[1]);for(const link of local)assert.ok(fs.existsSync('docs'+link+'.md'))
assert.equal(data.sources.length,24);assert.equal(data.code,'labs/110-diffusion-transformer/README.md');assert.ok(fs.existsSync(data.code))
const identity=p=>{const b=fs.readFileSync(p);return {path:p,bytes:b.length,sha256:crypto.createHash('sha256').update(b).digest('hex')}}
const report={scope:'formal1614 after full author reread; whole-page browser verification remains separate',formal:identity(path),
 component:identity(component),utils:identity('docs/.vitepress/theme/utils/dit.mjs'),interaction_modes:modes,
 completed_sections:8,main_subsections:110,worked_exercises:6,subsections:116,math:568,display_math:96,
 tables:tokens.filter(t=>t.type==='table_open').length,sources:24,local_links:local,warnings,
 formal_page_absent:false,site_content_pages:239,site_navigation_pages:7}
fs.writeFileSync(out,JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report))
