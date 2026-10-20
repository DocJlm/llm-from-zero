import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import {katex as plugin} from '@mdit/plugin-katex'
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs'
import {collectPages} from '../docs/.vitepress/content.mjs'
const file='research/reading/failure-evidence-course-candidate.md',output='research/failure-evidence-candidate-static-v2.json'
assert.ok(!fs.existsSync(output))
const raw=fs.readFileSync(file),{data,content}=matter(raw.toString('utf8'))
const warnings=[],warn=console.warn;console.warn=(...x)=>warnings.push(x.join(' '))
const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput})
const tokens=md.parse(content,{}),html=md.render(content)
const noFences=content.replace(/^~~~[^\n]*\n[\s\S]*?^~~~\s*$/gm,'')
const formulas=[...noFences.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
for(const m of formulas)KaTeX.renderToString(m[1]??m[2],{throwOnError:true,strict:'error',trust:false,displayMode:m[1]!==undefined})
assert.equal((html.match(/class="katex"/g)??[]).length,formulas.length)
const h=n=>tokens.filter(t=>t.type==='heading_open'&&t.tag==='h'+n).length
assert.deepEqual([h(1),h(2),h(3)],[1,8,34]);assert.equal((html.match(/<details>/g)??[]).length,6)
const pages=collectPages(),byId=new Map(pages.map(p=>[p.id,p]));assert.equal(pages.length,261);assert.ok(!byId.has(data.id))
for(const p of data.prerequisites)assert.equal(p.link,byId.get(p.id).link)
for(const id of data.related)assert.ok(byId.has(id))
for(const m of content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g))assert.ok(fs.existsSync('docs'+m[1]+'.md'))
assert.equal(data.order,1705);assert.equal(data.sources.length,4);assert.ok(fs.existsSync(data.code))
const report=JSON.parse(fs.readFileSync('labs/119-failure-evidence/results/reference-v1/execution/report.json'))
assert.equal(report.cases.length,5);assert.equal(report.observations_collected,false);assert.equal(report.model_executed,false)
assert.deepEqual(report.cases.map(x=>x.quadrant),['undetermined','equivalent_not_nonzero','nonzero_and_equivalent','nonzero_not_equivalent','nonzero_not_equivalent'])
assert.ok(report.cases.every(x=>x.zero_test.interval_level===0.95&&x.equivalence_test.interval_level===0.9))
console.warn=warn;assert.deepEqual(warnings,[])
const result={passed:true,scope:'candidate syntax, strict formulas and existing links; not peer review, universal statistical validity or formal-site acceptance',
  file,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex'),
  headings:[h(1),h(2),h(3)],math:formulas.length,display_math:formulas.filter(m=>m[1]!==undefined).length,
  answers:6,sources:data.sources.length,formal_content:254,navigation:7,warnings}
fs.writeFileSync(output,JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(result,null,2))
