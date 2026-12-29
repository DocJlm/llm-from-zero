import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { priors, paths, splitPassage, passages } from '../docs/.vitepress/theme/utils/grounded-trace.mjs'

const cases = JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/data/grounded-trace.json', import.meta.url),'utf8'))

test('前缀后验和整句责任是两套条件', () => {
  const p = paths(0.6,false)
  assert.deepEqual([p.seq,p.token,p.posterior,p.conditional,p.responsibility,p.gradient],
    [0.12,0.2352,0.857143,0.214286,0.4,0.2])
  for (const w of priors) {
    const a=paths(w,true), b=paths(w,false)
    assert.equal(a.seq,a.token)
    assert.equal(a.posterior,a.responsibility)
    assert.equal(a.posterior,b.posterior)
    assert.ok(b.seq<b.token && b.gradient>0)
  }
  assert.throws(()=>paths(1,false))
  assert.throws(()=>paths(0.2,null))
})
test('高亮按码点，区分重复、重叠、跨行和未定位', () => {
  assert.deepEqual(splitPassage('🙂甲乙',{codepoints:[1,2],quote:'甲'}),['🙂','甲','乙'])
  for (const codepoints of [[-1,1],[0,0],[0,1],[1,3],[1.1,2]]) {
    assert.throws(()=>splitPassage('甲乙',{codepoints,quote:'乙'}))
  }
  assert.equal(passages(cases.F20)[0].parts[0].length,6)
  assert.equal(passages(cases.F24)[0].parts[0],'a')
  assert.ok(passages(cases.F51).some(p=>p.parts[1].includes('\n\n')))
  for (const row of Object.values(cases)) {
    const shown = passages(row)
    assert.deepEqual(shown.map(p=>p.parts.join('')),row.evidence.map(s=>s.text))
    assert.equal(shown.filter(p=>p.citation).length,row.citations.length)
  }
})
test('内容评阅不能从定位结果外推', () => {
  assert.equal(Object.keys(cases).length,16)
  assert.equal(Object.values(cases).filter(c=>c.review).length,10)
  assert.equal(cases.F03.response.claims[0].text,cases.F04.response.claims[0].text)
  for (const [id,context,cited] of [['F02',false,false],['F03',true,false],['F04',true,true]]) {
    const a=cases[id].review.claims[0]
    assert.deepEqual([a.provided_context_support,a.cited_evidence_support],[context,cited])
  }
  for (const id of ['F21','F29','F42']) {
    assert.deepEqual(cases[id].citations,[])
    assert.equal(cases[id].review,null)
  }
  assert.equal(cases.F06.review.claims.length,0)
  assert.equal(cases.F29.evidence.length,2)
})
