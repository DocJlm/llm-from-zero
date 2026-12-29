import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { createMarkdownRenderer } from 'vitepress'
import config from '../docs/.vitepress/config.mjs'
import { traceSources } from '../docs/.vitepress/theme/utils/hybrid-paths.mjs'

const read = path => readFileSync(new URL('../' + path, import.meta.url), 'utf8')
const data = JSON.parse(read('docs/.vitepress/theme/data/hybrid-paths.json'))
const lab = JSON.parse(read('research/first-edition-review/part09c-goals-20261229-labs.json'))

test('Lab44 all 343 position pairs agree with recorded nonzero gradients for the original fixed weights', () => {
  assert.deepEqual(data.cases,lab.cases)
  assert.equal(data.cases.length,7)
  for (const {pattern,group,bytes,gradient} of data.cases) {
    const slots = [...pattern].reduce((count,c)=>count+(c==='L'?3:7),0)
    assert.equal(bytes,32*slots)
    for (let t=0;t<7;t++) {
      const steps = traceSources(pattern,group,t)
      assert.equal(steps.length,pattern.length)
      assert.deepEqual(steps.map(s=>s.kind),[...pattern].reverse())
      const active = gradient[t].flatMap((g,i)=>g>0?[i]:[])
      assert.deepEqual(steps.at(-1).keys,active)
      for (const step of steps) {
        assert(step.keys.at(-1)===t)
        if (group==='isolated' && t>=3) assert(step.keys[0]>=3)
      }
    }
  }
  for (const args of [['GG','isolated',2],['GL','missing',2],['LL','single',7],['L','single',1],['GL','single',.5]]) {
    assert.throws(()=>traceSources(...args),RangeError)
  }
})

test('identical direct reads do not prove document isolation or numerical influence', () => {
  const final = group=>traceSources('GL',group,6).map(r=>r.keys)
  assert.deepEqual(final('isolated'),[[4,5,6],[3,4,5,6]])
  assert.deepEqual(final('leaking_global'),[[4,5,6],[0,1,2,3,4,5,6]])
  assert.deepEqual(traceSources('LLL','single',6).map(r=>r.keys),[[4,5,6],[2,3,4,5,6],[0,1,2,3,4,5,6]])
  assert.deepEqual(data.zeroGlobal,lab.checks.zeroGlobal)
  assert.deepEqual(data.zeroGlobal.map(v=>v!==0),[false,false,false,false,true,true,true])
  assert(data.cases.find(r=>r.pattern==='GL'&&r.group==='single').gradient[6][0]>.116)
})

test('the three MLA orders agree numerically but the matmul cost ordering changes with chunk size', () => {
  const rows=lab.paths.rows
  assert.deepEqual(rows.map(r=>r.flops),[5880,6408,6888,6664,5576,5320,6808,6152,6328])
  for (const r of rows) {
    assert.equal(r.cache,560)
    assert(r.outputError<2e-16 && r.gradientError<2e-15)
    assert.equal(r.flops-r.matmul,r.chunks.length===7&&r.mode!=='expanded'?24:0)
    assert.equal(r.flops,r.steps.reduce((n,t)=>n+t.matmul+2*t.unitProducts,0))
  }
  assert.equal(lab.paths.wrongDenominator.toFixed(6),'0.008029')
  assert.equal(lab.checks.evicted.toFixed(6),'0.001664')
})

test('905 and 906 preserve the new examples, formulas and search anchors in HTML',async()=>{
  const md=await createMarkdownRenderer(resolve('docs'), config.markdown, config.base)
  for (const [i,path] of Object.keys(lab.pages).entries()) {
    const raw=read(path)
    const env=()=>({relativePath:path.slice(5),cleanUrls:true})
    const tags=i?['follow-attention-path','zero-global-projection','two-cache-factors']:['two-latent-heads','mla-chunk-cost']
    for (const html of [await md.renderAsync(raw,env()),await config.themeConfig.search.options._render(raw,env(),md)]) {
      assert(html.includes('katex-html')&&!html.includes('katex-error'))
      for (const tag of tags) assert.equal(html.split('id="'+tag+'"').length,2)
      for (const value of i?['0.001664','0.149014','0.116855','2432']:['6,888','5,320','5,296','0.008029']) {
        assert(html.includes(value),value)
      }
    }
  }
})
