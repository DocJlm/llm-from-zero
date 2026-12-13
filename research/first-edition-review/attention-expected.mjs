// Build an expectation for a later full render. No mixed input here is a deployable site.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { localPreview } from './local-preview-stamps.mjs'

const [priorDir,noticeDir,decimalDir,graphDir] = process.argv.slice(2)
const file = name => new URL(name+'.json',import.meta.url)
const read = name => JSON.parse(readFileSync(file(name)))
const git = (...args) => execFileSync('git', args, {encoding:'utf8',maxBuffer:16<<20}).trim()
const hash = data => createHash('sha256').update(data).digest('hex')
const prior = read('code-review-index')
assert.deepEqual(localPreview(priorDir),prior.localPreview)
const catalog = rev => JSON.parse(git('show',rev+':docs/.vitepress/theme/data/catalog.json')).map(row=>row.slug)
const old = catalog(prior.commit)
const added = 'papers/attention-all-you-need'
const rev = read('attention-scan-normal').revision
const next = catalog(rev)
assert.deepEqual(next.filter(row=>row!==added),old)
const changed = git('diff','--name-only',prior.commit,rev,'--','docs/zh-cn').split('\n')
assert.equal(changed.length,12)
const relative = slug => 'zh-cn/'+slug+'.html'
const body = (dir,kind,path,expected) => {
  const html = readFileSync(join(dir,kind,path),'utf8')
  if (expected) assert.equal(hash(html),expected,path)
  const main = html.match(/<main\b[^>]*>([\s\S]*?)<\/main>/)[1]
  assert.ok(!main.includes('class="katex-error"'),path)
  const formulas = [...main.matchAll(/<annotation encoding="application\/x-tex">([\s\S]*?)<\/annotation>/g)].map(m=>m[1])
  assert.equal(formulas.length,(main.match(/class="katex"/g)||[]).length)
  let comparable = main
  // Only the two Lab90/91 entry pages in this subset have an attachment rewrite.
  if (graphDir && dir===graphDir && ['fusion-and-reranking','retrieval-grounded-answers']
    .some(slug=>path==='zh-cn/course/15-applications/'+slug+'.html')) {
    const zip = 'labs/application-retrieval/application-retrieval.zip'
    const spec = read('../../scripts/pages-downloads').release.filter(r=>r.path===zip)
    assert.equal(spec.length,1)
    const data = readFileSync('docs/public/'+zip)
    assert.equal(spec[0].bytes,data.length)
    assert.equal(spec[0].sha256,hash(data))
    const local = '<a href="/llm-from-zero/'+zip+'">'
    const remote = '<a href="https://github.com/DocJlm/llm-from-zero/releases/download/first-edition-rehearsal/application-retrieval.zip" target="_blank" rel="noreferrer">'
    assert.equal(main.split(local).length,kind==='normal'?2:1)
    assert.equal(main.split(remote).length,kind==='pages'?2:1)
    if (kind==='pages') comparable = main.replace(remote,local)
  }
  return {main:hash(comparable), formulas, display:(main.match(/class="katex-display"/g)||[]).length}
}
const summary = (slugs,data) => ({
  pages:slugs.length, urls:slugs.length+1,
  math:slugs.reduce((n,k)=>n+data.get(k).formulas.length,0),
  display:slugs.reduce((n,k)=>n+data.get(k).display,0),
  tex:hash(JSON.stringify(slugs.map(k=>[k,data.get(k).formulas])))
})
const outputs = [], bodies = []
for (const mode of ['normal','pages']) {
  const scan = read('attention-scan-'+mode)
  const batch = read('attention-decimal-'+mode)
  const notices = read('zip-notices-'+mode)
  assert.equal(scan.revision,rev)
  assert.equal(batch.build.revision,rev)
  assert.equal(hash(readFileSync(join(noticeDir,'notice-'+mode+'.json'))),notices.stamp)
  const notice = JSON.parse(readFileSync(join(noticeDir,'notice-'+mode+'.json')))
  assert.equal(notice.commit,notices.commit)
  const data = new Map(old.map(slug=>[slug,body(priorDir,mode,relative(slug))]))
  for (const [k,v] of Object.entries(summary(old,data))) assert.equal(v,prior[mode][k])
  for (const path of changed) {
    const slug = path.slice('docs/zh-cn/'.length,-3)
    assert.ok(next.includes(slug))
    const key = path.slice(5)
    const entry = relative(slug)
    const earlier = Object.hasOwn(notice.html,key)
    const expected = earlier ? notice.html[key] : batch.build.hashes[entry]
    assert.match(expected,/^[0-9a-f]{64}$/)
    if (earlier) assert.equal(git('rev-parse',notice.commit+':'+path),git('rev-parse',rev+':'+path))
    const latest = body(earlier?noticeDir:decimalDir,mode,entry,expected)
    if (slug!==added) {
      assert.deepEqual(latest.formulas,data.get(slug).formulas,slug)
      assert.equal(latest.display,data.get(slug).display)
    }
    data.set(slug,latest)
  }
  const checks = Object.entries(batch.build.hashes).filter(([k])=>k.endsWith('.html'))
  assert.equal(checks.length,8)
  bodies.push(checks.map(([k,v])=>[k,body(decimalDir,mode,k,v).main]))
  const intermediate = {...summary(next,data),sections:scan.sections,headingDigest:scan.headings}
  if (!graphDir) {
    outputs.push(intermediate)
    continue
  }
  assert.deepEqual(intermediate,read('attention-expected').expected)
  const last = read('graph-paths-scan-'+mode)
  const final = read('graph-paths-reflow-'+mode)
  const revision = final.build.revision
  assert.equal(git('diff','--name-only',last.revision,revision,'--','docs','scripts','labs'),
    'docs/.vitepress/theme/components/GraphPaths.vue')
  const current = catalog(revision)
  assert.deepEqual(current.filter(k=>k!=='labs/graph-paths'),next)
  const edits = git('diff','--name-only',rev,revision,'--','docs/zh-cn').split('\n')
  assert.equal(edits.length,4)
  for (const path of edits) {
    const slug = path.slice('docs/zh-cn/'.length,-3)
    const entry = relative(slug)
    assert.ok(current.includes(slug))
    const expected = final.build.hashes[entry]
    assert.match(expected,/^[0-9a-f]{64}$/)
    const actual = body(graphDir,mode,entry,expected)
    if (slug!=='labs/graph-paths') {
      assert.deepEqual(actual.formulas,data.get(slug).formulas,slug)
      assert.equal(actual.display,data.get(slug).display)
    }
    data.set(slug,actual)
  }
  const five = Object.entries(final.build.hashes).filter(([k])=>k.endsWith('.html'))
  assert.equal(five.length,5)
  bodies.at(-1).push(...five.map(([k,v])=>[k,body(graphDir,mode,k,v).main]))
  outputs.push({...summary(current,data),sections:last.sections,headingDigest:last.headings})
}
assert.deepEqual(outputs[0],outputs[1])
assert.deepEqual(bodies[0],bodies[1])
const result = {expected:outputs[0],prior:prior.commit,notice:read('zip-notices-normal').commit,revision:rev,
  changed,driver:hash(readFileSync(new URL(import.meta.url))),source:'prior render plus two subsets and search scan',
  fullRebuild:false,deployable:false,uploaded:false}
if (graphDir) {
  result.previous = rev
  result.revision = read('graph-paths-reflow-normal').build.revision
  assert.equal(result.revision,read('graph-paths-reflow-pages').build.revision)
  result.changed = git('diff','--name-only',prior.commit,result.revision,'--','docs/zh-cn').split('\n')
  result.source = 'prior render plus three subsets and search scan'
}
writeFileSync(file(graphDir?'graph-paths-expected':'attention-expected'),JSON.stringify(result,null,2)+'\n')
console.log(result.expected)
