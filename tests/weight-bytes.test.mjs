import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { storageTotals } from '../docs/.vitepress/theme/utils/weight-bytes.mjs'

const read = file => JSON.parse(readFileSync(new URL('../'+file, import.meta.url)))
const data = read('docs/.vitepress/theme/data/music3-weights.json')
const audit = read('research/first-edition-review/music3-model-inventory.json')
const manifest = read('research/manifests/music3-model-headers-20261209.json')
const rows = data.components

test('storage ledger matches all 32 subsets of independently recorded file sizes',()=>{
  assert.equal(data.revision,manifest.revision)
  assert.deepEqual(rows,audit.components)
  assert.equal(rows.length,5)
  for(let mask=0;mask<32;mask++){
    const keys = rows.filter((_,i)=>mask&(1<<i)).map(r=>r.key)
    const group = manifest.files.filter(f=>keys.includes(f.name.split('/')[0]))
    const result = storageTotals(rows,keys)
    assert.equal(result.files,group.length)
    assert.equal(result.bytes,group.reduce((n,r)=>n+r.file_bytes,0))
    assert.equal(result.header,group.reduce((n,r)=>n+r.header_bytes,0))
    assert.equal(result.payload,result.f32+result.bf16)
    assert.equal(result.twoBytes,result.bf16+result.f32/2)
  }
  const full = storageTotals(rows,rows.map(r=>r.key))
  assert.equal(full.tensors,1012)
  assert.equal(full.elements,11741745387)
  assert.equal(full.bytes,28506091948)
  assert.equal(full.twoBytes,23483490774)
  assert.equal(storageTotals(rows,['transformer']).elements,audit.metadata.total)
  assert.equal(storageTotals(rows,['language_model']).elements,8584475648)
})

test('inventory rejects duplicate selections, missing keys and invalid counts',()=>{
  const key=rows[0].key
  for (const ids of [[key,key],['missing']]) assert.throws(()=>storageTotals(rows,ids),RangeError)
  assert.throws(()=>storageTotals([rows[0],rows[0]],[key]),RangeError)
  for (const change of [{dtype:'F32'},{header:-1},{payload:0},{elements:1.5},{files:NaN},{header:Number.MAX_SAFE_INTEGER}]) {
    assert.throws(()=>storageTotals([{...rows[0],...change}],[key]), RangeError)
  }
})
