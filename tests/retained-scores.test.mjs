import { readFileSync } from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'
import { mergeDetail,probeDetail } from '../docs/.vitepress/theme/utils/retained-scores.mjs'

const data = JSON.parse(readFileSync('docs/.vitepress/theme/data/retained-scores.json','utf8'))
const number = x => {const [a,b=1]=x.split('/').map(Number); return a/b}

test('All six TIES configurations recover each coordinate from retained deltas',()=>{
  assert.equal(data.cards.length,6)
  for(const row of data.cards) for(let i=0;i<9;i++){
    const {col,rows}=mergeDetail(data.cards,row.keep,row.scale,i)
    const values=rows.filter(v=>v.used).map(v=>number(v.value))
    const delta=values.length?values.reduce((x,y)=>x+y,0)/values.length:0
    assert.equal(number(col.delta),delta)
    assert.equal(number(col.weight),number(col.base)+number(row.scale)*delta)
  }
})
test('The two tied validation candidates disagree at coordinate 2',()=>{
  const a=mergeDetail(data.cards,3,'1/2',2)
  const b=mergeDetail(data.cards,6,'1/2',2)
  assert.deepEqual([a.col.weight,b.col.weight],['1/8','0'])
  assert.equal(b.col.n,0)
  assert.equal(a.card.target,b.card.target)
  assert.equal(a.card.retained,b.card.retained)
  assert.ok(a.card.ce>b.card.ce)
  assert.equal(mergeDetail(data.cards,3,'1/2',6).col.weight,'9/16')
})
test('Aggregate the old loss by positions, not equally by documents',()=>{
  for (const item of data.probe){
    const {record,row}=probeDetail(data.probe,item.split,item.stop,-1)
    const sum = fn=>record.docs.reduce((n,x)=>n+fn(x),0)
    for(const k of ['better','worse','count','same'])assert.equal(sum(x=>x[k]),row[k])
    for(const k of ['before','after'])assert.ok(Math.abs(sum(x=>x[k]*x.count)/row.count-row[k])<1e-12)
    if(item.stop===1)assert.equal(row.worse,row.count)
  }
  assert.deepEqual([1,2,3].map(s=>probeDetail(data.probe,'test',s,-1).row.better),[0,45,64])
  assert.equal(probeDetail(data.probe,'test',2,1).row.count,48)
})
test('Reject a missing coordinate or report',()=>{
  assert.throws(()=>mergeDetail(data.cards,3,'1/2',9))
  assert.throws(()=>probeDetail(data.probe,'test',2,4))
  assert.throws(()=>probeDetail(data.probe,'unknown',3,-1))
})
