import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
import test from 'node:test'
import {compareLimits,transitionsFor,eos} from '../docs/.vitepress/theme/utils/generation-limits.mjs'
const data=p=>JSON.parse(readFileSync(p,'utf8'))
const {evidence:{rows}}=data('research/first-edition-review/part16-instruction-record/lesson-observations.json')
const ids=data('docs/.vitepress/theme/data/visual-output-ids.json')
test('九十条请求只落入三个互斥的结束条件',()=>{
  assert.deepEqual(Object.values(transitionsFor(rows,ids)).map(group=>group.length),[43,14,33])
  assert.equal(new Set(rows.map(r=>r.group)).size,18)
  assert.ok(rows.every(r=>[16,64].every(k=>!r.outputs[k].success)))
})
test('显示字符串可不互为前缀，仍要逐个比较原始 ID',()=>{
  const row=rows.find(r=>r.id==='S02-Q2-base')
  const out=compareLimits(row,ids)
  assert.equal(out.kind,'extended')
  assert.deepEqual([out.shared,out.added],[16,5])
  assert.equal(out.ids[64].at(-1),eos)
  assert.ok(!row.outputs[64].raw.startsWith(row.outputs[16].raw))
  assert.equal(row.outputs[64].state,'invalid')
})
test('重复 ID、错前缀、错误终止原因与越界长度会中止比较',()=>{
  assert.throws(()=>transitionsFor([rows[0],...rows.slice(0,-1)],ids),/registry/)
  const row=rows[0],original=ids[row.id]
  const withShort=a=>compareLimits(row,{[row.id]:{...original,16:a}})
  assert.throws(()=>withShort([1,30,eos]),/prefix/)
  assert.throws(()=>withShort([9230,30,1]),/termination/)
  assert.throws(()=>withShort([eos]),/count/)
})
test('恰好在最后一位生成结束标记依然是正常结束',()=>{
  const row={id:'sample',outputs:{16:{tokens:16,finish:'eos',state:'ok'},64:{tokens:16,finish:'eos',state:'ok'}}}
  const tokens=[...Array(15).fill(5),eos]
  assert.equal(compareLimits(row,{sample:{16:tokens,64:tokens}}).kind,'both')
})
