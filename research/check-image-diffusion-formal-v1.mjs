import fs from 'node:fs'
import { parse, compileScript, compileTemplate } from '@vue/compiler-sfc'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import { katex } from '@mdit/plugin-katex'
import { collectPages } from '../docs/.vitepress/content.mjs'
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs'

const file='docs/zh-cn/course/16-multimodal/image-diffusion.md'
const bytes=fs.readFileSync(file),{data,content}=matter(bytes.toString('utf8'))
assert.equal(data.id,'course-image-diffusion');assert.equal(data.order,1612)
const candidate=fs.readFileSync('research/reading/multimodal-image-diffusion-course-candidate.md','utf8')
assert.equal(bytes.toString('utf8'),candidate.replace(/^> 制作状态：[^\r\n]*\r?\n\r?\n/m,''))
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
assert.equal(heading(1),1);assert.equal(heading(2),9);assert.equal(heading(3),115)
assert.equal((content.match(/<details>/g)||[]).length,6);assert.equal((content.match(/<\/details>/g)||[]).length,6)
assert.equal((content.match(/<summary>展开完整解答<\/summary>/g)||[]).length,6)
const modes=[...content.matchAll(/<ImageDiffusionLab mode="([^"]+)" \/>/g)].map(x=>x[1])
assert.deepEqual(modes,['forward','posterior','decoder','unet','sampler','evaluation','resources'])
const component='docs/.vitepress/theme/components/ImageDiffusionLab.vue', sfc=fs.readFileSync(component,'utf8'), parsed=parse(sfc)
assert.deepEqual(parsed.errors,[])
const script=compileScript(parsed.descriptor,{id:'diffusion-check'})
const compiled=compileTemplate({source:parsed.descriptor.template.content,filename:component,id:'diffusion-check',compilerOptions:{bindingMetadata:script.bindings}})
assert.deepEqual(compiled.errors,[])
const pages=collectPages(),ids=new Set(pages.map(p=>p.id))
assert.equal(pages.length,244);assert.ok(ids.has(data.id));assert.equal(data.sources.length,38)
for(const item of data.prerequisites){assert.ok(ids.has(item.id));assert.ok(fs.existsSync('docs'+item.link+'.md'))}
for(const id of data.related)assert.ok(ids.has(id),id)
const local=[...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(m=>m[1])
for(const link of local)assert.ok(fs.existsSync('docs'+link+'.md'))
assert.ok(fs.existsSync('docs/zh-cn/course/16-multimodal/image-diffusion.md'))
const report={scope:'1612 formal source after full author reread; seven interactions; full page browser acceptance separate',
 formal:{path:file,bytes:bytes.length,sha256:crypto.createHash('sha256').update(bytes).digest('hex')},
 component:{path:component,bytes:Buffer.byteLength(sfc),sha256:crypto.createHash('sha256').update(sfc).digest('hex')},interaction_modes:modes,
 completed_candidate_sections:8,main_subsections:109,worked_exercises:6,subsections:115,planned_total_sections:8,math:formulas.length,
 display_math:formulas.filter(m=>m[1]!==undefined).length,tables:tokens.filter(t=>t.type==='table_open').length,
 sources:38,prerequisites:data.prerequisites.length,related:data.related.length,local_links:local,warnings,
 formal_page_absent:false,site_content_pages:237,site_navigation_pages:7}
const out='research/image-diffusion-formal-static-v1.json'
assert.ok(!fs.existsSync(out));fs.writeFileSync(out,JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report,null,2))
