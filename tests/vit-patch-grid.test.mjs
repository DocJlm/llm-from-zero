import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {locate,intensity,atFraction} from '../docs/.vitepress/theme/utils/vit-patch-grid.mjs'
const records=JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/data/vit-patch-grid.json',import.meta.url),'utf8'))

test('矩形网格用宽度作行步长，CLS 另占一个位置',()=>{
  const square=locate(records['grid-224x224'],1,6,6)
  const rect=locate(records['grid-224x336'],1,6,6)
  const zero=locate(records['grid-neutral-patch-r6-c6'],1,6,6)
  assert.deepEqual([square.patch,square.position,square.length],[90,91,197])
  assert.deepEqual([rect.patch,rect.position,rect.length],[132,133,295])
  assert.deepEqual(square.x,[96,112])
  assert.deepEqual(rect.x,square.x)
  assert.equal(square.value,0.000909051)
  assert.equal(zero.value,0.0006521893)
})
test('两层的 CLS 自身和所有图像块加起来才是一行',()=>{
  assert.equal(Object.keys(records).length,7)
  for(const grid of Object.values(records)) for(const layer of [1,12]){
    const last=locate(grid,layer,grid.rows-1,grid.cols-1)
    assert.equal(last.position,grid.rows*grid.cols)
    assert.ok(Math.abs(last.sum+last.self-1)<2e-6)
    assert.ok(grid.layers[layer].slice(1).every(p=>p>=0&&p<0.1))
    for(const p of grid.layers[layer].slice(1))assert.equal(intensity(p),Number(intensity(p).toFixed(6)))
    assert.throws(()=>locate(grid,layer,grid.rows,0))
    assert.throws(()=>locate(grid,layer,0,grid.cols))
    assert.throws(()=>locate(grid,2,0,0))
  }
})
test('右边界和下边界仍落在最后一列和最后一行',()=>{
  assert.deepEqual([-.2,0,.5,1,1.1].map(p=>atFraction(p,14)),[0,0,7,13,13])
  assert.equal(atFraction(.5,21),10)
  assert.throws(()=>atFraction(NaN,14))
  assert.throws(()=>intensity(-1))
  assert.ok(intensity(1e-4)<intensity(1e-3))
})
