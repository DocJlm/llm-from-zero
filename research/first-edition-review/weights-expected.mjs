// Build a cumulative prediction from the last full index and the seven changed articles.
import assert from 'node:assert/strict'
import { readFileSync,writeFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { localPreview } from './local-preview-stamps.mjs'

const [priorDir,work] = process.argv.slice(2)
const path = name=>new URL(name,import.meta.url)
const read = name=>JSON.parse(readFileSync(path(name+'.json')))
const hash = data=>createHash('sha256').update(data).digest('hex')
const sha = file=>hash(readFileSync(file))
const git = (...args)=>execFileSync('git',args,{encoding:'utf8',maxBuffer:16<<20}).trim()
const prior = read('graph-paths-index')
assert.deepEqual(localPreview(priorDir),prior.localPreview)
const old = read('optimizer-expected')
const revision = read('weights-scan-normal').revision
const opt = 'course/10-finetuning/lora-low-rank-updates'
const next = 'models/hunyuan-a13b'
const score = 'course/14-evaluation-reliability/designing-task-evaluation'
const name = 'models/chatglm-glm4'
const vectors = 'course/15-applications/retrieval-vectors'
const labels = 'course/10-finetuning/chat-templates-and-labels'
const previous = 'course/15-applications/retrieval-answer-evaluation'
const neighbor = 'course/15-applications/retrieval-grounded-answers'
const changed = git('diff','--name-only',prior.commit,revision,'--','docs/zh-cn').split('\n')
assert.deepEqual(changed,[labels,opt,score,previous,vectors,name,next].map(k=>'docs/zh-cn/'+k+'.md'))
const catalog = revision=>JSON.parse(git('show',revision+':docs/.vitepress/theme/data/catalog.json'))
const slugs = catalog(revision).map(r=>r.slug)
assert.deepEqual(slugs,catalog(prior.commit).map(r=>r.slug))
assert.equal(git('diff','--name-only',old.revision,revision,'--','docs/zh-cn'),'docs/zh-cn/'+score+'.md')
const release = read('../../scripts/pages-downloads').release
function inspect(dir,mode,slug,stamp) {
  const p='zh-cn/'+slug+'.html'
  const raw=readFileSync(join(dir,mode,p))
  if(stamp) assert.equal(hash(raw),stamp.hashes[p])
  let main=raw.toString().match(/<main\b[^>]*>([\s\S]+?)<\/main>/)[1]
  // Detach each expression from the large HTML string that V8 slices can retain.
  const tex=[...main.matchAll(/<annotation encoding="application\/x-tex">([\s\S]*?)<\/annotation>/g)].map(m=>Buffer.from(m[1]).toString('utf8'))
  assert.equal(tex.length,(main.match(/class="katex"/g)||[]).length)
  assert.ok(!main.includes('katex-error'))
  if(stamp && slug===next){
    assert.ok(main.includes('id="expert-adapters"') && main.includes('364,642,304') && main.includes('56,360,960'))
    assert.ok(main.includes('href="/llm-from-zero/zh-cn/course/10-finetuning/lora-low-rank-updates"'))
    assert.ok(main.includes('href="https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/Hunyuan-A13B-Instruct"'))
    assert.ok(!main.includes('.zip"'))
  } else if(stamp && slug===name){
    assert.ok(main.includes('id="role-ids"') && main.includes('64794') && main.includes('13361'))
    assert.ok(main.includes('href="/llm-from-zero/zh-cn/course/10-finetuning/chat-templates-and-labels#answer-boundary"'))
    assert.ok(main.includes('href="/llm-from-zero/zh-cn/labs/chatglm-context-budget"'))
    assert.ok(!main.includes('.zip"'))
  } else if (stamp && slug===score) {
    const file='labs/evaluation-reliability/evaluation-reliability.zip'
    assert.ok(!release.some(x=>x.path===file))
    const listed=readFileSync('docs/public/labs/archive-checksums.txt','utf8').split(/\r?\n/)
    assert.ok(listed.includes(sha('docs/public/'+file)+'  '+file))
    assert.equal(main.split('href="/llm-from-zero/'+file+'"').length,2)
    assert.equal(main.split('.zip"').length,2)
    assert.ok(main.includes('id="task-weights"') && main.includes('id="question-share"'))
    assert.ok(main.includes('66.67%') && main.includes('58.33%') && main.includes('甲领先'))
    assert.ok(main.includes('如果 T3 未测，还能判断谁领先吗'))
  } else if (stamp){
    const lab=(slug===labels||slug===opt)?'finetuning-experiments':'application-retrieval'
    const item=release.find(x=>x.path==='labs/'+lab+'/'+lab+'.zip')
    assert.equal(sha('docs/public/'+item.path),item.sha256)
    const local='<a href="/llm-from-zero/'+item.path+'">'
    const remote='<a href="https://github.com/DocJlm/llm-from-zero/releases/download/first-edition-rehearsal/'+lab+'.zip" target="_blank" rel="noreferrer">'
    assert.equal(main.split(local).length,mode==='normal'?2:1)
    assert.equal(main.split(remote).length,mode==='pages'?2:1)
    main=main.replace(remote,local)
    if(slug===vectors){
      assert.ok(main.includes('id="candidate-batch"') && main.includes('1.4402') && main.includes('梯度 +0.6439'))
    }
    if(slug===opt) {
      assert.ok(main.includes('id="optimizer-objects"') && main.includes('0.0000453') && main.includes('6,272'))
      const target='course/04-neural-networks/modules-and-parameters'
      const book='https://local.invalid/llm-from-zero/zh-cn/'
      const resolved=[...main.matchAll(/href="([^"]+)"/g)].map(m=>new URL(m[1],book+opt).href)
      assert.ok(slugs.includes(target) && resolved.includes(book+target))
      assert.ok(main.includes('href="/llm-from-zero/labs/shift-reload/shift-reload.zip"'))
      assert.ok(main.includes('href="https://github.com/huggingface/peft/blob/v0.11.1/src/peft/tuners/lora/layer.py#L109"'))
    }
    if(slug===labels){
      assert.ok(main.includes('id="answer-boundary"')&&main.includes('4361')&&main.includes('2502'))
      assert.ok(main.includes('href="/llm-from-zero/labs/shift-reload/shift-reload.zip"'))
    }
  }
  return {tex,display:(main.match(/class="katex-display"/g)||[]).length,body:hash(main)}
}
const reports=[]
for (const mode of ['normal','pages']){
  const ui=read('weights-ui-'+mode), scan=read('weights-scan-'+mode)
  const b=ui.build
  assert.equal(b.revision,revision)
  assert.equal(scan.revision,revision)
  assert.equal(scan.basis,prior.commit)
  assert.equal(b.driver,sha(path('attention-preview.mjs')))
  assert.equal(scan.driver,sha(path('attention-scan.mjs')))
  assert.equal(scan.plan,sha(path('weights-search-cases.json')))
  assert.equal(ui.runner,sha(path('weights-ui.py')))
  assert.equal(ui.script,sha(path('weights-ui.js')))
  assert.deepEqual(ui.report.errors,[])
  assert.ok(ui.report.results.every(r=>r.math>0 && r.rank===1 && Math.abs(r.returnTo-85)<6))
  const shots=ui.report.results.map(r=>Object.entries(r.shots).map(([s,h])=>{
    assert.equal(sha(join(work,s)),h)
    return h
  }))
  const data=new Map(slugs.map(k=>[k,inspect(priorDir,mode,k)]))
  const summary=()=>({
    pages:slugs.length,urls:slugs.length+1,
    math:slugs.reduce((n,k)=>n+data.get(k).tex.length,0),
    display:slugs.reduce((n,k)=>n+data.get(k).display,0),
    tex:hash(JSON.stringify(slugs.map(k=>[k,data.get(k).tex])))
  })
  for(const [k,v] of Object.entries(summary()))assert.equal(prior[mode][k],v)
  const bodies=[]
  for (const k of [labels,previous,neighbor,vectors,name,next,opt,score]){
    const latest=inspect(work,mode,k,b)
    if(k!==previous) assert.deepEqual(latest.tex,data.get(k).tex)
    if(k===labels) assert.equal(latest.tex.length,27)
    if(k===vectors) assert.equal(latest.tex.length,35)
    if(k===name) assert.equal(latest.tex.length,0)
    bodies.push(latest.body)
    data.set(k,latest)
  }
  for(const [k,v] of Object.entries(summary())) assert.equal(old.expected[k],v)
  // Unchanged lessons were rendered again. Component scope identifiers must also agree.
  assert.deepEqual(bodies.slice(0,7),old.bodies)
  assert.equal(scan.queries,old.queries+1)
  assert.ok(scan.verifiedIndex.terms>0 && scan.verifiedIndex.postings>=scan.verifiedIndex.terms)
  assert.equal(scan.first,old.first+1)
  assert.equal(scan.sections,old.expected.sections+1)
  assert.ok(ui.report.results.every(r=>r.checked.length===2&&r.checked.every(c=>c.states===122)))
  reports.push({expected:{...summary(),sections:scan.sections,headingDigest:scan.headings},
                verifiedIndex:scan.verifiedIndex,bodies,shots,queries:scan.queries,first:scan.first,
                hitSets:scan.hitSets,first16:scan.first16})
}
assert.deepEqual(reports[0],reports[1])
const log=join(work,'test.log')
assert.match(readFileSync(log,'utf8'),/# tests 687\s+# suites 0\s+# pass 687\s+# fail 0\s+# cancelled 0\s+# skipped 0/)
const proof={...reports[0],revision,prior:prior.commit,changed,tests:687,testLog:sha(log),
  driver:sha(new URL(import.meta.url)),fullRebuild:false,deployable:false,uploaded:false}
writeFileSync(path('weights-expected.json'),JSON.stringify(proof,null,2)+'\n')
console.log(proof.expected,proof.queries,proof.first)
