import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readInput, skippedInputs } from './support/sparse-inputs.mjs'
import { createHash } from 'node:crypto'
import { edits,labels,facts,feedback } from '../docs/.vitepress/theme/utils/claim-edits.mjs'
const sparse=skippedInputs(["docs/public/labs/124-research-reporting/research-reporting-v2.zip","docs/public/labs/claim-edits/claim-edits.zip",
  "labs/124-research-reporting/evidence-v1"],()=>true)
const raw=p=>readInput(p,sparse)
const read=p=>JSON.parse(raw(p))
const sha=p=>createHash('sha256').update(raw(p)).digest('hex')
const prefix='research/first-edition-review/part17-lab124-'
const cases=read('docs/.vitepress/theme/data/claim-edits.json')
const pick=name=>cases.find(c=>c.example===name)
test('Lab124 browser variants, package and audit agree',()=>{
  const proof=read(prefix+'audit.json')
  assert.deepEqual(cases,proof.variations.examples)
  assert.equal(proof.audit,sha(prefix+'audit.py'))
  assert.equal(proof.variations.exercise,sha('labs/124-research-reporting/compare_claims.py'))
  assert.equal(proof.receipt.archive,sha('docs/public/labs/124-research-reporting/research-reporting-v2.zip'))
  const bundle=read(prefix+'bundle.json')
  assert.equal(sha(bundle.archive),bundle.sha256)
  for(const [k,h] of Object.entries(bundle.members))if(k!=='START.txt')assert.equal(h,sha(k))
  assert.equal(read(prefix+'preflight.json').same_reports,13)
})
test('Lab124 all predictions retain numeric scope',()=>{
  assert.deepEqual(cases.map(r=>r.example),Object.keys(edits))
  for(const r of cases){
    assert.equal(r.semantic_status,'not_evaluated')
    for(const check of r.checks)assert.ok(facts[check.fact])
    const status=!r.checks.length?'not_checked':r.checks.every(x=>x.matched)?'matched':'mismatch'
    assert.equal(status,r.numeric_status)
    for(const key of Object.keys(labels)){
      const a=feedback(r,key)
      assert.equal(a.same,key===status)
      assert.equal(a.status,labels[status])
      assert.ok(a.reason.length)
    }
  }
  assert.throws(()=>feedback(cases[0],'fabricated'),/unknown choice/)
})
test('Lab124 C06 and C12 share one probe, a matched probe is not a text judgment',()=>{
  const a=pick('original'),b=pick('original_shorter_list')
  assert.equal(a.checks.length,4)
  assert.deepEqual(b.checks,a.checks.slice(-1))
  for(const key of ['broader_claim','wrong_text_number']){
    assert.deepEqual(pick(key).checks,a.checks)
    assert.notEqual(pick(key).text,a.text)
  }
  assert.equal(pick('different_split').text,a.text)
  assert.notDeepEqual(pick('different_split').checks,a.checks)
  assert.equal(pick('fix_probe_only').text,pick('zero_as_rate').text)
  assert.deepEqual(pick('fix_probe_only').checks,pick('fix_both').checks)
  assert.equal(pick('boolean_as_integer').checks[1].actual,true)
  assert.equal(pick('boolean_as_integer').checks[1].expected,1)
})
