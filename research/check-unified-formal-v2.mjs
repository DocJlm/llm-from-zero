import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import {katex as plugin} from '@mdit/plugin-katex'
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs'
import {collectPages} from '../docs/.vitepress/content.mjs'

const formal='docs/zh-cn/course/16-multimodal/unified-multimodal.md'
const candidate='research/reading/multimodal-unified-course-candidate.md'
const lab='docs/zh-cn/labs/unified-multimodal.md'
const out='research/unified-formal-static-v2.json'
assert.ok(!fs.existsSync(out))
const identity=path=>{const b=fs.readFileSync(path);return {path,bytes:b.length,sha256:crypto.createHash('sha256').update(b).digest('hex')}}
assert.equal(fs.readFileSync(formal,'utf8'),fs.readFileSync(candidate,'utf8').replace(/^> 制作状态：[^\r\n]*\r?\n\r?\n/m,''))
const pages=collectPages(),byId=new Map(pages.map(p=>[p.id,p]))
assert.equal(pages.length,251)
const warnings=[],warn=console.warn
console.warn=(...args)=>warnings.push(args.join(' '))
const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput})
function withoutFences(content){
  let fence=null;const kept=[]
  for(const line of content.split('\n')){
    const start=line.trimStart(),run=start.match(/^([~\x60])\1{2,}/)?.[0]
    if(!fence&&run){fence=run;continue}
    if(fence){if(run&&run[0]===fence[0]&&run.length>=fence.length)fence=null;continue}
    kept.push(line)
  }
  assert.equal(fence,null);return kept.join('\n')
}
const checked=[]
for(const path of [formal,lab]){
  const {data,content}=matter(fs.readFileSync(path,'utf8'))
  assert.ok(byId.has(data.id));assert.ok(!content.includes('> 制作状态：'))
  const tokens=md.parse(content,{}),html=md.render(content)
  const formulas=[...withoutFences(content).matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
  for(const m of formulas)KaTeX.renderToString(m[1]??m[2],{throwOnError:true,strict:'error',trust:false,displayMode:m[1]!==undefined})
  assert.equal((html.match(/class="katex"/g)??[]).length,formulas.length)
  const h=n=>tokens.filter(t=>t.type==='heading_open'&&t.tag==='h'+n).length
  const modes=[...content.matchAll(/<UnifiedMultimodalLab mode="([^"]+)" \/>/g)].map(m=>m[1])
  for(const source of data.sources)assert.match(source.url,/^https:\/\//)
  assert.equal(new Set(data.sources.map(s=>s.url)).size,data.sources.length)
  for(const prerequisite of data.prerequisites){assert.ok(byId.has(prerequisite.id));assert.equal(prerequisite.link,byId.get(prerequisite.id).link)}
  for(const id of data.related)assert.ok(byId.has(id))
  const links=[...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(m=>m[1])
  for(const link of links)assert.ok(fs.existsSync('docs'+link+'.md'),link)
  if(path===formal){
    assert.deepEqual([h(1),h(2),h(3)],[1,9,116]);assert.equal(data.order,1617);assert.equal(data.sources.length,44)
    assert.equal(formulas.length,312);assert.equal((html.match(/<details>/g)??[]).length,6)
    assert.deepEqual(modes,['vocabulary','representation','sampling','attention','reduction','evaluation'])
    assert.ok(!content.includes('负夹角'));assert.ok(content.includes('夹角大于90度'))
    assert.ok(content.includes('G→Q显式编排'))
  }else{
    assert.equal(data.order,127);assert.equal(h(2),8);assert.equal(data.sources.length,3)
    assert.equal(data.code,'labs/113-unified-multimodal/README.md')
    const pyfiles=[...content.matchAll(/labs\/113-unified-multimodal\/[a-zA-Z0-9_-]+\.py/g)].map(m=>m[0])
    for(const file of pyfiles)assert.ok(fs.existsSync(file),file)
    assert.ok(content.includes('c_runtime_v2.py'));assert.ok(content.includes('b_select_complete_v1.py'))
  }
  checked.push({...identity(path),id:data.id,headings:[h(1),h(2),h(3)],math:formulas.length,display_math:formulas.filter(m=>m[1]!==undefined).length,tables:tokens.filter(t=>t.type==='table_open').length,sources:data.sources.length,links,modes})
}
console.warn=warn;assert.deepEqual(warnings,[])
const theme=fs.readFileSync('docs/.vitepress/theme/index.js','utf8')
assert.ok(theme.includes("import UnifiedMultimodalLab from './components/UnifiedMultimodalLab.vue'"))
assert.ok(theme.includes("app.component('UnifiedMultimodalLab', UnifiedMultimodalLab)"))
assert.ok(byId.get('course-video-generation').related.includes('course-unified-multimodal'))
assert.ok(byId.get('course-unified-multimodal').related.includes('lab-unified-multimodal'))
const result={passed:true,scope:'formal1617 and Lab113 source integration, strict formulas and references; build/browser separate',
  checked,candidate:identity(candidate),component:identity('docs/.vitepress/theme/components/UnifiedMultimodalLab.vue'),
  site_content_pages:244,site_navigation_pages:7,warnings}
fs.writeFileSync(out,JSON.stringify(result,null,2)+'\n',{flag:'wx'})
console.log(JSON.stringify(result,null,2))
