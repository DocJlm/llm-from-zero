import fs from 'node:fs'
import crypto from 'node:crypto'
import { execFileSync } from 'node:child_process'
import assert from 'node:assert/strict'
import { parse, compileScript, compileTemplate } from '@vue/compiler-sfc'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import { katex } from '@mdit/plugin-katex'
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs'

const candidate='research/reading/multimodal-flow-course-candidate.md'
const component='docs/.vitepress/theme/components/FlowMatchingLab.vue'
const out=process.argv[2]??'research/flow-interactions-static-v2.json'
assert.ok(!fs.existsSync(out))
const identity=p=>{const b=fs.readFileSync(p);return {path:p,bytes:b.length,sha256:crypto.createHash('sha256').update(b).digest('hex')}}
const report={candidate:identity(candidate),component:identity(component),utils:identity('docs/.vitepress/theme/utils/flow.mjs'),
  scope:'six worked exercises, six Vue interaction modes; static compilation and math only, not browser or formal integration'}
function main(){
  const source=fs.readFileSync(candidate,'utf8'),{data,content}=matter(source)
  const parent='4aa677cb99a2319af4f329b249ced0cb3b99a0c9'
  const previous=execFileSync('git',['show',`${parent}:${candidate}`]).toString('utf8')
  const marker='## 1. 给当前数组配上此刻该走的方向'
  const oldBody=previous.slice(previous.indexOf(marker))
  const editorial=JSON.parse(fs.readFileSync('research/flow-interactions-editorial-correction-v1.json'))
  assert.equal(source.split(editorial.new).length-1,1)
  const currentBody=source.slice(source.indexOf(marker)).replace(/<FlowMatchingLab mode="[a-z]+" \/>\n\n/g,'').replace(editorial.new,editorial.old)
  assert.ok(currentBody.startsWith(oldBody),'previous sections1-8 changed beyond six widget insertions and documented sentence correction')
  const modes=['path','average','convert','coupling','solver','denominator']
  assert.deepEqual([...content.matchAll(/<FlowMatchingLab mode="([a-z]+)" \/>/g)].map(m=>m[1]),modes)
  assert.equal((content.match(/<details>/g)||[]).length,6)
  assert.equal((content.match(/<\/details>/g)||[]).length,6)
  assert.equal((content.match(/<summary>展开完整解答<\/summary>/g)||[]).length,6)
  const warnings=[],warn=console.warn
  let html,tokens,formulas
  try{
    console.warn=(...args)=>warnings.push(args.join(' '))
    const md=new MarkdownIt({html:true}).use(katex,{throwOnError:true,trust:false,transformer:checkMathOutput})
    html=md.render(content);tokens=md.parse(content,{})
    formulas=[...content.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
    for(const m of formulas)KaTeX.renderToString(m[1]??m[2],{throwOnError:true,strict:'error',trust:false,displayMode:m[1]!==undefined})
  }finally{console.warn=warn}
  assert.deepEqual(warnings,[])
  assert.equal((html.match(/class="katex"/g)||[]).length,formulas.length)
  const heading=n=>tokens.filter(t=>t.type==='heading_open'&&t.tag===`h${n}`).length
  assert.equal(heading(1),1);assert.equal(heading(2),9);assert.equal(heading(3),137)
  const parsed=parse(fs.readFileSync(component,'utf8'));assert.deepEqual(parsed.errors,[])
  const script=compileScript(parsed.descriptor,{id:'flow-lab'})
  const template=compileTemplate({source:parsed.descriptor.template.content,filename:component,id:'flow-lab',compilerOptions:{bindingMetadata:script.bindings}})
  assert.deepEqual(template.errors,[])
  const index=fs.readFileSync('docs/.vitepress/theme/index.js','utf8')
  assert.ok(index.includes("app.component('FlowMatchingLab', FlowMatchingLab)"))
  const catalog=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/catalog.json'))
  assert.equal(catalog.filter(x=>x.kind!=='navigation').length,239);assert.equal(catalog.filter(x=>x.kind==='navigation').length,7)
  assert.equal(data.sources.length,15);assert.ok(!fs.existsSync('docs/zh-cn/course/16-multimodal/flow-matching.md'))
  const local=[...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(m=>m[1])
  for(const p of local)assert.ok(fs.existsSync('docs'+p+'.md'))
  Object.assign(report,{passed:true,parent,sections18_preserved_except_widget_insertions_and_documented_sentence_fix:true,editorial_correction:identity('research/flow-interactions-editorial-correction-v1.json'),sections18_bytes:Buffer.byteLength(oldBody),
    interaction_modes:modes,worked_exercises:6,main_sections:8,main_subsections:131,math:formulas.length,
    display_math:formulas.filter(m=>m[1]!==undefined).length,tables:tokens.filter(t=>t.type==='table_open').length,sources:15,
    vue_errors:[],warnings,formal_page_absent:true,site_content_pages:239,site_navigation_pages:7})
}
try{main()}catch(error){report.passed=false;report.error=String(error.stack);process.exitCode=1}
fs.writeFileSync(out,JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report))
