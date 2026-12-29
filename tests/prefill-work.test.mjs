import test from 'node:test'
import assert from 'node:assert/strict'
import { prefillWork } from '../docs/.vitepress/theme/utils/prefill-work.mjs'

test('四枚提示和三次选择，第三枚输出还没有进缓存', () => {
  assert.deepEqual(prefillWork(4,3), {
    old:5,length:6,total:7,input:[6,1],current:[21,6],rows:[15,6],
    linear:[53760,21504],attention:[5888,2688],head:3072,bytes:384
  })
})

test('累加每行实际可见的键，首轮不省，后续只加末行', () => {
  for (const p of [4,6]) {
    let full=0, cached=0
    for (let n=1;n<=6;n++) {
      const r=prefillWork(p,n)
      let pairs=0
      for(let row=1;row<=p+n-1;row++) pairs+=row
      full+=pairs
      cached+=n===1 ? pairs : p+n-1
      assert.deepEqual(r.attention,[full*128,cached*128])
      assert.deepEqual(r.linear,[n*p+n*(n-1)/2,p+n-1].map(x=>x*3584))
      assert.equal(r.input[1],n===1?p:1)
      assert.equal(r.bytes,64*(r.total-1))
    }
  }
})

test('区分 0 枚、首枚和题目以外的输入', () => {
  for (const args of [[5,2],[4,0],[4,7],[4,2.5],['4',3]]) assert.throws(()=>prefillWork(...args),RangeError)
})
