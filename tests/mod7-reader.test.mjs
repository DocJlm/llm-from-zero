import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { observe } from '../docs/.vitepress/theme/utils/mod7-reader.mjs'

const read = path => JSON.parse(readFileSync(path, 'utf8'))
const { questions, seeds } = read('docs/.vitepress/theme/data/mod7-test.json')
const lab = 'labs/29-gpt-early/mod7'
const plan = read(lab+'/frozen/plan.json')

test('Every displayed mod-7 prediction matches its original test logits and input', () => {
  assert.equal(questions.length,42)
  assert.deepEqual(seeds,plan.seeds)
  let count=0
  for (const [i,seed] of seeds.entries()) {
    const rows=read(lab+'/reference/'+seed+'/scores.json')
    for (const [mode,k,split,a,b,q,ids,y,scores] of rows) {
      if (split!=='test') continue
      const question=questions.find(x=>x.a===a && x.b===b && x.q===q)
      assert.ok(question)
      assert.deepEqual(question.cases[mode+k].ids,ids)
      assert.equal(question.answer,(a*q+b)%7)
      const result=observe(question,k,mode)
      assert.equal(result.remaining.length,7-k)
      assert.ok(result.remaining.includes(y))
      assert.equal(result.responses[i].value,scores.indexOf(Math.max(...scores)))
      assert.equal(result.responses[i].hit,result.responses[i].value===y)
      assert.deepEqual(result.pairs.flatMap(([x,v])=>[x,v+7]).concat(q),ids)
      count++
    }
  }
  assert.equal(count,42*8*5)
})

test('The two 52-hit controls differ on individual questions',()=>{
  const totals=mode=>questions.reduce(([hits,changes],row)=>{
    const r=observe(row,4,mode)
    return [hits+r.hits,changes+r.changes]
  },[0,0])
  assert.deepEqual(totals('clean'),[60,0])
  assert.deepEqual(totals('reverse'),[52,40])
  assert.deepEqual(totals('rotate_y'),[52,34])
  assert.throws(()=>observe(questions[0],1,'reverse'))
  assert.throws(()=>observe(questions[0],3,'clean'))
  assert.throws(()=>observe(questions[0],4,'unknown'))
})
