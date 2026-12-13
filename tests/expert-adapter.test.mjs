import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { adapterPlan } from '../docs/.vitepress/theme/utils/expert-adapter.mjs'

const evidence = JSON.parse(readFileSync(new URL('../research/manifests/self-hunyuan-a13b-20261214.json',import.meta.url))).architecture

test('秩 8 全部安装的结果与固定记录一致', () => {
  const all = adapterPlan(8, 64)
  assert.equal(all.attention, evidence.attention_lora)
  assert.equal(all.branch, evidence.one_expert_per_layer_lora)
  assert.equal(all.total, evidence.total_lora)
  assert.equal(all.total + evidence.base, evidence.all_parameters)
  assert.equal(all.omitted, 0)
})

test('两次互不重合的选择仍然共享注意力和共享专家', () => {
  const one = adapterPlan(8, 8), two = adapterPlan(8, 16)
  assert.equal(one.total, evidence.hypothetical_nine)
  assert.equal(2*one.total-two.total, one.attention+one.branch)
  assert.equal(two.total, 100401152)
})

test('九个组合的范围与秩独立，未计入数补回总数', () => {
  for (const r of [4,8,16]) {
    for (const n of [8,16,64]) {
      const result = adapterPlan(r,n)
      assert.equal(result.experts,(n+1)*evidence.one_expert_per_layer_lora*r/8)
      assert.equal(result.attention,evidence.attention_lora*r/8)
      assert.equal(result.installed,evidence.total_lora*r/8)
      assert.equal(result.installed-result.total,(64-n)*result.branch)
    }
  }
})

test('不把共享分支混入路由专家数', () => {
  for (const [r,n] of [[0,8], [8,9], [8,65], [8,null], ['8',16], [8,Infinity]]) {
    assert.throws(() => adapterPlan(r,n), RangeError)
  }
})
