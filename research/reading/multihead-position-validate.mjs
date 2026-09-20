import { readFileSync, writeFileSync, existsSync } from 'node:fs'
import { createHash } from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import { katex } from '@mdit/plugin-katex'
import { compile } from '@vue/compiler-dom'
import { collectPages } from '../../docs/.vitepress/content.mjs'
import { checkMathOutput } from '../../docs/.vitepress/math-output.mjs'

const definitions=[['multi-head','course-multi-head-attention',603],['positional-information','course-positional-information',604]]
const drafts=definitions.map(([name,id,order])=>{
  const path=`research/reading/multihead-position-drafts/${name}.md`
  const {data,content}=matter(readFileSync(path,'utf8'))
  assert.equal(data.id,id)
  assert.equal(data.order,order)
  return {...data,body:content,path,link:`/zh-cn/course/06-transformer/${name}`}
})
const byId=new Map(collectPages().map(p=>[p.id,p]))
// During root integration the already delivered 601/602 may still be drafts.
for(const [id,name] of [['course-sequence-models','sequence-models'],['course-causal-attention','causal-attention']]){
  if(byId.has(id)) continue
  const path=`research/reading/attention-drafts/${name}.md`
  assert.ok(existsSync(path),`Missing delivered prerequisite ${id}`)
  const {data}=matter(readFileSync(path,'utf8'))
  assert.equal(data.id,id)
  byId.set(id,{...data,link:`/zh-cn/course/06-transformer/${name}`})
}
for(const draft of drafts) byId.set(draft.id,draft)
const knownLinks=new Set([...byId.values()].map(p=>p.link.replace(/\/$/,'')))
const md=new MarkdownIt({html:true}).use(katex,{throwOnError:true,trust:false,transformer:checkMathOutput})
const results=[]
for(const page of drafts){
  for(const pre of page.prerequisites||[]){
    assert.ok(byId.has(pre.id),`Unknown prerequisite ${pre.id}`)
    assert.equal(new URL(pre.link,'https://draft.local'+page.link).pathname,byId.get(pre.id).link)
  }
  for(const id of page.related||[]) assert.ok(byId.has(id),`Unknown related ${id}`)
  const walk=(id,stack=[])=>{
    assert.ok(!stack.includes(id),`Cycle at ${id}`)
    for(const pre of byId.get(id).prerequisites||[]) walk(pre.id,[...stack,id])
  }
  walk(page.id)
  assert.equal((page.body.match(/^### [1-6]\. /gm)||[]).length,6)
  assert.equal((page.body.match(/<summary>展开解答<\/summary>/g)||[]).length,6)
  const html=md.render(page.body)
  compile(`<div>${html}</div>`)
  assert.ok(!html.includes('class="katex-error"'))
  let linkCount=0
  for(const token of md.parse(page.body,{})) for(const child of token.children||[]){
    if(child.type!=='link_open') continue
    const link=child.attrGet('href')
    if(!link||link.startsWith('http')||link.startsWith('#')) continue
    const resolved=new URL(link,'https://draft.local'+page.link).pathname.replace(/\/$/,'')
    assert.ok(knownLinks.has(resolved),`Unknown internal link ${link}`)
    linkCount++
  }
  results.push({path:page.path,id:page.id,order:page.order,expected_destination:'docs'+page.link+'.md',
    characters:page.body.length,answer_details:6,math_expressions:(html.match(/<math\s/g)||[]).length,
    internal_links:linkCount,frontmatter_and_dependencies:'passed',katex_and_vue:'passed'})
}
const sourcePaths=['attention-v7','roformer-v1','nanogpt-model'].map(name=>`research/manifests/multihead-position-${name}.json`)
const hash=path=>createHash('sha256').update(readFileSync(path)).digest('hex')
for(const path of sourcePaths){
  const source=JSON.parse(readFileSync(path,'utf8'))
  assert.equal(hash(source.cache_path),source.sha256)
}
const reportPath='labs/27-multihead-position/validation/default/report.json'
const report=JSON.parse(readFileSync(reportPath,'utf8'))
assert.equal(report.reproduction.script_sha256,hash('labs/27-multihead-position/multihead_position.py'))
const reading=readFileSync('research/reading/multihead-position-source-records.jsonl','utf8').trim().split('\n').map(JSON.parse)
assert.equal(reading.length,12)
assert.ok(reading.every(record=>record.status==='partial'))
const snippets=JSON.parse(readFileSync('research/reading/multihead-position-snippet-validation.json','utf8'))
assert.equal(snippets.length,2)
assert.ok(snippets.every(record=>record.status==='passed'))
const validation={checked_at:'2026-09-19',drafts:results,cpu_checks_passed:26,standalone_python_blocks_passed:2,
  primary_source_hashes_verified:3,reading_records:12,
  reading_scope:'Attention v7 pp3-6,8-9 text/images; RoFormer v1 pp1-5 text/images; nanoGPT lines29-204. All source files remain partial.',
  report_script_hash_matches:true,
  commands:['python -X utf8 labs/27-multihead-position/check_examples.py',
    'python -X utf8 labs/27-multihead-position/multihead_position.py --out labs/27-multihead-position/runs/recheck',
    'python -X utf8 research/reading/multihead-position-check-snippets.py',
    'node research/reading/multihead-position-validate.mjs'],
  scope:'Local draft parsing, dependency/link checks, math/Vue compilation and CPU arithmetic; no shared catalog/build, docs edits or browser/mobile verification.'}
const validationPath='research/reading/multihead-position-validation.json'
writeFileSync(validationPath,JSON.stringify(validation,null,2)+'\n')
const files=[...drafts.map(p=>p.path),'labs/27-multihead-position/multihead_position.py','labs/27-multihead-position/check_examples.py',
  'labs/27-multihead-position/README.md',reportPath,'research/reading/multihead-position-primary.md',
  'research/reading/multihead-position-source-records.jsonl','research/reading/multihead-position-snippet-validation.json',validationPath,...sourcePaths]
writeFileSync('research/reading/multihead-position-freeze.json',JSON.stringify({frozen_at:'2026-09-19',files:files.map(path=>({path,bytes:readFileSync(path).length,sha256:hash(path)}))},null,2)+'\n')
console.log(JSON.stringify(validation,null,2))
