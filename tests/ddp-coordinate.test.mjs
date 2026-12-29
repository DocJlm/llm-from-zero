import { readFileSync } from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'
import { coordinateName, coordinateValues } from '../docs/.vitepress/theme/utils/ddp-coordinate.mjs'
const record=JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/data/ddp-coordinate.json',import.meta.url)))

test('张量次序与 54 个字面初值对应，两种配置都独立初始化',()=>{
  assert.equal(coordinateName(23),'embedding.weight[5,3]')
  assert.equal(coordinateName(24),'head.weight[0,0]')
  assert.equal(coordinateName(53),'head.bias[5]')
  for(const label of ['A','B']){
    assert.equal(record[label].length,54)
    for(let j=0;j<54;j++){
      const x=(j%7-3)/16
      const {rows,reference,expected}=coordinateValues(record,label,j)
      assert.deepEqual(rows[0],[x,x+1/8])
      assert.deepEqual(rows[1],[x,x])
      assert.equal(rows[2][1],0)
      for(let r=0;r<2;r++){
        assert.ok(Math.abs(rows[3][r]-reference)<=1e-12+1e-10*Math.abs(reference))
        assert.ok(Math.abs(rows[4][r]-expected)<=1e-12+1e-10*Math.abs(expected))
        assert.ok(Math.abs(x-.1*rows[3][r]-rows[4][r])<1e-15)
      }
    }
  }
})
test('空 rank 同步后仍更新，未参与查表的嵌入行保持原值',()=>{
  const {rows}=coordinateValues(record,'B',53)
  assert.equal(rows[3][1].toFixed(8),'-0.22053598')
  assert.equal(rows[4][1].toFixed(8),'0.08455360')
  assert.deepEqual(coordinateValues(record,'B',0).rows[3],[0,0])
  assert.throws(()=>coordinateValues(record,'C',0),RangeError)
  for(const v of [-1,54,2.5])assert.throws(()=>coordinateName(v),RangeError)
})
