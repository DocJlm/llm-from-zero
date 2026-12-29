import test from 'node:test'
import assert from 'node:assert/strict'
import { blockHistory, locate } from '../docs/.vitepress/theme/utils/block-ownership.mjs'

test('用商和余数读槽，块里还有空格也不能读到 n', () => {
  const r={n:7,table:[4,1,6]}
  assert.deepEqual([0,2,3,6].map(i=>locate(r,i,3)),[[4,0],[4,2],[1,0],[6,0]])
  for(const n of [-1,7,2.5]) assert.throws(()=>locate(r,n,3),RangeError)
  assert.throws(()=>locate({n:3,table:[2]},2),RangeError)
})

test('按每张请求表重新数引用，逐槽核对历史，释放时不带走共享块', () => {
  const rows=blockHistory()
  assert.equal(rows.length,8)
  const paths={ A:['p0','p1','p2','x'], B:['p0','p1','p2','y'], C:['c0','c1'] }
  for(const row of rows){
    const counts=[0,0,0,0]
    for(const r of row.requests){
      for(const i of r.table) counts[i]++
      assert.equal(r.table.length,Math.ceil(r.n/2))
      const data=Array.from({length:r.n},(_,j)=>{
        const [b,s]=locate(r,j)
        return row.blocks[b].slots[s]
      })
      assert.deepEqual(data,paths[r.name].slice(0,r.n))
      assert.throws(()=>locate(r,r.n),RangeError)
    }
    assert.deepEqual(row.blocks.map(x=>x.refs),counts)
  }
  assert.deepEqual(rows.map(r=>r.bytes),[160,160,240,240,320,320,240,0])
  assert.deepEqual(rows.map(r=>r.valid),[120,120,200,240,320,320,240,0])
  assert.deepEqual(rows[2].blocks[0].slots,['p2',null])
  assert.deepEqual(rows[3].blocks[1].slots,['p2','x'])
  assert.deepEqual(rows[6].blocks.map(b=>b.refs),[1,0,1,1])
  assert.deepEqual(rows[7].requests,[])
})

test('申请失败保留待处理项，不写 z，不覆盖其他分支', () => {
  const rows=blockHistory()
  for(const k of ['requests','blocks','bytes','valid']) assert.deepEqual(rows[4][k],rows[5][k])
  assert.equal(rows[5].requests[0].pending,'z')
  assert.deepEqual(rows[5].blocks[2].reads,['A 的位置 0、1','B 的位置 0、1'])
  assert.deepEqual(rows[5].blocks[0].slots,['p2','y'])
  assert.deepEqual(rows[6].blocks[1].slots,[null,null])
})
