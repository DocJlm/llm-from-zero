import { test } from 'node:test'
import assert from 'node:assert/strict'
import { compareDraw } from '../docs/.vitepress/theme/utils/source-resample.mjs'
test('keep both copies and change only the final group', () => {
  assert.deepEqual(compareDraw([2,2,1]),{
    differences:'-1、-1、+1、0',count:4,total:-1,item:'-1/4',means:'-1、-1、1/2',group:'-1/2'
  })
  const t=compareDraw([2,2,3])
  assert.equal(t.item,'0')
  assert.equal(t.group,'-4/9')
})
test('all ordered triples count, even when some statistics coincide', () => {
  const all=[]
  for(let i=1;i<=3;i++) for(let j=1;j<=3;j++) for(let k=1;k<=3;k++) all.push(compareDraw([i,j,k]))
  assert.equal(all.filter(r=>r.item==='1/3').length,6)
  assert.equal(all.filter(r=>r.group==='1/18').length,6)
  assert.equal(all.filter(r=>r.item==='-1').length,1)
  assert.equal(Math.min(...all.map(r=>r.count)),3)
  assert.equal(Math.max(...all.map(r=>r.count)),9)
})
test('incomplete or invalid draws do not receive a score', () => {
  for (const v of [[1,,3],[2,2],[],[2,3,4],[0,1,2],null]) assert.throws(()=>compareDraw(v),RangeError)
})
