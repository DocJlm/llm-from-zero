import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { routeTop2 } from '../docs/.vitepress/theme/utils/mistral-early.mjs'

const read = name => JSON.parse(readFileSync('research/first-edition-review/'+name+'-20261227.json'))
const page = name => readFileSync('docs/zh-cn/models/'+name+'.md', 'utf8')
const close = (a,b) => assert.ok(Math.abs(a-b)<1e-5, [a,b].join(' / '))

test('Two-dimensional router projects to both CPU examples including the dropped mass', () => {
  const evidence = read('mixtral-selected')
  assert.equal(evidence.device,'cpu')
  assert.equal(evidence.checkpointLoaded,false)
  assert.deepEqual(evidence.trials.map(t=>t.tailExp),[.5,.25])
  for(const t of evidence.trials){
    assert.deepEqual(t.rowsReceived,[2,2,0,0,0,0,0,0])
    for(const [index,top] of [[3,1],[1,3]].entries()){
      const row = routeTop2([...top,...Array(6).fill(t.tailExp)].map(Math.log))
      assert.deepEqual(row.selected,t.selected[index])
      for(const [j,id] of row.selected.entries()) close(row.weights[id],t.weights[index][j])
      close(8*row.output[0]+4*row.output[1],t.actual[index])
      close(8*row.wrongOutput[0]+4*row.wrongOutput[1],t.withoutRenormalization[index])
    }
  }
})

test('K3 inline example separates ordinary text encoding from image placeholders', () => {
  const result = read('k3-segments')
  const doc = page('kimi-k3')
  assert.equal(result.trials.length,18)
  assert.equal(result.imageTokensEncoded,false)
  const indexed=result.trials.filter(r=>r.kind==='adjacent')
  assert.equal(indexed.filter(r=>r.changed).length,4)
  for(const row of indexed){
    const a=row.outputs.old, b=row.outputs.later
    assert.deepEqual(b.parts,[row.text])
    const same=result.trials.find(t=>t.kind==='plain'&&t.text===row.text)
    assert.deepEqual(same.outputs.old,b)
    assert.deepEqual(same.outputs.later,b)
    const image=result.trials.find(t=>t.kind==='image'&&t.text===row.text)
    assert.deepEqual(image.outputs.old.textIds,a.textIds)
    assert.deepEqual(image.outputs.later,image.outputs.old)
    assert.equal(image.outputs.old.parts[1],'[图1]')
    if(['北京','大模型','notebook','人工智能'].includes(row.text)){
      const format = t=>t.textIds.flat().join('，')
      assert.ok(doc.includes('| '+a.parts.join(' / ')+' | '+format(a)+' | '+format(b)+' |'))
    }
  }
})

test('Mistral date and character offsets remain tied to the explicit system prompt', () => {
  const report=read('three-chat-templates'), text=page('mistral-general-models')
  assert.equal(report.total,42)
  assert.equal(report.tokenized,false)
  for(const [i,row] of report.records.entries()){
    assert.equal(row.settingChangesPrompt,i!==0)
    for(const [j,original] of row.old.entries()){
      const current=row.later[j]
      assert.equal(current.day,original.day)
      assert.deepEqual(original.spans,[])
      if(current.explicit){
        assert.equal(current.hash,original.hash)
        assert.deepEqual(current.spans,i===0?[[55,60],[75,80]]:[[116,121],[136,141]])
        assert.ok(text.includes('第 '+current.spans.map(([l])=>l).join('、')+' 号字符'))
      }else{
        assert.deepEqual(original.dateCounts,[1,1,0,0])
        assert.deepEqual(current.dateCounts,[0,0,1,1])
      }
    }
  }
})

test('Only auto_map disappeared from the two compared Molmo3 configurations', () => {
  const receipt=read('model-texts'), entries=read('model-directories').records
  const i=entries.findIndex(r=>r.repo==='allenai/Molmo3-8B')
  const old=page('molmo-grounding')
  for(const name of ['config.json','processor_config.json']){
    assert.deepEqual(receipt.pairs[i+'/'+name].fields,['/auto_map'])
  }
  const gone=Object.entries(entries[i].differences).filter(([,v])=>v.status==='removed').map(([name])=>name)
  assert.deepEqual(gone,['configuration_molmo3.py','modeling_molmo3.py','processing_molmo3.py'])
  assert.ok(old.includes(entries[i].later+'/processor_config.json'))
})
