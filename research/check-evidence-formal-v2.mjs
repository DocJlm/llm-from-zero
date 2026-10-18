import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import {katex as plugin} from '@mdit/plugin-katex'
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs'
import {collectPages} from '../docs/.vitepress/content.mjs'
const formal='docs/zh-cn/course/16-multimodal/multimodal-evidence-assistant.md'
const candidate='research/reading/multimodal-evidence-assistant-course-candidate.md'
const lab='docs/zh-cn/labs/multimodal-evidence-assistant.md'
const output='research/evidence-formal-static-v2.json'
assert.ok(!fs.existsSync(output))
const identity=path=>{const b=fs.readFileSync(path);return {path,bytes:b.length,sha256:crypto.createHash('sha256').update(b).digest('hex')}}
let expected=fs.readFileSync(candidate,'utf8').replace(/^> 制作状态：[^\r\n]*\r?\n\r?\n/m,'')
for(const [a,b] of JSON.parse(fs.readFileSync('research/evidence-formal-audit-v1/formal-transform.json'))){assert.equal(expected.split(a).length,2);expected=expected.replace(a,b)}
assert.equal(fs.readFileSync(formal,'utf8'),expected)
const pages=collectPages(),byId=new Map(pages.map(p=>[p.id,p]))
assert.equal(pages.length,253)
const warnings=[],warn=console.warn;console.warn=(...args)=>warnings.push(args.join(' '))
const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput})
function withoutFences(content){let fence=null;const kept=[];for(const line of content.split('\n')){const run=line.trimStart().match(/^([~\x60])\1{2,}/)?.[0];if(!fence&&run){fence=run;continue}if(fence){if(run&&run[0]===fence[0]&&run.length>=fence.length)fence=null;continue}kept.push(line)}assert.equal(fence,null);return kept.join('\n')}
const checked=[]
for(const path of [formal,lab]){
  const {data,content}=matter(fs.readFileSync(path,'utf8')),tokens=md.parse(content,{}),html=md.render(content)
  const formulas=[...withoutFences(content).matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
  for(const m of formulas)KaTeX.renderToString(m[1]??m[2],{throwOnError:true,strict:'error',trust:false,displayMode:m[1]!==undefined})
  assert.equal((html.match(/class="katex"/g)??[]).length,formulas.length)
  assert.ok(!content.includes('> 制作状态：'));assert.ok(!content.includes('../../labs/'))
  const h=n=>tokens.filter(t=>t.type==='heading_open'&&t.tag==='h'+n).length
  const modes=[...content.matchAll(/<EvidenceNotebookLab mode="([^"]+)" \/>/g)].map(m=>m[1])
  for(const source of data.sources)assert.match(source.url,/^https:\/\//)
  assert.equal(new Set(data.sources.map(s=>s.url)).size,data.sources.length)
  for(const p of data.prerequisites){assert.ok(byId.has(p.id));assert.equal(p.link,byId.get(p.id).link)}
  for(const id of data.related)assert.ok(byId.has(id))
  const links=[...content.matchAll(/\]\((\/[^)#]+)(?:#[^)]*)?\)/g)].map(m=>m[1])
  for(const link of links)assert.ok(fs.existsSync(link.startsWith('/zh-cn/')?'docs'+link+'.md':'docs/public'+link),link)
  assert.ok(fs.existsSync(data.code))
  if(path===formal){assert.deepEqual([h(1),h(2),h(3)],[1,8,94]);assert.equal(formulas.length,102);assert.equal(data.order,1618);assert.equal(data.sources.length,11);assert.deepEqual(modes,['geometry','clock','citation','receipt','version','denominator'])}
  else{assert.equal(data.order,128);assert.equal(h(2),7);assert.equal(data.sources.length,3)}
  checked.push({...identity(path),headings:[h(1),h(2),h(3)],math:formulas.length,display_math:formulas.filter(m=>m[1]!==undefined).length,sources:data.sources.length,links,modes})
}
const assets=JSON.parse(fs.readFileSync('research/evidence-formal-audit-v1/site-assets.json'))
for(const asset of assets){const actual=identity('docs/public'+asset.site);assert.equal(actual.sha256,asset.sha256);assert.equal(actual.bytes,asset.bytes);if(asset.source)assert.equal(identity(asset.source).sha256,actual.sha256)}
assert.ok(byId.get('course-unified-multimodal').related.includes('course-multimodal-evidence-assistant'))
assert.ok(byId.get('course-multimodal-evidence-assistant').related.includes('lab-multimodal-evidence-assistant'))
console.warn=warn;assert.deepEqual(warnings,[])
const result={passed:true,scope:'formal1618/Lab114 source mapping, strict math, catalog and actual download bytes; production/browser separate',checked,candidate:identity(candidate),assets:assets.length,site_content_pages:246,site_navigation_pages:7,warnings}
fs.writeFileSync(output,JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(result,null,2))
