import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { ids,edges,length,locate } from '../docs/.vitepress/theme/utils/connector-slots.mjs'
const { rows }=JSON.parse(readFileSync('research/first-edition-review/part16-connector-record/llava/report.json','utf8'))
const pairs=rows.filter(r=>r.diagnostic)
test('两种处理方案与两种顺序都保留两段连续图块',()=>{
  assert.equal(pairs.length,4)
  for(const record of pairs){
    const hits=Array.from({length},(_,i)=>locate(record,i))
    assert.deepEqual(edges.map(i=>hits[i].slot),[-1,0,0,-1,-1,1,1,-1])
    assert.deepEqual(edges.map(i=>hits[i].token),[29871,32000,32000,29871,13,32000,32000,29871])
    for(let i=0;i<2;i++){
      const series=hits.filter(v=>v.slot===i)
      assert.equal(series.length,576)
      series.forEach((v,j)=>{
        assert.equal(v.patch,j)
        assert.equal(v.row*24+v.column,j)
        assert.equal(v.id,record.image_order[i])
        assert.equal(v.distances.indexOf(Math.min(...v.distances)),ids.indexOf(v.id))
      })
    }
  }
})
test('把单图比较固定成红圆在前，换序后仍按图而非列号取值',()=>{
  const [a,b]=pairs
  assert.deepEqual(locate(a,5).distances,locate(b,583).distances)
  assert.deepEqual(locate(a,583).distances,locate(b,5).distances)
  assert.notDeepEqual(locate(a,5).distances,locate(b,5).distances)
})
test('越界、缺图与错误的半开区间不会当作正常记录',()=>{
  for(const i of [-1,0.1,length,NaN])assert.throws(()=>locate(pairs[0],i),RangeError)
  for(const patch of [{image_order:[ids[0],ids[0]]},{span_ends_exclusive:[580,1159]}])
    assert.throws(()=>locate({...pairs[0],...patch},5),/layout/)
})
