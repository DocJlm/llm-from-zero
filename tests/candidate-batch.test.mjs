import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { candidateBatch, evidence } from '../docs/.vitepress/theme/utils/candidate-batch.mjs'

const close = (x, y, eps = 1e-10) => assert.ok(Math.abs(x-y) < eps, `${x} != ${y}`)
const load = name => JSON.parse(readFileSync(new URL('../labs/89-retrieval-vectors/'+name+'.json', import.meta.url)))

test('例题顺序、数字和可接受证据对回 Lab89，排除集合以外的 T10', () => {
  const q = load('queries').find(r => r.id === 'Q01')
  const docs = load('corpus').documents
  assert.deepEqual(evidence.map(r => r.id), ['T01','T03','T05','T02'])
  const facts = [/甲组训练记录.*次数为8，/, /甲组训练计划.*80次/, /甲组.*八回后停止/, /乙组.*80，/]
  for (const [i, row] of evidence.entries()) {
    assert.match(docs.find(r => r.doc_id === row.id).text, facts[i])
    assert.equal(q.supporting_documents_before_acl.includes(row.id), i===0 || i===2)
  }
})

test('每问只能看本批，第二批的标记不改变第一批的梯度', () => {
  for (const t of [1, .5]) {
    for (const n of [1, 2]) {
      const single = candidateBatch(n, false, t)
      assert.deepEqual(single, candidateBatch(n, true, t))
      assert.deepEqual(single.rows.map(r => r.group), n===1 ? [0,1,2,3] : [0,0,1,1])
      for (const r of single.rows.slice(n)) {
        assert.equal(r.gradient, null)
        assert.equal(r.share, null)
      }
    }
    const alone = candidateBatch(1, false, t)
    assert.equal(alone.rows[0].gradient, 0)
    assert.equal(alone.loss, 0)
    close(candidateBatch(2, false, t).loss, Math.log1p(Math.exp(-1/t)))
  }
})

test('固定内积，额外认可 T05 会反转导数并保留所有候选的概率', () => {
  const first = candidateBatch(4, false, 1)
  const both = candidateBatch(4, true, 1)
  assert.deepEqual(first.rows.map(r => r.share), both.rows.map(r => r.share))
  close(first.loss, 1.4401896985611953)
  close(both.loss, Math.log1p(Math.exp(-2)))
  close(both.mass, .8807970779778823)
  assert.ok(first.rows[2].gradient > 0 && both.rows[2].gradient < 0)
})

test('12 种设置逐项用中心差分核对行损失对未缩放内积的梯度', () => {
  for (const n of [1,2,4]) for (const both of [false,true]) for (const t of [1,.5]) {
    const view = candidateBatch(n, both, t)
    const f = (col, h) => {
      const x = [2,1,3,0].slice(0,n).map((s,i) => Math.exp((s+(i===col?h:0))/t))
      return -Math.log((x[0]+(both && n===4 ? x[2] : 0)) / x.reduce((a,b)=>a+b))
    }
    assert.equal(n*view.microbatches, 4)
    close(view.loss, f(0,0))
    const active = view.rows.filter(r => r.active)
    assert.equal(active.length,n)
    close(active.reduce((a,b)=>a+b.share,0),1)
    close(active.reduce((a,b)=>a+b.gradient,0),0)
    for (const [i,r] of active.entries()) close(r.gradient, (f(i,1e-5)-f(i,-1e-5))/2e-5,1e-8)
  }
})

test('候选集合和教学设置必须在展示范围内', () => {
  for (const args of [[3,true,1],[4,null,1],[1,true,0],[2,false,NaN]]) {
    assert.throws(()=>candidateBatch(...args), RangeError)
  }
})
