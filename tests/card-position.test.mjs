import {test} from 'node:test'
import assert from 'node:assert/strict'
import {cardPosition as card,cuts} from '../docs/.vitepress/theme/utils/card-position.mjs'

test('a complete card does not imply the final question survived',()=>{
  const a=card(3,false,224)
  assert.deepEqual([a.start,a.end,a.kept,a.question],[175,224,49,'没有读到'])
  assert.equal(card(1,false,104).kept,48)
  assert.equal(card(5,false,224).kept,0)
  assert.equal(card(5,false,320).kept,30)
  assert.equal(card(5,false,null).question,'完整')
})
test('changing the generation prompt only changes total length in this comparison',()=>{
  for(let pos=1;pos<=5;pos++) for(const limit of cuts){
    const a=card(pos,false,limit),b=card(pos,true,limit)
    assert.equal(a.n-b.n,4)
    assert.equal(a.start,b.start)
    assert.equal(a.kept,b.kept)
    assert.equal(a.order.indexOf('C01'),pos-1)
    assert.deepEqual(a.order.filter(x=>x!=='C01'),['D1','D2','D3','D4'])
  }
})
test('unknown configurations have no recorded numbers',()=>{
  for(const args of [[3,true,300],[3,null,320],[6,false,null]]) assert.throws(()=>card(...args),RangeError)
})
