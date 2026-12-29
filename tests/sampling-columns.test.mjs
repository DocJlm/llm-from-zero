import test from 'node:test'
import assert from 'node:assert/strict'
import { columns } from '../docs/.vitepress/theme/utils/sampling-columns.mjs'
import { readFileSync } from 'node:fs'
const examples=JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/data/image-input-examples.json',import.meta.url),'utf8')).examples

test('读回 Lab97 已记录的第一行像素编号',()=>{
  for(const id of ['G08','G09']){
    const data=examples.find(q=>q.id===id)
    const first=data.stages.at(-1).samples[data.valid_output_box[1]]
    assert.deepEqual(columns(id).map(r=>r.original+1),first.map(pixel=>pixel[0]/10))
  }
})
test('列 3 的浮点累加与直接相乘不能互换',()=>{
  const data=columns('G09')
  assert.deepEqual(data.filter(r=>r.different).map(r=>r.x),[3])
  assert.equal(data[3].point,1.9999999999999998)
  assert.equal(data[3].ideal,2)
  assert.equal(data[3].ratio,'14/7')
  assert.equal(data[3].chosen,1)
  assert.deepEqual(columns('G08').map(r=>r.original),[0,0,1,1,2,2,3,3])
})
test('先镜像再定位',()=>{
  assert.deepEqual(columns('G12').map(r=>r.chosen),[1,3])
  assert.deepEqual(columns('G12').map(r=>r.original),[2,0])
  assert.throws(()=>columns('G00'))
})
