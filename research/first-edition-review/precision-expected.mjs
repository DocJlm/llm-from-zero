// Compare the two changed-page previews to the last full builds. This predicts, not certifies, a full site.
import { readFileSync, writeFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import assert from 'node:assert/strict'
import { join } from 'node:path'
import { localPreview } from './local-preview-stamps.mjs'

const [oldDir,work] = process.argv.slice(2)
const get = path => readFileSync(path,'utf8')
const local = name => new URL(name,import.meta.url)
const read = name => JSON.parse(get(local(name+'.json')))
const sha = data => createHash('sha256').update(data).digest('hex')
const digest = path => sha(readFileSync(path))
const git = (...args) => execFileSync('git',args,{encoding:'utf8',maxBuffer:16<<20}).trim()
const old = read('graph-paths-index')
assert.deepEqual(localPreview(oldDir),old.localPreview)
const rev = read('precision-scan-normal').revision
const changed = git('diff','--name-only',old.commit,rev,'--','docs/zh-cn').split('\n')
const slug = 'course/15-applications/retrieval-answer-evaluation'
const next = slug.replace('retrieval-answer-evaluation','retrieval-grounded-answers')
assert.deepEqual(changed,['docs/zh-cn/'+slug+'.md'])
const catalog = ref => JSON.parse(git('show',ref+':docs/.vitepress/theme/data/catalog.json')).map(v=>v.slug)
const order = catalog(old.commit)
assert.deepEqual(order,catalog(rev))
const ref = 'labs/application-retrieval/application-retrieval.zip'
const zip = read('../../scripts/pages-downloads').release.find(r=>r.path===ref)
assert.equal(zip.sha256,digest('docs/public/'+ref))
const localTag = '<a href="/llm-from-zero/'+ref+'">'
const remoteTag = '<a href="https://github.com/DocJlm/llm-from-zero/releases/download/first-edition-rehearsal/application-retrieval.zip" target="_blank" rel="noreferrer">'
function extract(dir,kind,k,expected) {
  const path = join(dir,kind,'zh-cn',k+'.html')
  if(expected) assert.equal(digest(path),expected)
  let text = get(path).match(/<main\b[^>]*>([\s\S]*?)<\/main>/)[1]
  assert.ok(!text.includes('class="katex-error"'))
  const tex = [...text.matchAll(/<annotation encoding="application\/x-tex">([\s\S]*?)<\/annotation>/g)].map(m=>m[1])
  assert.equal(tex.length,(text.match(/class="katex"/g)||[]).length)
  if(expected) {
    assert.equal(text.split(localTag).length,kind==='normal'?2:1)
    assert.equal(text.split(remoteTag).length,kind==='pages'?2:1)
    if(k===slug) {
      assert.ok(text.includes('id="average-precision"')&&text.includes('25/36')&&text.includes('m_map_cut.c#L60-L79'))
    }
    text=text.replace(remoteTag,localTag)
  }
  return {tex,display:(text.match(/class="katex-display"/g)||[]).length,body:sha(text)}
}
const calc = list => ({
  math:list.reduce((n,r)=>n+r.tex.length,0),display:list.reduce((n,r)=>n+r.display,0),
  tex:sha(JSON.stringify(list.map((r,i)=>[order[i],r.tex])))
})
const compared=[]
for(const kind of ['normal','pages']){
  const ui=read('precision-ui-'+kind)
  const scan=read('precision-scan-'+kind)
  assert.equal(rev,ui.build.revision)
  assert.equal(rev,scan.revision)
  assert.equal(ui.build.driver,digest(local('attention-preview.mjs')))
  assert.equal(scan.driver,digest(local('attention-scan.mjs')))
  assert.equal(scan.plan,digest(local('precision-search-cases.json')))
  assert.equal(scan.basis,old.commit)
  assert.equal(ui.runner,digest(local('precision-ui.py')))
  assert.equal(ui.script,digest(local('precision-ui.js')))
  assert.deepEqual(ui.report.errors,[])
  const shots=ui.report.results.map(r=>Object.entries(r.shots).map(([name,hash])=>{
    assert.equal(digest(join(work,name)),hash)
    return hash
  }))
  const list=order.map(k=>extract(oldDir,kind,k))
  const baseline=calc(list)
  for(const [field,value] of Object.entries(baseline)) assert.equal(old[kind][field],value)
  const before=list[order.indexOf(slug)]
  const [article,neighbor]=[slug,next].map(k=>extract(work,kind,k,ui.build.hashes['zh-cn/'+k+'.html']))
  assert.deepEqual(neighbor.tex,list[order.indexOf(next)].tex)
  const remaining=[...before.tex]
  const added=article.tex.filter(t=>t===remaining[0] ? (remaining.shift(),false) : true)
  assert.deepEqual(remaining,[])
  assert.equal(article.display-before.display,2)
  assert.equal(article.tex.length,29)
  list[order.indexOf(slug)]=article
  const expected={pages:order.length,urls:order.length+1,...calc(list),sections:scan.sections,headingDigest:scan.headings}
  compared.push({expected,added,body:[article.body,neighbor.body],queries:scan.queries,first:scan.first,
    hitSets:scan.hitSets,first16:scan.first16,shots})
}
assert.deepEqual(compared[0],compared[1])
const log=get(join(work,'test.log'))
assert.match(log,/# tests 660\s+# suites 0\s+# pass 660\s+# fail 0\s+# cancelled 0\s+# skipped 0/)
const record={...compared[0],prior:old.commit,revision:rev,changed,driver:digest(new URL(import.meta.url)),
  tests:660,testLog:digest(join(work,'test.log')),zip:zip.sha256,
  source:'previous two full builds, one changed lesson, two preview modes and full search passes',
  fullRebuild:false,deployable:false,uploaded:false}
writeFileSync(local('precision-expected.json'),JSON.stringify(record,null,2)+'\n')
console.log(record.expected,record.added.length)
