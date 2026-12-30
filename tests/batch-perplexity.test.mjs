import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {batchPerplexity, capacities} from '../docs/.vitepress/theme/utils/batch-perplexity.mjs'

const bytes=ext=>readFileSync(new URL('../research/reading/scaling-batch-20261230'+ext,import.meta.url))
const sha=raw=>createHash('sha256').update(raw).digest('hex')
const reference=JSON.parse(bytes('.json'))
const close=(x,y)=>assert.ok(Math.abs(x-y)<1e-10, x+' vs '+y)
// Match decimal JSON from the Python check, which represents integer floats with .0.
const decimal=value=>{
  const rounded=Number(value.toFixed(10))
  return Number.isInteger(rounded)?rounded.toFixed(1):String(rounded)
}

test('the 65 rows give the measured CPU scores for all 390 groupings',()=>{
  assert.equal(reference.program,sha(bytes('.py')))
  assert.deepEqual([...capacities],reference.sizes)
  const records=[],losses=Array(65).fill(Math.log(2))
  for (const n of capacities) {
    for(let i=1;i<=65;i++){
      const r=batchPerplexity(n,i)
      assert.equal(r.targets,8320)
      assert.equal(r.reference,3)
      assert.deepEqual(r.groups.flatMap(g=>Array.from({length:g.size},(_,k)=>g.first+k)),
        Array.from({length:65},(_,j)=>j+1))
      assert.equal(r.groups.filter(g=>g.hot).length,1)
      const items=losses.with(i-1,Math.log(32))
      const mean=xs=>xs.reduce((x,y)=>x+y,0)/xs.length
      const chunks=[]
      for(let j=0;j<items.length;j+=n)chunks.push(mean(items.slice(j,j+n)))
      close(r.byBatch,Math.exp(mean(chunks)))
      close(r.byTarget,Math.exp(mean(items)))
      close(r.byBatch,2**(1+4/r.batchDenominator))
      close(r.byTarget,2**(69/65))
      assert.equal(r.flipped,i===65&&[16,32,64].includes(n))
      assert.equal(r.active.number,Math.ceil(i/n))
      assert.equal(r.byTarget<r.reference,true)
      records.push('['+[n,i,r.active.size,r.groups.length,decimal(r.byBatch),decimal(r.byTarget)].join(',')+']')
    }
  }
  assert.equal(records.length,reference.cases)
  assert.equal(sha('['+records.join(',')+']'),reference.allCases)
})

test('equal-size batches preserve the same weight, while the last singleton can reverse the ranking',()=>{
  assert.equal(batchPerplexity(16,1).batchDenominator,80)
  assert.equal(batchPerplexity(16,65).batchDenominator,5)
  for (const size of [5,65]) {
    const {byTarget,byBatch,batchDenominator}=batchPerplexity(size,65)
    assert.equal(batchDenominator,65)
    close(byTarget,byBatch)
  }
  for (const bad of [0,66,4.1,'2',null,NaN,Infinity]) {
    assert.throws(()=>batchPerplexity(16,bad),RangeError)
    assert.throws(()=>batchPerplexity(bad,1),RangeError)
  }
})

test('training rows, updates and saved-point count stay distinct in the source example',()=>{
  const at=n=>reference.datasets.find(d=>d.ids===n)
  assert.equal(reference.trained,false)
  assert.deepEqual(reference.missing,{exception:'AttributeError',field:'vocab_size',written:false,length:40960})
  assert.equal(at(2561).train,15)
  assert.equal(at(2561).trainSteps,0)
  assert.equal(at(40960).totalSteps,105)
  assert.equal(at(40960).saves,0)
  assert.deepEqual(at(41216).validBatches,[16,16,16,16])
  assert.deepEqual(at(41217).validBatches,[16,16,16,16,1])
})
