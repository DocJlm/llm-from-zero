import assert from 'node:assert/strict'
import test from 'node:test'
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {mappings,pairs,rankGain} from '../docs/.vitepress/theme/utils/rank-gain.mjs'

const read = p => readFileSync(p,'utf8')
const hash = p => createHash('sha256').update(read(p)).digest('hex')
const base = 'research/reading/rank-gain-20261227'
const scores = JSON.parse(read(base+'.json'))
const lang = JSON.parse(read(base+'-miracl.json'))
const text = read('docs/zh-cn/course/15-applications/retrieval-answer-evaluation.md')
const paper = read('docs/zh-cn/papers/bge-m3.md')
const close = (a,b) => assert.ok(Math.abs(a-b)<1e-12,[a,b].join(' vs '))

test('NIST and both deployed exercises retain the measured version and scope', () => {
  for (const [suffix,key] of [['','program'],['-build','driver'],['-links','program'],['-miracl','program']]) {
    assert.equal(hash(base+suffix+'.py'), JSON.parse(read(base+suffix+'.json'))[key])
  }
  const build = JSON.parse(read(base+'-build.json'))
  assert.equal(scores.smoke,build.example)
  assert.equal(build.analysis,scores.program)
  assert.equal(build.commit,scores.native)
  assert.deepEqual(scores.checks.map(r=>r.compared),[96,96,96,1,36])
  assert.deepEqual(scores.checks.find(r=>r.label==='no_gain').first,['0.0000'])
  assert.equal(scores.tickets.length,12)
  assert.ok(text.includes('<RankGain />'))
  assert.ok(text.includes('二元') && text.includes('#binary-gain') && text.includes('#query-weights'))
})

test('All 24 orders at four cutoffs reproduce both Lab92 gains and the four exact linear ties', () => {
  const keys=Object.keys(scores.scores)
  assert.equal(keys.length,24)
  for (const k of [1,2,3,4]){
    const rows={}
    for (const order of keys) {
      rows[order]=mappings.map(({id,values})=>{
        const r=rankGain(order,id,k)
        if (id!=='binary') close(r.ndcg,scores.scores[order][k][id])
        else {
          const value = Array.from(order).slice(0,k).reduce((s,d,i)=>s+Number(d!=='D')/Math.log2(i+2),0)
          close(r.ndcg,value/[1,1+1/Math.log2(3),1.5+1/Math.log2(3),1.5+1/Math.log2(3)][k-1])
        }
        r.rows.forEach(({doc,gain,included,value,fraction},i)=>{
          assert.equal(doc,order[i])
          assert.equal(gain,values['ABCD'.indexOf(doc)])
          assert.equal(included,i<k)
          close(value,included ? gain/Math.log2(i+2):0)
          close(fraction,value/values[0])
        })
        return r.ndcg
      })
    }
    const counts={},sameSet=[]
    for(let i=0;i<keys.length;i++)for(let j=i+1;j<keys.length;j++){
      const a=keys[i],b=keys[j]
      const sign=n=>Math.abs(n)<1e-12?0:Math.sign(n)
      const [x,y]=rows[a].map((v,m)=>sign(v-rows[b][m]))
      const result=x*y<0?'opposite':x*y>0?'same':x===y?'bothTie':x?'expTie':'linearTie'
      counts[result]=(counts[result]||0)+1
      if(x*y<0&&[...a.slice(0,k)].sort().join('')===[...b.slice(0,k)].sort().join(''))sameSet.push([a,b])
    }
    assert.deepEqual(counts,scores.pairs[k].counts)
    assert.deepEqual(sameSet,scores.pairs[k].sameSetReversals)
    if(k===3) assert.deepEqual(sameSet,[pairs])
  }
  close(scores.transition,0.5/(1/Math.log2(3)-0.5))
  for (const [a,b,c] of [['AACD','linear',2],['CDAB','linear',0],['ABCD','different',3]])
    assert.throws(()=>rankGain(a,b,c),RangeError)
})

test('The five printed rows use 18 languages, 13495 distinct language-query pairs and not 130408 judgments',()=>{
  const table='research/bge-m3-v1/paper.json'
  assert.equal(hash(table),lang.table)
  const source=JSON.parse(read(table)).rows
  assert.deepEqual(lang.otherThanCard,['de','yo'])
  assert.equal(Object.keys(lang.stats).length,18)
  for (const item of Object.values(lang.stats)) {
    assert.equal(item.unique,item.topics)
    assert.equal(item.unique,item.judged)
    assert.equal(item.positive+item.negative,item.rows)
    assert.equal(item.rows,item.pairs)
    assert.equal(item.unmatchedTopics+item.unmatchedJudgments+item.empty,0)
  }
  for (const field of Object.keys(lang.total)) {
    assert.equal(Object.values(lang.stats).reduce((s,r)=>s+r[field],0),lang.total[field])
  }
  assert.equal(lang.total.unique,13495)
  assert.equal(lang.total.rows,130408)
  assert.equal(lang.methods.length,5)
  for (const r of lang.methods) {
    const raw=source.find(t=>t.method===r.method).scores
    assert.equal(Object.keys(raw).length,18)
    const avg=k=>Object.entries(raw).reduce((sum,[id,x])=>sum+Number(x)*(k?lang.stats[id][k]:1),0)/(k?lang.total[k]:18)
    close(avg(),Number(r.equal))
    close(avg('unique'),Number(r.weightedByQuery))
    close(avg('rows'),Number(r.weightedByJudgment))
    assert.ok(paper.includes('| '+r.method+' | '+avg().toFixed(2)+' | '+avg('unique').toFixed(2)+' |'))
  }
})
