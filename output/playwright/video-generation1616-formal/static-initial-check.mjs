import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import { katex as plugin } from '@mdit/plugin-katex'
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs'
import { collectPages } from '../docs/.vitepress/content.mjs'

const identity = path => { const b=fs.readFileSync(path); return {path,bytes:b.length,sha256:crypto.createHash('sha256').update(b).digest('hex')} }
const formal='docs/zh-cn/course/16-multimodal/video-generation.md'
const candidate='research/reading/multimodal-video-generation-course-candidate.md'
const lab='docs/zh-cn/labs/video-generation.md'
assert.equal(fs.readFileSync(formal,'utf8'),fs.readFileSync(candidate,'utf8').replace(/^> 制作状态：[^\r\n]*\r?\n\r?\n/m,''))
const pages=collectPages(), byId=new Map(pages.map(p=>[p.id,p]))
assert.equal(pages.length,249)
const warnings=[],oldWarn=console.warn
console.warn=(...a)=>warnings.push(a.join(' '))
const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput})
const checks=[]
for(const file of [formal,lab]){
  const {data,content}=matter(fs.readFileSync(file,'utf8')), tokens=md.parse(content,{}),html=md.render(content)
  assert.ok(byId.has(data.id))
  assert.ok(!content.includes('> 制作状态：'))
  const stripped=content.replace(/^```[^\r\n]*\r?\n[\s\S]*?^```[ \t]*\r?$/gm,'')
  const formulas=[...stripped.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
  for(const m of formulas) KaTeX.renderToString(m[1]??m[2],{throwOnError:true,strict:'error',trust:false,displayMode:m[1]!==undefined})
  assert.equal((html.match(/class="katex"/g)??[]).length,formulas.length)
  const links=[...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(m=>m[1])
  for(const link of links) assert.ok(fs.existsSync('docs'+link+'.md'),link)
  for(const id of data.related??[])assert.ok(byId.has(id),id)
  const h=n=>tokens.filter(t=>t.type==='heading_open'&&t.tag===`h${n}`).length
  const modes=[...content.matchAll(/<VideoGenerationLab mode="([a-z]+)" \/>/g)].map(m=>m[1])
  if(file===formal){
    assert.equal(data.order,1616);assert.equal(h(1),1);assert.equal(h(2),9);assert.equal(h(3),114)
    assert.equal((content.match(/^### [1-8]\.\d+ /gm)??[]).length,108)
    assert.equal((html.match(/<details>/g)??[]).length,6)
    assert.equal((html.match(/<\/details>/g)??[]).length,6)
    assert.equal(data.sources.length,44)
    assert.equal(new Set(data.sources.map(s=>s.url)).size,44)
    assert.deepEqual(modes,['joint','clocks','cost','latent','condition','denominator'])
  }else{assert.equal(data.order,126);assert.equal(h(2),8)}
  checks.push({...identity(file),id:data.id,headings:[h(1),h(2),h(3)],formulas:formulas.length,display_math:formulas.filter(m=>m[1]!==undefined).length,tables:tokens.filter(t=>t.type==='table_open').length,sources:data.sources.length,modes,links})
}
console.warn=oldWarn;assert.deepEqual(warnings,[])
const theme=fs.readFileSync('docs/.vitepress/theme/index.js','utf8')
assert.ok(theme.includes("import VideoGenerationLab from './components/VideoGenerationLab.vue'"))
assert.ok(theme.includes("app.component('VideoGenerationLab', VideoGenerationLab)"))
assert.ok(byId.get('course-flow-matching').related.includes('course-video-generation'))
assert.ok(byId.get('course-video-generation').related.includes('lab-video-generation'))
const out='research/video-generation-formal-static-v1.json';assert.ok(!fs.existsSync(out))
const report={passed:true,scope:'Formal1616 and Lab112 static integration; browser and build separate',checks,candidate:identity(candidate),warnings,site_content_pages:242,site_navigation_pages:7,component:identity('docs/.vitepress/theme/components/VideoGenerationLab.vue')}
fs.writeFileSync(out,JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report,null,2))
