import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { boundarySteps, visibleSpace } from '../docs/.vitepress/theme/utils/answer-boundaries.mjs'

const read = name => JSON.parse(readFileSync(new URL(name,import.meta.url)))
const examples = read('../docs/.vitepress/theme/data/answer-boundaries.json')
const source = read('../research/manifests/cookbook-finetuning-20261213.json').tokenization.examples

test('七种边界均对回固定分词器输出', () => {
  assert.equal(examples.length,7)
  examples.forEach((e,i) => {
    for (const key of ['before','prefix','answer','answer_ids','together','decoded']) {
      assert.deepEqual(e[key],source[i][key])
    }
    const r = boundarySteps(e)
    assert.equal(r.stable,source[i].prefix_stable)
    assert.deepEqual(r.rows.filter(x=>x.counted).map(x=>x.id),source[i].after_naive_mask)
    assert.equal(r.rows.some(x=>x.role==='跨界'),!r.stable)
    if (r.stable) assert.equal(r.kept,e.answer)
  })
})

test('整段相同，空格的归属影响计分', () => {
  const [a,b] = examples.slice(2,4)
  assert.deepEqual(a.together,b.together)
  assert.equal(a.prefix+a.answer,b.prefix+b.answer)
  assert.equal(boundarySteps(a).kept,'')
  assert.equal(boundarySteps(b).kept,' red')
  assert.equal(visibleSpace(' red\n'),'␣red↵')
})

test('仅看标签非空会漏掉回答的第一个字母', () => {
  const r=boundarySteps(examples[6])
  assert.equal(r.kept,'o')
  assert.equal(r.rows.at(-2).role,'跨界')
  assert.equal(r.rows.at(-2).piece,' red')
  assert.deepEqual(examples.slice(0,2).map(x=>boundarySteps(x).kept),['','ing'])
})

test('示例文字、编号、解码不能错行', () => {
  assert.throws(()=>boundarySteps({...examples[0],answer:'s'}))
  assert.throws(()=>boundarySteps({...examples[3],together:[6573]}))
})
