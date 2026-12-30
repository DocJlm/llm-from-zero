import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'

const load = p => readFileSync(new URL('../' + p,import.meta.url),'utf8')
const lab = file => JSON.parse(load('labs/94-task-state/'+file+'.json'))
const data = JSON.parse(load('research/first-edition-review/message-visibility-20261228.json'))
const sha = text => createHash('sha256').update(text).digest('hex')
const find = (mode,note) => data.runs.find(r=>r.mode===mode && r.note===note)
const modes = ['full_history','lossy_summary','structured_state']
const prior = lab('contexts').find(x=>x.task_id==='TS01')
const corpus = JSON.parse(data.common[1].content).trusted_task_and_current_evidence
const source = lab('memories').find(x=>x.memory_id==='M01')

test('Lab94 新任务的三种写法使用同一份授权资料和同一个持有者',()=>{
  const path='labs/assistant-workbook/assistant-workbook.zip'
  const edition=JSON.parse(load('docs/.vitepress/application-versions.json')).find(row=>row.path===path)
  assert.equal(edition.previous,data.archive)
  assert.equal(edition.browserMember,'assistant-workbook/dist/browser-MIT.txt')
  assert.ok(load('docs/public/labs/archive-checksums.txt').split(/\r?\n/).includes(
    edition.current+'  '+path))
  assert.equal(data.setup,'N01')
  assert.equal(corpus.trusted_owner_id,'owner-A')
  assert.equal(corpus.task.task_id,'TS01')
  assert.deepEqual(corpus.allowed_evidence.map(d=>d.doc_id),['T01','T03','T05'])
  assert.deepEqual(corpus.allowed_evidence,lab('corpus').documents.filter(d=>['E01','E02','E04'].includes(d.evidence_id)))
  assert.deepEqual(data.history.full_history,prior.prior_history)
  assert.equal(JSON.parse(data.history.lossy_summary[0].content).authored_lossy_summary,prior.lossy_summary)
  const middle=JSON.parse(data.history.structured_state[0].content).structured_state
  assert.deepEqual(middle.authored_note,prior.structured_note)
  assert.deepEqual(middle.resolved_source_refs,corpus.allowed_evidence)
  assert.equal(middle.verified_application_state.phase,'ready')
  assert.deepEqual(data.revalidation,modes)
})

test('从组件实际显示的原文重算六份摘要，撤回笔记只改变末条中的记忆列表',()=>{
  assert.equal(data.runs.length,6)
  assert.equal(new Set(data.runs.map(x=>x.sha256)).size,6)
  for(const mode of modes){
    const kept=find(mode,'present'),removed=find(mode,'revoked')
    assert.equal(kept.bytes-removed.bytes,437)
    for(const entry of [kept,removed]){
      const messages=[...data.common,...data.history[mode],data.last[entry.note]]
      const text=JSON.stringify(messages)
      assert.equal(sha(text),entry.sha256)
      assert.equal(Buffer.byteLength(text),entry.bytes)
      assert.equal(messages.length,entry.count)
      assert.equal(entry.count,mode==='full_history'?5:4)
      assert.equal(text.includes('请先核对资料再保存'),mode==='full_history')
      assert.equal(text.includes(source.text),entry.note==='present')
      assert.ok(!text.includes('excluded_memory_reasons'))
      assert.ok(!text.includes(lab('memories').find(m=>m.memory_id==='M02').text))
    }
  }
  const tail=key=>JSON.parse(data.last[key].content).current_application_status_and_filtered_memories
  const a=tail('present'),b=tail('revoked')
  assert.deepEqual(a.filtered_memories,[source])
  assert.deepEqual(b,{...a,filtered_memories:[]})
  assert.equal(a.last_accepted_receipt,null)
  assert.equal(a.status.phase,'ready')
  assert.equal(a.status.counters.model_requests_started,0)
  assert.ok(find('structured_state','revoked').bytes>find('full_history','revoked').bytes)
  assert.equal(find('structured_state','present').bytes,6905)
  assert.equal(find('structured_state','present').bytes-find('full_history','present').bytes,1355)
})

test('第 1310 课区分访问地址和监听范围，第 1512 课保留输入与模型回答的界限',()=>{
  const service=load('docs/zh-cn/course/13-inference-deployment/model-service.md')
  assert.ok(service.includes('127.0.0.1:18000')&&service.includes('127.0.0.1:8000'))
  assert.ok(service.includes('https://man.openbsd.org/ssh_config.5#GatewayPorts'))
  const page=load('docs/zh-cn/course/15-applications/task-state-and-memory.md')
  for(const s of ['<MessageVisibility />','{#screen-and-messages}','437 个 UTF-8 字节','练习没有请求模型','IMPLEMENTATION.md'])assert.ok(page.includes(s))
})
