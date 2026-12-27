import {test} from 'node:test'
import assert from 'node:assert/strict'
import {allocate} from '../docs/.vitepress/theme/utils/edge-budget.mjs'

const plans = {
  source: [[0,1],[0,2],[1,0],[1,2],[2,0],[2,1]],
  rounds: [[0,1],[1,2],[2,0],[0,2],[1,0],[2,1]],
  pairs: [[0,1],[1,0],[1,2],[2,1],[2,0],[0,2]]
}

test('every budget selects exactly the advertised arrows, with no return invented',()=>{
  for(const [mode,plan] of Object.entries(plans)) {
    for(let n=1;n<=6;n++) {
      const result=allocate(mode,n)
      const used=mode==='pairs'?2*Math.floor(n/2):n
      const matrix=Array.from({length:3},()=>[0,0,0])
      const expected=[[],[],[]]
      for(const [a,b] of plan.slice(0,used)){
        matrix[a][b]=1
        expected[a].push('ABC'[b])
      }
      assert.deepEqual(result.slots,plan.map(([a,b],i)=>({edge:'ABC'[a]+'ABC'[b],active:i<used})))
      assert.equal(result.used,used)
      assert.deepEqual(result.destinations,expected)
      assert.equal(result.covered,matrix.filter(row=>row.includes(1)).length)
      let twoWay=0,oneWay=0
      for(let i=0;i<3;i++)for(let j=0;j<i;j++){
        if(matrix[i][j] && matrix[j][i])twoWay++
        if(matrix[i][j] !== matrix[j][i])oneWay++
      }
      assert.equal(result.oneWay,oneWay)
      assert.equal(result.twoWay,twoWay)
      assert.equal(used,2*twoWay+oneWay)
      if(mode==='pairs')assert.equal(result.oneWay,0)
    }
  }
})

test('three of the fifteen four-arrow sets leave one club without a recommendation',()=>{
  let sets=0,missing=0,best=Infinity
  for(let bits=0;bits<64;bits++) {
    const kept=plans.source.filter((_,n)=>bits & (1<<n))
    const covered=new Set(kept.map(([from])=>from)).size
    if(kept.length===4){
      sets++
      if(covered<3)missing++
    }
    if(covered===3&&kept.every(([a,b])=>kept.some(([u,v])=>a===v&&b===u)))best=Math.min(best,kept.length)
  }
  assert.deepEqual([sets,missing,best],[15,3,4])
  assert.deepEqual(allocate('source',4).destinations,[['B','C'],['A','C'],[]])
  assert.deepEqual(allocate('rounds',4).destinations,[['B','C'],['C'],['A']])
  assert.deepEqual(allocate('pairs',4).destinations,[['B'],['A','C'],['B']])
})

test('unknown ordering and invalid limits cannot silently change the experiment',()=>{
  for(const mode of ['toString','__proto__','cycle'])assert.throws(()=>allocate(mode,4),RangeError)
  for(const n of [-1,0,7,2.5,NaN,'4'])assert.throws(()=>allocate('source',n),RangeError)
})
