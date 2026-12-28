import assert from 'node:assert/strict'
import { test } from 'node:test'
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { repairRates, outcomes, splitCards, f1Terms } from '../docs/.vitepress/theme/utils/evaluation-units.mjs'

const data = readFileSync('docs/.vitepress/theme/data/repair-weights.json')
const repositories = JSON.parse(data)
const cards = JSON.parse(readFileSync('labs/174-gallery-labels/labels.json'))
const close = (a, b) => assert.ok(Math.abs(a-b) < 1e-12, [a,b].join(' / '))
const runs = repositories.flatMap(row => ['both','bigOnly','smallOnly','neither'].flatMap(key =>
  Array.from({length:row[key]},()=>({ repo:row.repo, big:['both','bigOnly'].includes(key),
    small:['both','smallOnly'].includes(key) }))))

test('two frozen December submissions cover exactly the same 500 questions', () => {
  assert.equal(createHash('sha256').update(data).digest('hex'),'e69e25a2f797028b6689fa46850cc658d7fd541ce2d392c5ca227b21b6728e1e')
  assert.equal(new Set(runs.map(r=>r.repo)).size,12)
  assert.equal(runs.length,500)
  const all = repairRates(repositories)
  assert.equal(all.big.solved,269)
  assert.equal(all.small.solved,282)
  assert.equal(runs.filter(r=>r.big&&r.small).length,210)
  assert.equal(runs.filter(r=>r.big||r.small).length,341)
  close(all.big.repo,460063/842688)
  close(all.small.repo,376844191/716284800)
})

test('each omission reallocates equal repository mass over the retained questions', () => {
  const flips=[]
  for(const omit of ['',...repositories.map(r=>r.repo)]) {
    const panel=repairRates(repositories,omit)
    const examples=runs.filter(r=>r.repo!==omit)
    const weights=new Map()
    for(const r of examples) weights.set(r.repo,(weights.get(r.repo)??0)+1)
    assert.equal(panel.n,examples.length)
    assert.equal(panel.repositories.length,weights.size)
    for(const model of ['big','small']) {
      const solved=examples.filter(q=>q[model])
      close(panel[model].issue,solved.length/examples.length)
      close(panel[model].repo,solved.reduce((s,q)=>s+1/(weights.size*weights.get(q.repo)),0))
    }
    if(panel.big.repo<panel.small.repo)flips.push(omit)
    assert.ok(panel.big.issue<panel.small.issue)
  }
  assert.deepEqual(flips,['mwaskom/seaborn'])
  assert.throws(()=>repairRates(repositories,'unknown'),RangeError)
  assert.throws(()=>repairRates([repositories[0]],repositories[0].repo),RangeError)
})

function grade(key, cut, equal) {
  return cards.map(({id,logits,labels})=>{
    const [a,b]=logits[key].map(Math.exp)
    const isPositive=equal?a/(a+b)>=cut:a/(a+b)>cut
    const outcome = labels[key] ? (isPositive?'tp':'fn') : (isPositive?'fp':'tn')
    return {id,outcome}
  })
}

test('two cabinets preserve counts and the denominator of pooled F1 in all 16 settings',()=>{
  for(const q of ['made','room'])for(const t of [0.25,0.5,0.75,0.95])for(const eq of [false,true]){
    const rows=grade(q,t,eq)
    const full=outcomes(rows)
    const groups=splitCards(rows)
    for(const key of Object.keys(full)) assert.equal(groups[0].counts[key]+groups[1].counts[key],full[key])
    const positives=rows.filter(r=>['tp','fp'].includes(r.outcome)).length
    assert.deepEqual(f1Terms(full),[2*rows.filter(r=>r.outcome==='tp').length,3+positives])
    assert.deepEqual(splitCards(rows.slice().reverse()),groups)
  }
})

test('identical cabinet F1 values allow different pooled F1 and a zero denominator is separate',()=>{
  const pair=t=>splitCards(grade('made',t,true)).map(g=>f1Terms(g.counts))
  assert.deepEqual(pair(0.25),[[6,6],[0,2]])
  assert.deepEqual(pair(0.5),[[6,6],[0,1]])
  assert.deepEqual(pair(0.95),[[0,3],[0,0]])
  assert.throws(()=>outcomes([{outcome:'missing'}]),RangeError)
})
