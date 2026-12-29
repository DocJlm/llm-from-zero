import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { compareRanks } from '../docs/.vitepress/theme/utils/vector-evidence.mjs'
const data=JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/data/vector-evidence.json',import.meta.url)))
const get=(id,mode='learner')=>compareRanks(data.questions[id],mode)
test('pooling changes the position of the observation that answers Q04',()=>{
  assert.equal(get('Q04').hits[0].id,'T01')
  const mean=get('Q04','mean')
  assert.deepEqual(mean.support,['T01'])
  assert.equal(mean.hits[0].id,'T07')
  assert.equal(mean.hits[2].change,'下降 2 位')
  assert.equal(mean.hits[3].change,'新进前四')
})
test('identical sources keep separate identities after filtering',()=>{
  assert.equal(data.docs.T10,data.docs.T01)
  assert.ok(!get('Q01').hits.some(h=>h.id==='T10'))
  assert.ok(get('Q01','teacher').hits.some(h=>h.id==='T10'))
  assert.throws(()=>get('Q04','teacher'),RangeError)
})
test('four returned documents need not include a supported answer',()=>{
  assert.deepEqual(get('Q08').support,[])
  assert.throws(()=>get('Q08','mean'),RangeError)
  assert.match(get('Q06','lowercase').input,/gpu/)
  let count=0
  for(const [id,row] of Object.entries(data.questions)) for(const key of Object.keys(row.choices)){
    const {hits}=get(id,key)
    assert.equal(new Set(hits.map(h=>h.id)).size,4)
    assert.ok(hits.every((h,i)=>data.docs[h.id] && (!i || hits[i-1].score>=h.score)))
    count++
  }
  assert.equal(count,18)
})
