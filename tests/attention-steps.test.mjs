import test from 'node:test'
import assert from 'node:assert/strict'
import { attentionSteps } from '../docs/.vitepress/theme/utils/attention-steps.mjs'

test('尾块换尺度与反向遍历的空块',()=>{
  const [a,b,c]=attentionSteps(4,'wide')
  assert.equal(a.state,null)
  assert.deepEqual(b.use,[3,4])
  assert.deepEqual(c.keys,[6])
  assert.ok(Math.abs(c.alpha-Math.exp(-1/Math.sqrt(2)))<1e-14)
  assert.equal(c.beta,1)
  const rev=attentionSteps(4,'reverse')
  assert.deepEqual(rev[2].state,rev[1].state)
  assert.equal(rev[2].alpha,null)
  assert.deepEqual(rev[0].output,[3,1])
})
test('对照三种遍历、五个查询和空行',()=>{
  const legal=[[0],[0,1],[],[3,4],[3,4,6]]
  for (const mode of ['wide','reverse','narrow']) {
    for(const [i,expected] of legal.entries()) {
      const trace=attentionSteps(i,mode)
      assert.deepEqual(trace.flatMap(t=>t.use).sort(),expected)
      assert.deepEqual(trace.flatMap(t=>t.keys).sort(),[0,1,2,3,4,5,6])
      const end=trace.at(-1)
      if (!expected.length) {
        assert.equal(end.output,null)
        assert.equal(end.state,null)
      } else {
        const ref=attentionSteps(i,'wide').at(-1)
        end.output.forEach((v,j)=>assert.ok(Math.abs(v-ref.output[j])<1e-12))
      }
    }
  }
  assert.throws(()=>attentionSteps(5,'wide'),RangeError)
  assert.throws(()=>attentionSteps(2,'random'),RangeError)
})
