import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { createMarkdownRenderer } from 'vitepress'
import config from '../docs/.vitepress/config.mjs'
import { xorWeights } from '../docs/.vitepress/theme/utils/xor-weights.mjs'

const read = p=>readFileSync(new URL('../'+p,import.meta.url),'utf8')
const evidence=JSON.parse(read('research/first-edition-review/part04-goals-20261229-cases.json'))
const catalog=JSON.parse(read('docs/.vitepress/theme/data/catalog.json'))
const path=n=>'zh-cn/'+catalog.find(c=>c.kind==='course'&&c.order===n).slug+'.md'

test('all 16 XOR rows match the CPU Linear layer before and after ReLU',()=>{
  assert.equal(evidence.weights.length,4)
  for(const c of evidence.weights){
    const {rows}=xorWeights(c.doubled,c.transposed)
    assert.deepEqual(rows.map(r=>r.input),[[0,0],[1,0],[0,1],[1,1]])
    assert.deepEqual(rows.map(r=>r.raw),c.raw)
    assert.deepEqual(rows.map(r=>r.hidden),c.hidden)
    assert.deepEqual(rows.map(r=>r.z),c.scores)
    assert.deepEqual(rows.filter(r=>!r.correct).map(r=>r.input),c.doubled&&c.transposed?[[1,1]]:[])
  }
})

test('scale cancellation, transposition and the zero boundary are independent checks',()=>{
  const first=xorWeights(false,false)
  assert.deepEqual(first,xorWeights(false,true))
  const scaled=xorWeights(true,false)
  assert.notDeepEqual(first.rows[2].hidden,scaled.rows[2].hidden)
  assert.deepEqual(scaled.rows.map(r=>r.z),first.rows.map(r=>r.z))
  const wrong=xorWeights(true,true).rows.at(-1)
  assert.deepEqual(wrong.raw,[-1,1])
  assert.equal(wrong.z,0)
  assert.equal(wrong.correct,false)
  assert.throws(()=>xorWeights(1,false),TypeError)
  assert.throws(()=>xorWeights(false,'false'),TypeError)
})

test('all Part IV lessons and the new cross-chapter targets render in both article and search',async()=>{
  const md=await createMarkdownRenderer(resolve('docs'),config.markdown,config.base)
  const targets={
    302:['match-by-id'],308:['two-predictions'],401:['transpose-trap'],402:['two-mismatches'],
    403:['shared-predictions'],404:['copy-directions'],405:['variance-vs-moment'],
    406:['read-regression-log'],407:['which-three'],408:['equal-axes'],409:['equal-budget'],
    410:['loader-seed'],411:['resume-randomness','choose-and-resume'],412:['which-weight'],
    413:['after-clear']
  }
  for(const [key,ids] of Object.entries(targets)){
    const relativePath=path(Number(key))
    const raw=read('docs/'+relativePath)
    const env=()=>({relativePath,cleanUrls:true})
    for(const html of [await md.renderAsync(raw,env()),await config.themeConfig.search.options._render(raw,env(),md)]){
      for(const id of ids)assert.equal(html.split('id="'+id+'"').length,2,key+' '+id)
      assert(!html.includes('katex-error'),key)
      if(key==='401')assert(html.includes('多转置一次'),key)
      if(key==='409')assert(html.includes('28.517102'),key)
    }
  }
})

test('the activation table and CSV excerpt reproduce the unrounded lab records',()=>{
  const report=evidence.regression
  assert.equal(report.history,100)
  const activation=read('docs/'+path(405)).replaceAll('−','-')
  for(const i of [0,1,6]){
    const [mean,variance,moment]=report.moments[i]
    assert(activation.includes([mean,moment,variance].map(n=>n.toFixed(6)).join(' | ')))
  }
  const step=read('docs/'+path(406))
  for(const r of report.head){
    assert(step.includes([r.step,r.loss,r.loss_after,r.weight_after,r.bias_after]
      .map(n=>Number(n.toFixed(6))).join(' | ')))
  }
  assert(step.includes(report.swapped.toFixed(6)))
})
