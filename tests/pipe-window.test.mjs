import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { windowState } from '../docs/.vitepress/theme/utils/pipe-window.mjs'
const receipt=JSON.parse(readFileSync('research/first-edition-review/part16-playback-replay-20261230-pipe.json','utf8'))
test('两个进程中只有一个为空时仍然归并，全部为空时跳过',()=>{
  const cases=receipt.windows.map(windowState)
  assert.deepEqual(cases.map(c=>c.action),['两项都计，更新一次','只计主损失，仍更新','跳过本窗'])
  assert.deepEqual(cases[1].workers,['参与计算','送出零梯度'])
  assert.deepEqual(cases[2].workers,['一起跳过','一起跳过'])
  assert.equal(receipt.windows[1].local_max[1],0)
  assert.equal(receipt.updates,2)
  assert.equal(receipt.exact_resume,true)
  assert.equal(receipt.ddp,false)
})
test('保存的输入和下载脚本都与本次运行相符',()=>{
  const names={driver:'training_pipe.py',inputs:'training-inputs-v1.json',probe:'training_probe.py'}
  for(const [k,file] of Object.entries(names)){
    const data=readFileSync('labs/106-speech-generation/'+file)
    assert.equal(createHash('sha256').update(data).digest('hex'),receipt.identity[k])
  }
})
test('错误总数或错误的跳过标志不能展示为有效演示',()=>{
  const row=receipt.windows[1]
  assert.throws(()=>windowState({...row,global_counts:[1,1]}),/wrong global/)
  assert.throws(()=>windowState({...row,skipped:true}),/wrong update/)
})
