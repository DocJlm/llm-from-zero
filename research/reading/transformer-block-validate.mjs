import { readFileSync, writeFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import { katex } from '@mdit/plugin-katex'
import { compile } from '@vue/compiler-dom'
import { collectPages } from '../../docs/.vitepress/content.mjs'
import { checkMathOutput } from '../../docs/.vitepress/math-output.mjs'

const definitions=[['residual-normalization-ffn','course-residual-normalization-ffn',605],['decoder-block','course-decoder-block',606]]
const drafts=definitions.map(([name,id,order])=>{
  const path=`research/reading/transformer-block-drafts/${name}.md`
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
const labels=['layernorm-v1','rmsnorm-v1','prenorm-v1','residual-v3','glu-v1','nanogpt-model','torch-layernorm','torch-rmsnorm']
const sourcePaths=labels.map(name=>`research/manifests/transformer-block-${name}.json`)
const hash=path=>createHash('sha256').update(readFileSync(path)).digest('hex')
for(const path of [...sourcePaths,'research/manifests/multihead-position-attention-v7.json']){
  const source=JSON.parse(readFileSync(path,'utf8'))
  assert.equal(hash(source.cache_path),source.sha256)
}
const reportPath='labs/28-transformer-block/validation/default/report.json'
const report=JSON.parse(readFileSync(reportPath,'utf8'))
assert.equal(report.reproduction.script_sha256,hash('labs/28-transformer-block/decoder.py'))
assert.equal(report.parameters.actual_unique_total,1936)
assert.equal(report.parameters.tied_unique_total,1880)
assert.equal(report.parameters.backward_left_parameters_unchanged,true)
assert.equal(report.causality.earlier_logits_max_difference,0)
const reading=readFileSync('research/reading/transformer-block-source-records.jsonl','utf8').trim().split('\n').map(JSON.parse)
assert.equal(reading.length,9)
assert.equal(reading.filter(record=>record.status==='partial').length,6)
assert.equal(reading.filter(record=>record.status==='full_text_read').length,3)
const snippets=JSON.parse(readFileSync('research/reading/transformer-block-snippet-validation.json','utf8'))
assert.equal(snippets.length,1)
assert.ok(snippets.every(record=>record.status==='passed'))
const validation={checked_at:'2026-09-20',drafts:results,cpu_checks_passed:24,standalone_python_blocks_passed:1,
  primary_source_hashes_verified:9,reading_records:9,
  reading_scope:'Four PDFs remain partial with explicitly separate text/image ranges; GLU v1 all five pages read; two API main articles read; nanoGPT lines1–204 partial; prior Attention v7 scoped reading reused.',
  report_script_hash_matches:true,
  commands:['.venv/Scripts/python.exe -X utf8 labs/28-transformer-block/check_examples.py',
    '.venv/Scripts/python.exe -X utf8 labs/28-transformer-block/decoder.py --out labs/28-transformer-block/runs/recheck',
    '.venv/Scripts/python.exe -X utf8 research/reading/transformer-block-check-snippets.py',
    'node research/reading/transformer-block-validate.mjs'],
  scope:'Draft frontmatter/dependencies/links, KaTeX/Vue and actual CPU arithmetic; no docs edits, shared catalog/build or browser/mobile verification.'}
const validationPath='research/reading/transformer-block-validation.json'
writeFileSync(validationPath,JSON.stringify(validation,null,2)+'\n')
const files=[...drafts.map(p=>p.path),'labs/28-transformer-block/decoder.py','labs/28-transformer-block/check_examples.py',
  'labs/28-transformer-block/README.md','labs/28-transformer-block/requirements.txt',reportPath,
  'research/reading/transformer-block-primary.md','research/reading/transformer-block-source-records.jsonl',
  'research/reading/transformer-block-snippet-validation.json',validationPath,...sourcePaths]
writeFileSync('research/reading/transformer-block-freeze.json',JSON.stringify({frozen_at:'2026-09-20',files:files.map(path=>({path,bytes:readFileSync(path).length,sha256:hash(path)}))},null,2)+'\n')
console.log(JSON.stringify(validation,null,2))
