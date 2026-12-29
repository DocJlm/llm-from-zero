import { rankGroup } from '../docs/.vitepress/theme/utils/rank-groups.mjs'
import assert from 'node:assert/strict'
import test from 'node:test'

test('rank 5 所属的四种组',()=>{
  assert.deepEqual(rankGroup(5,'TP').here,[1,0,1])
  assert.deepEqual(rankGroup(5,'TP').members,[4,5])
  assert.deepEqual(rankGroup(5,'CP').members,[5,7])
  assert.deepEqual(rankGroup(5,'DP').members,[1,5])
  assert.deepEqual(rankGroup(5,'DP+CP').members,[1,3,5,7])
})
test('在每种分组下，八个 rank 被划成互不相交的组',()=>{
  for(const axis of ['TP','CP','DP','DP+CP']){
    const groups = new Set()
    for(let rank=0;rank<8;rank++){
      const {here:[t,c,d],members}=rankGroup(rank,axis)
      assert.equal(t+2*c+4*d,rank)
      assert.ok(members.includes(rank))
      for(const m of members)assert.deepEqual(rankGroup(m,axis).members,members)
      groups.add(members.join())
    }
    assert.equal(groups.size,axis==='DP+CP'?2:4)
  }
  for(const args of [[8,'CP'],[-1,'TP'],[1,'SP'],[1,'constructor']])
    assert.throws(()=>rankGroup(...args),RangeError)
})
