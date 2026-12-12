import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { compatibleRules, observe, pairedView } from '../docs/.vitepress/theme/utils/mod7-reader.mjs'

const read = path => JSON.parse(readFileSync(path, 'utf8'))
const { questions, seeds } = read('docs/.vitepress/theme/data/mod7-test.json')
const lab = 'labs/29-gpt-early/mod7'
const plan = read(lab+'/frozen/plan.json')
const paired = read('docs/.vitepress/theme/data/mod7-pairs.json')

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

test('visible pairs can be ambiguous, inconsistent or identify a second valid rule',()=>{
  const original=observe(questions[0],2,'clean')
  assert.deepEqual(original.visible,{counts:[42,6,1],rule:{a:5,b:2},outputs:[2],target:2})
  assert.deepEqual(observe(questions[0],2,'rotate_y').visible.rule,{a:2,b:0})
  assert.deepEqual(compatibleRules([[1,0],[1,1]],2).counts,[42,6,0])
  let both=0,reference=0,alternative=0,same=0,neither=0
  for (const q of questions) {
    for(const [mode,k] of plan.modes){
      const {visible,visibleHits,pairs,hits,responses}=observe(q,k,mode)
      const {counts,outputs,rule,target}=visible
      assert.equal(counts.length,k+1)
      assert.equal(counts[0],42)
      if(k<2){
        assert.equal(rule,null)
        assert.equal(outputs.length,7-k)
        assert.equal(visibleHits,null)
      } else if(mode!=='rotate_y'){
        assert.deepEqual(rule,{a:q.a,b:q.b})
        assert.equal(target,q.answer)
        assert.equal(visibleHits,hits)
      } else if(k===4) {
        assert.equal(counts.at(-1),0)
        assert.equal(rule,null)
        assert.equal(target,null)
        assert.equal(visibleHits,null)
      } else {
        const [u,v]=pairs.map(pair=>pair[0])
        assert.deepEqual(rule,{a:7-q.a,b:(q.b+q.a*(u+v))%7})
        assert.equal(target===q.answer,q.q===6)
        same+=Number(target===q.answer)
        reference+=hits
        alternative+=visibleHits
        both+=responses.filter(r=>r.hit && r.value===target).length
        neither+=responses.filter(r=>!r.hit && r.value!==target).length
      }
    }
  }
  assert.deepEqual([same,reference,alternative,both,neither],[6,42,33,5,140])
})

test('45 groups are all held-out two-way swaps and match all 900 saved predictions',()=>{
  const raw=read('labs/29-gpt-early/pairing/observed.json')
  const expected=read('labs/29-gpt-early/pairing/summary.json').paired
  assert.deepEqual(paired.seeds,seeds)
  assert.deepEqual(raw.results.map(r=>r.seed),seeds)
  const totals={}
  const distinct = new Set()
  for(const [i,g] of paired.groups.entries()){
    assert.ok(g.rules.every(t=>plan.test.some(([a,b])=>t[0]===a&&t[1]===b)))
    assert.notDeepEqual(g.rules[0],g.rules[1])
    assert.ok(!g.support.includes(g.q))
    assert.equal(g.predictions.length,5)
    for(const reverse of [false,true]){
      const view=pairedView(g,reverse)
      const {sides:[a,b],same,comparisons}=view
      assert.deepEqual(a.pairs.map(p=>p[0]),b.pairs.map(p=>p[0]))
      assert.deepEqual(a.pairs.map(p=>p[1]),b.pairs.map(p=>p[1]).reverse())
      assert.equal(same,a.target===b.target)
      for(const [s,side] of view.sides.entries()){
        const j=i*4+(reverse?2:0)+s
        const ids=[...side.pairs.flatMap(([x,y])=>[x,y+7]),g.q]
        assert.deepEqual(raw.ids[j],ids)
        distinct.add(ids.join(','))
        assert.equal(compatibleRules(side.pairs,g.q).target,side.target)
        for(const [n,r] of raw.results.entries()){
          assert.equal(r.logits[j].length,7)
          assert.equal(comparisons[n][s?'right':'left'],r.logits[j].indexOf(Math.max(...r.logits[j])))
        }
      }
      const c=totals[same?'same':'different']??={pairs:0,both:0,a_only:0,b_only:0,miss:0,swap_changes:0}
      for(const r of comparisons){
        c.pairs++
        c.swap_changes+=Number(r.changed)
        c[{两边都对:'both','只对 A':'a_only','只对 B':'b_only',两边都错:'miss'}[r.outcome]]++
      }
      assert.equal(view.both,comparisons.filter(r=>r.hitA&&r.hitB).length)
      assert.equal(view.changes,comparisons.filter(r=>r.left!==r.right).length)
    }
  }
  assert.equal(distinct.size,180)
  assert.equal(paired.groups.length,45)
  for(const [key,c] of Object.entries(totals)){
    for(const [k,v] of Object.entries(c))assert.equal(v,expected[key][k])
  }
  assert.equal(pairedView(paired.groups[12],false).both,2)
  assert.equal(pairedView(paired.groups[12],true).both,0)
})
