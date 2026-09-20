import { readFileSync, writeFileSync, existsSync } from 'node:fs'
import { createHash } from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import { katex } from '@mdit/plugin-katex'
import { compile } from '@vue/compiler-dom'
import { collectPages } from '../../docs/.vitepress/content.mjs'
import { checkMathOutput } from '../../docs/.vitepress/math-output.mjs'

const definitions = [
  ['sampling', 'course-autoregressive-sampling', 505],
  ['perplexity', 'course-language-model-evaluation', 506],
]
const drafts = definitions.map(([name,id,order]) => {
  const path = `research/reading/language-generation-drafts/${name}.md`
  const { data,content } = matter(readFileSync(path,'utf8'))
  assert.equal(data.id,id)
  assert.equal(data.order,order)
  return { ...data,body:content,path,link:`/zh-cn/course/05-text-language/${name}` }
})
const byId = new Map(collectPages().map(page => [page.id,page]))
for (const page of drafts) byId.set(page.id,page)
const knownLinks = new Set([...byId.values()].map(p => p.link.replace(/\/$/,'')))
const md = new MarkdownIt({html:true}).use(katex,{
  throwOnError:true,trust:false,transformer:checkMathOutput,
})
const results=[]
for (const page of drafts) {
  for (const pre of page.prerequisites || []) {
    assert.ok(byId.has(pre.id),`Unknown prerequisite ${pre.id}`)
    assert.equal(new URL(pre.link,'https://draft.local'+page.link).pathname,byId.get(pre.id).link)
  }
  for (const id of page.related || []) assert.ok(byId.has(id),`Unknown related ${id}`)
  const walk = (id,stack=[]) => {
    assert.ok(!stack.includes(id),`Cycle at ${id}`)
    for (const pre of byId.get(id).prerequisites || []) walk(pre.id,[...stack,id])
  }
  walk(page.id)
  assert.equal((page.body.match(/^### [1-6]\. /gm)||[]).length,6)
  assert.equal((page.body.match(/<summary>展开解答<\/summary>/g)||[]).length,6)
  const html=md.render(page.body)
  compile(`<div>${html}</div>`)
  assert.ok(!html.includes('class="katex-error"'))
  let linkCount=0
  for (const token of md.parse(page.body,{})) {
    for (const child of token.children || []) {
      if (child.type !== 'link_open') continue
      const link=child.attrGet('href')
      if (!link || link.startsWith('http') || link.startsWith('#')) continue
      const resolved=new URL(link,'https://draft.local'+page.link).pathname.replace(/\/$/,'')
      assert.ok(knownLinks.has(resolved),`Unknown internal link ${link}`)
      linkCount++
    }
  }
  results.push({path:page.path,id:page.id,order:page.order,
    expected_destination:'docs'+page.link+'.md',characters:page.body.length,
    answer_details:6,math_expressions:(html.match(/<math\s/g)||[]).length,
    internal_links:linkCount,frontmatter_and_dependencies:'passed',katex_and_vue:'passed'})
}
const reportPath='labs/23-language-generation/validation/default/report.json'
assert.ok(existsSync(reportPath))
const report=JSON.parse(readFileSync(reportPath,'utf8'))
const scriptHash=createHash('sha256').update(readFileSync('labs/23-language-generation/language_generation.py')).digest('hex')
assert.equal(report.reproduction.script_sha256,scriptHash)
const sources=JSON.parse(readFileSync('research/manifests/language-generation-primary.json','utf8'))
for (const source of sources.sources) {
  assert.equal(createHash('sha256').update(readFileSync(source.cache_path)).digest('hex'),source.sha256)
  assert.equal(source.state,'partial_read_explicit_scope')
}
const validation={checked_at:'2026-09-19',drafts:results,cpu_checks_passed:23,
  source_hashes_verified:sources.sources.length,report_script_hash_matches:true,
  commands:['python -X utf8 labs/23-language-generation/check_examples.py',
            'python -X utf8 labs/23-language-generation/language_generation.py --out labs/runs/language-generation-recheck',
            'node research/reading/language-generation-validate.mjs'],
  scope:'No shared catalog/build, no docs edits and no browser/mobile verification in this child task.'}
const validationPath='research/reading/language-generation-validation.json'
writeFileSync(validationPath,JSON.stringify(validation,null,2)+'\n')
const paths=[...drafts.map(p=>p.path),'labs/23-language-generation/language_generation.py',
  'labs/23-language-generation/check_examples.py','labs/23-language-generation/README.md',reportPath,
  validationPath,'research/manifests/language-generation-primary.json',
  'research/reading/language-generation-source-records.jsonl']
writeFileSync('research/reading/language-generation-freeze.json',JSON.stringify({frozen_at:'2026-09-19',files:paths.map(path=>{
  const data=readFileSync(path)
  return {path,bytes:data.length,sha256:createHash('sha256').update(data).digest('hex')}
})},null,2)+'\n')
console.log(JSON.stringify(validation,null,2))
