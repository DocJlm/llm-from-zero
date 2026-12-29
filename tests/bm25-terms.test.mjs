import { test } from 'node:test'
import assert from 'node:assert/strict'
import { terms, lengths, scales, visibleStats, searchTerms } from '../docs/.vitepress/theme/utils/bm25-terms.mjs'
const scores=r=>r.ranked.map(d=>d.id+' '+d.score.toFixed(6))

test('the posting union and the unrounded sum recover the main example',()=>{
  const r=searchTerms(['次数','更新','更新'],1.2,.75)
  assert.deepEqual(r.postings.map(x=>x.df),[3,2])
  assert.deepEqual(scores(r),['D1 1.215584','D2 1.133093','D4 0.313874'])
  assert.equal(r.ranked[0].pieces.reduce((v,p)=>v+Number(p.value.toFixed(6)),0).toFixed(6),'1.215583')
})
test('zero k1 removes repetition and length effects; zero b leaves repetition',()=>{
  for(const b of lengths) {
    const rows=searchTerms(terms.slice(0,2),0,b).ranked
    assert.equal(rows[0].id,'D1')
    assert.equal(rows[0].score,rows[1].score)
  }
  assert.equal(searchTerms(terms.slice(0,2),1.2,0).ranked[0].id,'D2')
})
test('72 query and parameter combinations retain only documents with hits',()=>{
  for(let mask=0;mask<8;mask++) for(const k of scales) for(const b of lengths) {
    const r=searchTerms(terms.filter((_,i)=>mask&(1<<i)),k,b)
    const hits=new Set([...(mask&1?['D1','D2','D4']:[]),...(mask&2?['D1','D2']:[]),...(mask&4?['D3']:[])])
    assert.deepEqual(new Set(r.ranked.map(c=>c.id)),hits)
    assert.ok(r.ranked.every(c=>c.score>0&&c.pieces.every(p=>p.value>=0)))
  }
  assert.throws(()=>searchTerms(['未收录'],1.2,.75),RangeError)
})
test('statistics are calculated from visible documents before matching',()=>{
  assert.deepEqual(visibleStats('learner',true),visibleStats('learner',false))
  assert.deepEqual(scores(visibleStats('teacher',false)),['H 0.566580','P1 0.523548'])
  assert.deepEqual(scores(visibleStats('teacher',true)),['P1 1.233042'])
  assert.throws(()=>visibleStats('other',true),RangeError)
})
