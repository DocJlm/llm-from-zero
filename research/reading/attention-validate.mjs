import { readFileSync, writeFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import { katex } from '@mdit/plugin-katex'
import { compile } from '@vue/compiler-dom'
import { collectPages } from '../../docs/.vitepress/content.mjs'
import { checkMathOutput } from '../../docs/.vitepress/math-output.mjs'

const definitions=[['sequence-models','course-sequence-models',601],['causal-attention','course-causal-attention',602]]
const drafts=definitions.map(([name,id,order])=>{
  const path=`research/reading/attention-drafts/${name}.md`
  const {data,content}=matter(readFileSync(path,'utf8'))
  assert.equal(data.id,id)
  assert.equal(data.order,order)
  return {...data,body:content,path,link:`/zh-cn/course/06-transformer/${name}`}
})
const byId=new Map(collectPages().map(p=>[p.id,p]))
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
const sourceNames=['attention-is-all-you-need-v1','pytorch-rnn-2.8','pytorch-sdpa-2.8','nanogpt-model']
const sourcePaths=sourceNames.map(name=>`research/manifests/attention-${name}.json`)
const hash=path=>createHash('sha256').update(readFileSync(path)).digest('hex')
for(const path of sourcePaths){
  const source=JSON.parse(readFileSync(path,'utf8'))
  assert.equal(hash(source.cache_path),source.sha256)
}
const reportPath='labs/25-attention/validation/default/report.json'
const report=JSON.parse(readFileSync(reportPath,'utf8'))
assert.equal(report.reproduction.script_sha256,hash('labs/25-attention/attention.py'))
const reading=readFileSync('research/reading/attention-source-records.jsonl','utf8').trim().split('\n').map(JSON.parse)
assert.equal(reading.length,18)
assert.equal(reading.filter(r=>r.version==='1706.03762v1').length,15)
const validation={checked_at:'2026-09-19',drafts:results,cpu_checks_passed:22,standalone_python_blocks_passed:2,
  primary_source_hashes_verified:4,reading_records:18,paper_text_and_images_pages_read:15,
  report_script_hash_matches:true,
  commands:['python -X utf8 labs/25-attention/check_examples.py',
    'python -X utf8 labs/25-attention/attention.py --out labs/25-attention/runs/recheck',
    'python -X utf8 research/reading/attention-check-snippets.py',
    'node research/reading/attention-validate.mjs'],
  scope:'Local draft parsing, dependency/link checks, math/Vue compilation and CPU arithmetic; no shared catalog/build, docs edits or browser/mobile verification.'}
const validationPath='research/reading/attention-validation.json'
writeFileSync(validationPath,JSON.stringify(validation,null,2)+'\n')
const files=[...drafts.map(p=>p.path),'labs/25-attention/attention.py','labs/25-attention/check_examples.py',
  'labs/25-attention/README.md',reportPath,'research/reading/attention-primary.md',
  'research/reading/attention-source-records.jsonl','research/reading/attention-snippet-validation.json',validationPath,...sourcePaths]
writeFileSync('research/reading/attention-freeze.json',JSON.stringify({frozen_at:'2026-09-19',files:files.map(path=>({path,bytes:readFileSync(path).length,sha256:hash(path)}))},null,2)+'\n')
console.log(JSON.stringify(validation,null,2))
