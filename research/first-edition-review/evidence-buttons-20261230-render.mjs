// Check the revised answer against the browser observation, preserving the previous release inputs.
import { createHash } from 'node:crypto'
import { readFileSync,writeFileSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { resolve } from 'node:path'
import { createMarkdownRenderer } from 'vitepress'
import config from '../../docs/.vitepress/config.mjs'
import { renderForSearch } from '../../docs/.vitepress/search-markdown.mjs'
import assert from 'node:assert/strict'

const file='docs/zh-cn/labs/multimodal-evidence-assistant.md'
const root='labs/114-multimodal-evidence/ui/src/'
const self=new URL(import.meta.url)
const sibling=ext=>new URL('./evidence-buttons-20261230'+ext,self)
const get=ext=>readFileSync(sibling(ext))
const observed=JSON.parse(get('.json'))
const hash=x=>createHash('sha256').update(x).digest('hex')
const fromGit=k=>execFileSync('git',['show',observed.pin+':'+k])
const prior=fromGit(file)
const current=readFileSync(file)
const previous=JSON.parse(readFileSync(new URL('./browser-notices-20261230-site.json',self)))
assert.equal(previous.inputs[file],hash(prior))
assert.equal(hash(get('.py')),observed.program)
assert.equal(hash(get('.js')),observed.script)
assert.equal(observed.mockedAPI,true)
assert.equal(observed.realSave,false)
assert.equal(observed.modelRun,false)
assert.equal(observed.results.length,4)
const src=fromGit(root+'EvidenceApp.vue').toString()
assert.ok(src.includes("if(e.code==='unauthorized')disconnect(false)"))
assert.ok(src.includes("finally{busy.value=false}"))
assert.ok(src.includes('connected.value=false'))
assert.ok(src.includes('savedReceipt.value=null'))
assert.ok(src.includes('Promise.all([api(query(\'/api/note\''))
for(const width of [320,1280]){
  for(const code of ['note_unavailable','unauthorized']){
    const record=observed.results.find(r=>r.width===width&&r.code===code)
    const names=['重新打开这份笔记','编辑下一修订']
    assert.deepEqual(record.before,names.map(n=>[n,false,'1']))
    assert.deepEqual(record.pending,names.map(n=>[n,true,'0.48']))
    const gone=code==='unauthorized'
    assert.equal(record.reconnect,gone)
    assert.equal(record.stillSaved,!gone)
    assert.deepEqual(record.after,gone?[]:record.before)
    assert.deepEqual(record.requests.filter(([method])=>method==='POST'),[['POST','/api/save']])
    for(const path of ['/api/note','/api/note-history'])
      assert.equal(record.requests.filter(([m,p])=>m==='GET'&&p===path).length,1)
  }
}
const answer=/<details class="check-question"><summary>为什么保存后有两个按钮会暂时变灰？<\/summary>[\s\S]*?<\/details>/
const edited=current.toString(),early=prior.toString()
assert.notEqual(hash(current),hash(prior))
assert.ok(answer.test(edited)&&answer.test(early))
assert.equal(edited.replace(answer,''),early.replace(answer,''))
const md=await createMarkdownRenderer(resolve('docs'),config.markdown,config.base)
const env={path:resolve(file),relativePath:file.slice(5),cleanUrls:true}
const render=async s=>md.renderAsync(s,{...env})
const normal=await render(edited)
const search=await renderForSearch(edited,{...env},md)
const ids=s=>[...s.matchAll(/<h[1-6][^>]+\bid="([^"]+)"/g)].map(m=>m[1])
const baseline=ids(await render(early))
assert.ok(baseline.length>2)
for(const html of [normal,search]){
  assert.deepEqual(ids(html),baseline)
  for(const phrase of ['原来的保存回执还在','unauthorized','退回连接表单','保存和重新读取是两次请求'])
    assert.ok(html.includes(phrase),phrase)
  assert.ok(!html.includes('katex-error'))
}
const report={pin:observed.pin,file,before:hash(prior),after:hash(current),normal:hash(normal),
  search:hash(search),headings:baseline.length,source:hash(src),evidence:hash(get('.json')),
  driver:hash(readFileSync(self))}
if(process.argv[2]==='--record')
  writeFileSync(sibling('-render.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'})
assert.deepEqual(report,JSON.parse(get('-render.json')))
console.log(report)
