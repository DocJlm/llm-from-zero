import { readFileSync } from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'
import { coverage } from '../docs/.vitepress/theme/utils/budget-observations.mjs'
const {rows}=JSON.parse(readFileSync('research/first-edition-review/part16-connector-record/budget-answers.json','utf8'))
test('48 份输入里只有最低预算的两份留有生成记录',()=>{
  for(const budget of [50176,200704,401408]){
    const observed=budget===50176?2:0
    assert.deepEqual(coverage(rows,budget),{planned:16,observed,pending:16-observed,truncated:0,exact:0})
  }
})
test('空回答与截断均保留，尚未运行的样本不进入回答分母',()=>{
  const items=[{answer:'',finish:'eos',score:{strict:false}},{answer:'A',finish:'length',score:{strict:false}},
    {answer:'X',finish:'eos',score:{strict:true}},{}]
  const samples=items.map((item,i)=>({id:String(i),outputs:[{budget:7,input:20,visual:6,...item}]}))
  assert.deepEqual(coverage(samples,7),{planned:4,observed:3,pending:1,truncated:1,exact:1})
})
test('输入缺档、重复问题和无终止记录的回答要报错',()=>{
  assert.throws(()=>coverage(rows,10),/one input/)
  assert.throws(()=>coverage([...rows,rows[0]],50176),/duplicate/)
  const copy=structuredClone(rows)
  delete copy[0].outputs[0].finish
  assert.throws(()=>coverage(copy,50176),/finish/)
})
