import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { createHash } from 'node:crypto'
import { pairScore, sharedPrefix } from '../docs/.vitepress/theme/utils/animal-prefixes.mjs'

const read = path => readFileSync(new URL('../' + path, import.meta.url))
const file = read('docs/.vitepress/theme/data/animal-prefixes.json')
const rows = JSON.parse(file)
const measured = JSON.parse(read('research/manifests/diy-prefix-pairs-20261226.json'))

test('the quiz hides the label at each measured next-token position', () => {
  assert.equal(createHash('sha256').update(file).digest('hex'), measured.data)
  assert.deepEqual(rows.map(pair => pair.map(s => s.word)), [['狗','狼'],['小狗','小狼'],['小狗','灰狼']])
  assert.deepEqual(rows.map(sharedPrefix), [true,true,false])
  rows.forEach((pair,i) => {
    const data = measured.rows[i]
    assert.deepEqual(pair.map(s=>s.label), ['A','B'])
    pair.forEach((sample,k) => {
      assert.equal(sample.ids.length - 1, data.label_logit_column_zero_based)
      assert.deepEqual([...sample.ids,sample.target,4], data.x[k])
      assert.equal(data.y[k][sample.ids.length - 1], sample.target)
      assert.deepEqual(sample.ids.slice(-3),[141,161,1])
    })
    assert.equal(data.forward.future_label_changes_preceding_scores, false)
    assert.equal(data.forward.unequal_scores === 0, sharedPrefix(pair))
  })
})

test('identical visible prefixes share a distribution even if a second slider used to exist', () => {
  for(const pair of rows.slice(0,2)) for(let p=0;p<=100;p++){
    const score = pairScore(pair,p,100-p)
    assert.deepEqual(score.correct,[p,100-p])
    assert.equal(score.mean,50)
    assert.equal(Number.isFinite(score.loss),p>0 && p<100)
    assert.equal(score.loss===Math.log(2), p===50)
    assert.ok(score.loss>=Math.log(2))
  }
})

test('different prefixes permit independent answers on every point of the percentage grid', () => {
  let unbounded = 0, total = 0
  for(let p=0;p<=100;p++) for(let q=0;q<=100;q++){
    const score=pairScore(rows[2],p,q)
    assert.deepEqual(score.correct,[p,100-q])
    assert.equal(score.mean,50+(p-q)/2)
    assert.equal(score.loss===0, p===100&&q===0)
    if(!Number.isFinite(score.loss)){
      unbounded++
      assert.equal(score.loss,Infinity)
      assert.ok(p===0||q===100)
    } else {
      assert.ok(Math.abs(score.loss+Math.log(p*(100-q)/10000)/2)<1e-12)
    }
    total++
  }
  assert.equal(total,measured.quiz.settings)
  assert.equal(unbounded,measured.quiz.zero_target_probability)
})

test('a differing length or ID breaks equality, and invalid percentages are rejected', () => {
  const sample=rows[0][0]
  assert.equal(sharedPrefix([sample,{ids:sample.ids.slice(0,-1)}]),false)
  assert.equal(sharedPrefix([sample,{ids:[...sample.ids,1]}]),false)
  assert.equal(sharedPrefix([sample,{ids:[1,141,161,149]}]),false)
  for(const x of [-1,101,NaN,Infinity,'50',0.2]) {
    assert.throws(()=>pairScore(rows[0],x,50), RangeError)
    assert.throws(()=>pairScore(rows[2],50,x), RangeError)
  }
})
