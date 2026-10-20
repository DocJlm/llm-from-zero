import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs'
import { resolve, dirname } from 'node:path'
import { createHash } from 'node:crypto'
import assert from 'node:assert/strict'
import MarkdownIt from 'markdown-it'
import matter from 'gray-matter'
import { katex } from '@mdit/plugin-katex'
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs'
import { collectPages } from '../docs/.vitepress/content.mjs'
import { estimateMemory } from '../docs/.vitepress/theme/utils/memory-estimate.mjs'

const files = [
 'docs/zh-cn/resources/memory-ledger.md',
 ...['small-language-model-project','capability-improvement-project','assistant-research-project'].map(s=>'docs/zh-cn/course/17-independent-research/'+s+'.md'),
 ...['small-lm-project','capability-project','research-reporting'].map(s=>'docs/zh-cn/labs/'+s+'.md'),
 'labs/121-small-lm-project/DISTRIBUTED-README-v1.md',
 'labs/122-capability-project/PUBLIC-RESEARCH-v1.md',
 'labs/124-research-reporting/README.md'
]
const out=resolve('research/part17-crosslinks-resources-v1/static-v1');mkdirSync(out)
writeFileSync(resolve(out,'check-part17-resource-crosslinks-v1.mjs'),readFileSync(import.meta.filename))
const md=new MarkdownIt({html:true}).use(katex,{throwOnError:true,trust:false,transformer:checkMathOutput})
const pages=collectPages(),byId=new Map(pages.map(p=>[p.id,p])),reports=[]
const hash=b=>createHash('sha256').update(b).digest('hex')
try {
 for (const file of files) {
  const raw=readFileSync(file),{data,content}=matter(raw.toString('utf8'))
  if (data.id) {
   assert(byId.has(data.id))
   for(const p of data.prerequisites??[]) {
    const actual=new URL(p.link,'https://example.invalid'+byId.get(data.id).link).pathname
    assert.equal(actual,byId.get(p.id)?.link)
   }
   for(const id of data.related??[])assert(byId.has(id))
   if(data.code)assert(existsSync(data.code))
  }
  const html=md.render(content);assert(!html.includes('katex-error')&&!html.includes('math-render-error'))
  const links=[]
  const visit=ts=>{for(const t of ts){if(t.type==='link_open')links.push(t.attrGet('href'));if(t.children)visit(t.children)}}
  visit(md.parse(content,{}));const local=[]
  for(const href of links){
   if(/^(?:https?:|mailto:|#)/.test(href))continue
   const path=decodeURIComponent(href.split(/[?#]/)[0]);let targets
   if(path.startsWith('/zh-cn/'))targets=[resolve('docs',path.slice(1)+'.md'),resolve('docs',path.slice(1),'index.md')]
   else if(path.startsWith('/'))targets=[resolve('docs/public',path.slice(1))]
   else targets=[resolve(dirname(file),path)]
   assert(targets.some(existsSync),file+': '+href);local.push(href)
  }
  if(data.kind==='course'){assert.equal((content.match(/^## \d+ /gm)||[]).length,8);assert.equal((content.match(/<details>/g)||[]).length,6)}
  if(data.kind==='lab')assert.equal((content.match(/^## \d+ /gm)||[]).length,7)
  if(file.endsWith('memory-ledger.md'))assert(html.includes('2464940032')&&html.includes('20185088'))
  writeFileSync(resolve(out,(data.id??file.replaceAll('/','-').replace('.md',''))+'.html'),html)
  reports.push({file,bytes:raw.length,sha256:hash(raw),math:(html.match(/class="katex"/g)||[]).length,local_links:local})
 }
 const common={weightBits:32,gradientBits:32,optimizerBytes:8,masterCopy:false,zeroStage:0,extraGiB:0}
 const cases=[
  ['lab121-full',{...common,mode:'full',parametersB:.004870912},77934592],
  ['lab122-full',{...common,mode:'full',parametersB:.59604992},9536798720],
  ['lab122-lora',{...common,mode:'adapter',parametersB:.59604992,adapterBits:32,adapterMillions:5.046272},2464940032],
  ['lab123-inference',{mode:'inference',parametersB:2.2089856,weightBits:32,layers:28,kvHeads:2,headDim:128,sequences:1,context:1390,kvBits:32,extraGiB:0},8915650560]
 ]
 const calculated=[]
 for(const [id,input,expected] of cases){
  const actual=estimateMemory(input);assert(Math.abs(actual.tensorBytes-expected)<1e-5)
  if(input.mode==='adapter')assert.equal(estimateMemory({...input,ranks:4}).tensorBytes,actual.tensorBytes)
  calculated.push({id,input,expected,actual:actual.tensorBytes,rows:actual.rows})
 }
 assert.equal(4*5046272,20185088);assert.equal(4*596049920+16*5046272,2464940032)
 const resource=byId.get('resource-memory-ledger')
 for(const id of ['course-small-language-model-project','course-capability-improvement-project','course-assistant-research-project']){
  assert(resource.related.includes(id));assert(byId.get(id).related.includes(resource.id))
 }
 const result={passed:true,reports,actual_estimator_cases:calculated,related_bidirectional_pairs:3,
  math:reports.reduce((n,r)=>n+r.math,0),local_links:reports.reduce((n,r)=>n+r.local_links.length,0),
  catalog_counts:pages.reduce((r,p)=>(r[p.kind]=(r[p.kind]??0)+1,r),{}),
  model_metadata:pages.filter(p=>p.kind==='model').map(p=>({id:p.id,title:p.title,family:p.family,versions:p.versions,link:p.link})),
  scope:'Markdown/KaTeX render, local target existence, frontmatter, exact calculator arithmetic and reciprocal related IDs; not a new browser/peak-memory measurement',production_build:false,browser:false}
 writeFileSync(resolve(out,'report.json'),JSON.stringify(result,null,2)+'\n')
 console.log(JSON.stringify({passed:true,files:reports.length,math:result.math,local_links:result.local_links,calculator_cases:4,reciprocal_pairs:3}))
}catch(e){writeFileSync(resolve(out,'failure.json'),JSON.stringify({error:e.stack,completed:reports},null,2)+'\n');throw e}
