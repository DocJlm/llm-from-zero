import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { scorePaper, percentage, totalUnits, weightTicks } from '../docs/.vitepress/theme/utils/task-weights.mjs'

test('第 1401 课沿用两套纸面答案，正文引用可解析', () => {
  const url = new URL('../docs/zh-cn/course/14-evaluation-reliability/designing-task-evaluation.md',import.meta.url)
  const md = readFileSync(url,'utf8')
  assert.match(md,/甲通过数 \| 6 \| 1 \| 1/)
  assert.match(md,/乙通过数 \| 3 \| 2 \| 2/)
  const path = md.match(/import TaskWeights from '([^']+)'/)[1]
  assert.match(readFileSync(new URL(path,url),'utf8'), /scorePaper\(tick.value, missing.value\)/)
  assert.ok(md.includes('<TaskWeights />') && md.includes('{#task-weights}'))
})
test('逐题等权、三任务等权和相交点', () => {
  for (const [tick,weights,scores,verdict] of [
    [30,[180,90,90],[240,210],'甲领先'],
    [20,[120,120,120],[200,220],'乙领先'],
    [24,[144,108,108],[216,216],'两者同分']
  ]) {
    const r=scorePaper(tick,false)
    assert.deepEqual(r.weights,weights)
    assert.deepEqual(r.papers.map(p=>p.low),scores)
    assert.equal(r.verdict,verdict)
  }
})
test('逐一代入两人 T3 各过 0 到 3 题的所有情况，按最坏情况判断名次', () => {
  assert.equal(weightTicks,60)
  assert.equal(totalUnits,360)
  for (let t=0;t<=weightTicks;t++){
    const result=scorePaper(t,true)
    const full=scorePaper(t,false)
    const [a,b]=result.papers
    const cases=[]
    for (let i=0;i<=3;i++) for (let j=0;j<=3;j++) {
      const x=6*t+(1+i)*(60-t), y=3*t+(2+j)*(60-t)
      assert.ok(a.low<=x && x<=a.high && b.low<=y && y<=b.high)
      cases.push(x-y)
      if(i===1 && j===2) assert.deepEqual(full.papers.map(p=>p.low),[x,y])
    }
    assert.equal(a.low-b.high,Math.min(...cases))
    assert.equal(a.high-b.low,Math.max(...cases))
    assert.equal(result.verdict,t>=35?'甲领先':'还无法排定名次')
    assert.equal(full.verdict,t>24?'甲领先':t===24?'两者同分':'乙领先')
    assert.equal(result.weights.reduce((x,y)=>x+y),360)
    assert.ok(full.papers.every(row=>row.high===row.low))
  }
})
test('未测的分值上界与固定权重下的零分分开表达', () => {
  assert.deepEqual(scorePaper(36,true).papers.map(p=>p.label),['66.67% – 86.67%','43.33% – 63.33%'])
  assert.deepEqual(scorePaper(60,true).papers.map(p=>p.label),['100%','50%'])
  assert.equal(percentage(0),'0%')
})
test('刻度和缺测开关必须取有效值', () => {
  for (const x of [-1,61,.2,Infinity,NaN,'30']) assert.throws(()=>scorePaper(x,false),RangeError)
  assert.throws(()=>scorePaper(30,1),RangeError)
})
