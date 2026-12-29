import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { inspect, titles, layers, contrast } from '../docs/.vitepress/theme/utils/attempt-inspector.mjs'
const rows=JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/data/attempt-inspector.json',import.meta.url),'utf8'))
test('固定回答和重算都保留原件，拒绝后其余检查未执行',()=>{
  assert.deepEqual(Object.keys(rows).sort(),Object.keys(titles).sort())
  for(const row of Object.values(rows)){
    assert.equal(row.layers.length,Object.keys(layers).length)
    assert.equal(!!inspect(row),!row.draft)
    assert.match(row.sha256,/^[a-f0-9]{64}$/)
    assert.ok(row.sources.length)
  }
  assert.equal(Object.values(rows).filter(v=>v.draft).length,4)
  assert.equal(inspect(rows['receipt-bad-quote']).key,'citations')
  assert.equal(inspect(rows['receipt-missing-evidence']).key,'citations')
  assert.equal(inspect(rows['receipt-extra-command']).key,'schema')
})
test('重新摘录保留原来的失败',()=>{
  const bad=rows['receipt-duplicate-key']
  assert.deepEqual(inspect(bad),{key:'parse',code:'duplicate_json_key'})
  assert.equal(bad.size,81)
  assert.equal(rows.recompute.mode,'extract')
  assert.notEqual(rows.recompute.sha256,bad.sha256)
  assert.equal(rows.recompute.review,'not_applicable')
  const changed=structuredClone(bad)
  changed.layers[2][1]='passed'
  assert.throws(()=>inspect(changed))
})
test('同一段原话搭配相反主张时，不能从程序通过推断内容支持',()=>{
  assert.notEqual(contrast['receipt-supported'],contrast['receipt-contradicted'])
  for(const id of ['receipt-supported','receipt-contradicted']){
    assert.equal(inspect(rows[id]),null)
    assert.equal(rows[id].review,'unreviewed')
  }
})
