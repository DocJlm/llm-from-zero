import {test} from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import {RELEASES,BUDGET_CASES,cacheAccount,budgetAccount,gib} from '../docs/.vitepress/theme/utils/chatglm-context.mjs'
const cpu=JSON.parse(fs.readFileSync(new URL('../labs/128-chatglm-context-budget/results/cpu-v2/report.json',import.meta.url)))
test('published release integers agree with retained CPU results at common and full lengths',()=>{
  for(const r of cpu.release_ledgers){
    assert.equal(cacheAccount(r.id).compactBytes,r.at_comparison_tokens_KV_bytes)
    assert.equal(cacheAccount(r.id,'full').compactBytes,r.full_declared_window_KV_bytes)
    assert.equal(gib(cacheAccount(r.id,'full').compactBytes),String(r.full_declared_window_KV_GiB))
  }
})
test('length and batch comparisons preserve the intended conditions',()=>{
  for(const r of RELEASES){
    const c=cacheAccount(r.id),half=cacheAccount(r.id,'half'),double=cacheAccount(r.id,'common',2)
    assert.equal(half.compactBytes*2,c.compactBytes);assert.equal(double.compactBytes,c.compactBytes*2)
    assert.equal(c.perQueryBytes/c.compactBytes,c.factor)
    assert.equal(c.mapping.length,32);assert.equal(new Set(c.mapping).size,r.kv_heads)
    for(let group=0;group<r.kv_heads;group++)assert.equal(c.mapping.filter(x=>x===group).length,32/r.kv_heads)
  }
})
test('1M differs by 2 at common length and 16 at both full windows',()=>{
  const a='glm-4-9b-chat',b='glm-4-9b-chat-1m'
  assert.equal(cacheAccount(b).compactBytes/cacheAccount(a).compactBytes,2)
  assert.equal(cacheAccount(b,'full').compactBytes/cacheAccount(a,'full').compactBytes,16)
})
test('all saved budget cases preserve both declaration outcomes',()=>{
  for(const c of BUDGET_CASES){
    const row=cpu.budget_cases.find(x=>x.id===c.id),out=budgetAccount(c.release,String(c.prompt_tokens),String(c.reserved_new_tokens))
    assert.equal(out.total,row.total_tokens);assert.equal(out.modelFits,row.fits_model_declaration);assert.equal(out.guardFits,row.fits_combined_declared_guard)
  }
})
test('blank or invalid edits never become a zero-token success',()=>{
  for(const s of ['', ' ', '-1','1.5','1e3','Infinity','16777217'])assert.equal(budgetAccount('glm-4-9b-chat',s,'256').valid,false)
  assert.equal(budgetAccount('glm-4-9b-chat','0','0').total,0)
  assert.equal(budgetAccount('glm-4-9b-chat','131072','1').modelFits,false)
  assert.equal(budgetAccount('glm-4-9b-chat','128000','0').guardFits,true)
  assert.equal(budgetAccount('glm-4-9b-chat','128001','0').guardRemaining,-1)
})
test('unknown conditions and unsupported tokenizer sentinels are not silently assumed',()=>{
  assert.throws(()=>cacheAccount('missing'));assert.throws(()=>cacheAccount('glm-4-9b','other'));assert.throws(()=>cacheAccount('glm-4-9b','common',true))
  assert.throws(()=>budgetAccount('chatglm3-6b','1','1'))
})
