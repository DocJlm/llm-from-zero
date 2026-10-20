import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import {katex as plugin} from '@mdit/plugin-katex'
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs'
import {collectPages} from '../docs/.vitepress/content.mjs'
const file='research/reading/controlled-comparisons-course-candidate.md'
const output='research/controlled-comparisons-candidate-static-v2.json'
assert.ok(!fs.existsSync(output))
const raw=fs.readFileSync(file),{data,content}=matter(raw.toString('utf8'))
const warnings=[],warn=console.warn;console.warn=(...x)=>warnings.push(x.join(' '))
const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput})
const tokens=md.parse(content,{}),html=md.render(content)
const without=content.replace(/^~~~[^\n]*\n[\s\S]*?^~~~\s*$/gm,'')
const formulas=[...without.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
for(const m of formulas)KaTeX.renderToString(m[1]??m[2],{throwOnError:true,strict:'error',trust:false,displayMode:m[1]!==undefined})
assert.equal((html.match(/class="katex"/g)??[]).length,formulas.length)
const h=n=>tokens.filter(t=>t.type==='heading_open'&&t.tag==='h'+n).length
assert.equal(h(1),1);assert.equal(h(2),8);assert.equal(h(3),33)
assert.equal((html.match(/<details>/g)??[]).length,6)
const pages=collectPages(),byId=new Map(pages.map(p=>[p.id,p]))
assert.equal(pages.length,259);assert.ok(!byId.has(data.id))
for(const p of data.prerequisites)assert.equal(p.link,byId.get(p.id).link)
for(const id of data.related)assert.ok(byId.has(id))
for(const m of content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g))assert.ok(fs.existsSync('docs'+m[1]+'.md'))
assert.ok(fs.existsSync(data.code));assert.equal(data.order,1704);assert.equal(data.sources.length,5)
const report=JSON.parse(fs.readFileSync('labs/118-controlled-comparisons/results/reference-v1/execution/report.json'))
assert.equal(report.question.contrasts.interaction_difference_of_differences,'1/8')
assert.equal(report.parent.contrasts.interaction_difference_of_differences,'1/12')
assert.equal(report.rng.shared_next_stream_equal,false);assert.equal(report.rng.separate_next_stream_equal,true)
const plan=JSON.parse(fs.readFileSync('labs/118-controlled-comparisons/study-design-v1.json'))
assert.equal(plan.status,'design_only_not_executed');assert.ok(plan.controls.every(x=>x.status==='not_executed'))
console.warn=warn;assert.deepEqual(warnings,[])
const r={passed:true,scope:'candidate syntax, strict formula rendering and existing links; not semantic peer review or formal-site validation',
file,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex'),headings:[h(1),h(2),h(3)],math:formulas.length,display_math:formulas.filter(m=>m[1]!==undefined).length,answers:6,sources:data.sources.length,formal_content:252,navigation:7,warnings}
fs.writeFileSync(output,JSON.stringify(r,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(r,null,2))
