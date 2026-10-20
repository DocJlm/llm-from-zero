import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {claimView,coverageView,sameValue} from '../docs/.vitepress/theme/utils/research-reporting.mjs'
const data=JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/data/research-reporting-examples.json',import.meta.url)))
test('13 claim displays retain the original CLI result without semantic verdict',()=>{
  for(const saved of data.claims){const row=claimView(data,saved.id);assert.equal(row.numeric_status,saved.numeric_status);assert.equal(row.semantic_status,'not_evaluated')}
  assert.equal(data.claims.filter(r=>claimView(data,r.id).numeric_status==='matched').length,10)
  assert.deepEqual(data.claims.filter(r=>claimView(data,r.id).numeric_status==='mismatch').map(r=>r.id),['C07','C10'])
  assert.equal(claimView(data,'C13').numeric_status,'not_checked')
  assert.throws(()=>claimView(data,'C99'))
})
test('changing prose cannot masquerade as automatic semantic evaluation',()=>{
  const modified=structuredClone(data);modified.claims.find(r=>r.id==='C06').text+=' 因此普遍安全。'
  assert.deepEqual(claimView(modified,'C06').checks,claimView(data,'C06').checks)
  assert.equal(claimView(modified,'C06').semantic_status,'not_evaluated')
  assert.equal(claimView(data,'C06').numeric_status,claimView(data,'C12').numeric_status)
  assert.notEqual(claimView(data,'C06').author_review.label,claimView(data,'C12').author_review.label)
})
test('null, boolean and number remain different; nonfinite does not match',()=>{
  assert.equal(sameValue(null,0),false);assert.equal(sameValue(true,1),false)
  assert.equal(sameValue(null,null),true);assert.equal(sameValue(Infinity,Infinity),false)
  assert.equal(sameValue(11.11111111111111,100*(16/18-14/18)),true)
})
test('nine split and denominator views reconstruct every saved metric from paragraph IDs',()=>{
  for(const split of ['all','development','confirmation'])for(const metric of ['complete','micro','macro']){
    const view=coverageView(data,split,metric)
    for(const policy of ['atomic','adjacent']){
      const row=data.metrics.find(r=>r.split===split&&r.policy===policy),actual=view.totals[policy]
      assert.equal(actual.n,row.answerable);assert.equal(actual.full,row.all_required_count)
      assert.equal(actual.covered,row.covered_paragraphs);assert.equal(actual.required,row.required_paragraphs)
      assert.ok(Math.abs(actual.macro-row.coverage_macro)<1e-12)
    }
    assert.equal(view.modelAccuracy,null)
    assert.ok(view.unknown.every(r=>r.atomic.complete===null&&r.adjacent.complete===null))
  }
  assert.ok(Math.abs(coverageView(data).deltaPP-100*2/18)<1e-12)
  assert.ok(Math.abs(coverageView(data,'confirmation').deltaPP-100*2/12)<1e-12)
  assert.equal(coverageView(data,'all','micro').deltaPP,0)
  assert.equal(coverageView(data,'all','macro').deltaPP,0)
})
test('aggregate cancellation retains the four local changes and all missing-model rows',()=>{
  const view=coverageView(data)
  assert.deepEqual(view.answerable.filter(r=>r.atomic.covered!==r.adjacent.covered).map(r=>[r.parent,r.adjacent.covered-r.atomic.covered]),[['P01',-1],['P04',-1],['P05',1],['P06',1]])
  assert.equal(view.rows.length,24);assert.equal(view.unknown.length,6)
  assert.throws(()=>coverageView(data,'test'));assert.throws(()=>coverageView(data,'all','accuracy'))
})
test('display inputs are bound to the exact stored project files',()=>{
  for(const s of data.sources){const b=readFileSync(s.path);assert.equal(b.length,s.bytes);assert.equal(createHash('sha256').update(b).digest('hex'),s.sha256)}
  assert.equal(data.semantic_evaluation,false);assert.equal(data.model_results,null)
})
