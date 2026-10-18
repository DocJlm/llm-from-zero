import fs from 'node:fs'
import crypto from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { parse, compileScript, compileTemplate } from '@vue/compiler-sfc'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import { katex } from '@mdit/plugin-katex'
import { collectPages } from '../docs/.vitepress/content.mjs'
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs'

const file='research/reading/multimodal-dit-course-candidate.md'
const component='docs/.vitepress/theme/components/DiffusionTransformerLab.vue'
const out=process.argv[2]??'research/dit-interactions-static-v1.json'
assert.ok(!fs.existsSync(out))
const bytes=fs.readFileSync(file),{data,content}=matter(bytes.toString('utf8'))
const parent='ee5d7a41d1c7bfba4d37afec0615c10278c7825a'
const previous=execFileSync('git',['show',`${parent}:${file}`]).toString('utf8')
const modes=['patch','attention','modulation','gradient','budget','guidance']
assert.deepEqual([...content.matchAll(/<DiffusionTransformerLab mode="([a-z]+)" \/>/g)].map(m=>m[1]),modes)
const anchor='## 1. 同一份带噪潜数组'
assert.equal(bytes.toString('utf8').replace(/<DiffusionTransformerLab mode="[a-z]+" \/>\n\n/g,'').split(anchor)[1],previous.split(anchor)[1])
const warnings=[],warn=console.warn;console.warn=(...args)=>warnings.push(args.join(' '))
const md=new MarkdownIt({html:true}).use(katex,{throwOnError:true,trust:false,transformer:checkMathOutput})
const html=md.render(content),tokens=md.parse(content,{})
const formulas=[...content.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
for(const m of formulas)KaTeX.renderToString(m[1]??m[2],{throwOnError:true,strict:'error',trust:false,displayMode:m[1]!==undefined})
console.warn=warn;assert.deepEqual(warnings,[]);assert.equal((html.match(/class="katex"/g)||[]).length,formulas.length)
assert.equal(formulas.length,568);assert.equal(formulas.filter(m=>m[1]!==undefined).length,96)
assert.equal(tokens.filter(t=>t.type==='heading_open'&&t.tag==='h3').length,116)
assert.equal(data.sources.length,24);assert.equal((content.match(/<details>/g)||[]).length,6)
assert.equal(collectPages().length,245);assert.ok(!collectPages().some(p=>p.id===data.id))
const sfc=fs.readFileSync(component,'utf8'),parsed=parse(sfc);assert.deepEqual(parsed.errors,[])
const script=compileScript(parsed.descriptor,{id:'dit-lab'})
const template=compileTemplate({source:parsed.descriptor.template.content,filename:component,id:'dit-lab',compilerOptions:{bindingMetadata:script.bindings}})
assert.deepEqual(template.errors,[])
const identity=p=>{const b=fs.readFileSync(p);return {path:p,bytes:b.length,sha256:crypto.createHash('sha256').update(b).digest('hex')}}
const report={scope:'six authored Vue interactions and unchanged candidate prose; not browser or formal-page acceptance',parent,
 component:identity(component),candidate:identity(file),utils:identity('docs/.vitepress/theme/utils/dit.mjs'),data:identity('docs/.vitepress/theme/data/dit-examples.json'),
 interaction_modes:modes,vue_compilation_errors:[],previous_body_preserved_except_six_insertions:true,
 completed_sections:8,subsections:110,worked_exercises:6,math:formulas.length,display_math:96,tables:tokens.filter(t=>t.type==='table_open').length,sources:24,warnings,
 formal_page_absent:true,site_content_pages:238,site_navigation_pages:7}
fs.writeFileSync(out,JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report))
