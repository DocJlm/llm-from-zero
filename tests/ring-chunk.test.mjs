import test from 'node:test'
import assert from 'node:assert/strict'
import { ringChunk } from '../docs/.vitepress/theme/utils/ring-chunk.mjs'

test('每轮恰好四条边，每片经三次归约、三次转发',()=>{
  const walks=[0,1,2,3].map(ringChunk)
  const sums=[15,26,37,48]
  for (let i=0;i<6;i++){
    const round=walks.map(w=>w[i])
    assert.equal(new Set(round.map(r=>r.src)).size,4)
    for(const [chunk,r] of round.entries()){
      assert.equal(r.dst,(r.src+1)%4)
      const current=r.slots[r.dst]
      assert.equal(new Set(current.from).size,Math.min(4,i+2))
      assert.equal(current.value,r.reduce?r.old+r.send:r.send)
      if(i===2)assert.equal(r.dst,chunk)
      if(i>=2)assert.equal(current.value,sums[chunk])
      if(i===5)assert.ok(r.slots.every(slot=>slot.value===sums[chunk]))
    }
  }
})
test('片段 0 的中途数值不会被后面几轮改写',()=>{
  const steps=ringChunk(0)
  assert.deepEqual(steps.map(s=>s.slots[s.dst].value),[9,14,15,15,15,15])
  assert.deepEqual(steps[0].slots[2].from,[1,2])
  for(const n of [-1,4,1.5])assert.throws(()=>ringChunk(n),RangeError)
})
