import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import {katex as plugin} from '@mdit/plugin-katex'
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs'
import {collectPages} from '../docs/.vitepress/content.mjs'
const formal='docs/zh-cn/course/17-independent-research/linking-results-runs-and-resources.md',lab='docs/zh-cn/labs/research-records.md',candidate='research/reading/research-records-course-candidate.md',output='research/research-records-formal-static-v1.json'
assert.ok(!fs.existsSync(output))
const identity=path=>{const b=fs.readFileSync(path);return {path,bytes:b.length,sha256:crypto.createHash('sha256').update(b).digest('hex')}}
const current=fs.readFileSync(candidate,'utf8'),prior=fs.readFileSync('research/research-records-formal-v1/candidate-before.md','utf8')
const withoutStatus=s=>s.replace(/^制作状态：[^\r\n]*\r?\n\r?\n/m,'')
assert.equal(fs.readFileSync(formal,'utf8'),withoutStatus(current))
assert.equal(withoutStatus(current).replace('  - lab-research-records\n','').replace(/<ResearchRecordsLab mode="(?:resources|integrity)" \/>\n\n/g,''),withoutStatus(prior))
const pages=collectPages(),byId=new Map(pages.map(p=>[p.id,p]));assert.equal(pages.length,265)
const warnings=[],warn=console.warn;console.warn=(...x)=>warnings.push(x.join(' '))
const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput}),checked=[]
for(const path of [formal,lab]){
  const {data,content}=matter(fs.readFileSync(path,'utf8')),tokens=md.parse(content,{}),html=md.render(content)
  const noFences=content.replace(/^~~~[^\n]*\n[\s\S]*?^~~~\s*$/gm,'')
  const formulas=[...noFences.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
  for(const m of formulas)KaTeX.renderToString(m[1]??m[2],{throwOnError:true,strict:'error',trust:false,displayMode:m[1]!==undefined})
  assert.equal((html.match(/class="katex"/g)??[]).length,formulas.length)
  const h=n=>tokens.filter(t=>t.type==='heading_open'&&t.tag==='h'+n).length
  assert.ok(!content.includes('制作状态：'));assert.ok(fs.existsSync(data.code))
  for(const p of data.prerequisites)assert.equal(p.link,byId.get(p.id).link)
  for(const id of data.related)assert.ok(byId.has(id))
  for(const m of content.matchAll(/\]\((\/[^)#]+)(?:#[^)]*)?\)/g))assert.ok(fs.existsSync(m[1].startsWith('/zh-cn/')?'docs'+m[1]+'.md':'docs/public'+m[1]),m[1])
  const modes=[...content.matchAll(/<ResearchRecordsLab mode="([^"]+)" \/>/g)].map(m=>m[1])
  if(path===formal){assert.deepEqual([h(1),h(2),h(3)],[1,8,34]);assert.equal(formulas.length,35);assert.equal(data.order,1706);assert.deepEqual(modes,['resources','integrity']);assert.equal((html.match(/<details>/g)??[]).length,6)}
  else{assert.equal(h(2),7);assert.equal(data.order,134)}
  checked.push({...identity(path),headings:[h(1),h(2),h(3)],math:formulas.length,display_math:formulas.filter(m=>m[1]!==undefined).length,sources:data.sources.length,modes})
}
for(const id of ['course-learning-from-failed-experiments','course-training-plan-and-recovery','course-inference-benchmark'])assert.ok(byId.get(id).related.includes('course-linking-results-runs-and-resources'))
for(const a of JSON.parse(fs.readFileSync('research/research-records-formal-v1/downloads.json'))){assert.equal(identity('docs/public'+a.site).sha256,a.sha256);if(a.source)assert.equal(identity(a.source).sha256,a.sha256)}
console.warn=warn;assert.deepEqual(warnings,[])
const result={passed:true,scope:'formal1706/Lab120 syntax, 35 strict formulas, links and downloads; browser/build separate',checked,candidate:identity(candidate),body_unchanged_except_widgets_and_related:true,site_content:258,navigation:7,warnings}
fs.writeFileSync(output,JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(result,null,2))
