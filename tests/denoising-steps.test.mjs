import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { createMarkdownRenderer } from 'vitepress'
import config from '../docs/.vitepress/config.mjs'
import { replayStep } from '../docs/.vitepress/theme/utils/denoising-steps.mjs'

const read = path => readFileSync(new URL('../' + path, import.meta.url), 'utf8')
const data = JSON.parse(read('docs/.vitepress/theme/data/denoising-steps.json'))
const lab = JSON.parse(read('research/first-edition-review/part09e-goals-20261229-labs.json'))

test('linear and KDA states: all partitions preserve the fixed output, clearing at padding can hide an error',()=>{
  assert.equal(lab.linear.plans.length,7)
  assert(lab.linear.plans.every(v=>v.count===32&&Math.max(...v.errors)<2e-16))
  assert.equal(lab.linear.restored.length,10)
  assert.deepEqual(lab.linear.reset[0],[1,1,2])
  assert.deepEqual(lab.linear.normal[0],[10/12,19/12,16/12])
  assert.deepEqual(lab.linear.reset.slice(1),lab.linear.normal.slice(1))
})

test('the two SSD rows need different history after the third physical position',()=>{
  assert.equal(lab.ssd.count,64)
  assert(Math.max(...lab.ssd.worst)<1e-14)
  assert.deepEqual(lab.ssd.restored.map(s=>s.cut),[1,2,3,4,5,6])
  const [,a,b]=lab.ssd.restored
  assert.deepEqual(a.cleared,[0,0])
  assert.deepEqual(b.cleared,[0,.39375])
  assert.deepEqual(b.docs,[31,42])
  assert.deepEqual(b.counts,[2,1])
})

test('all four trajectories preserve the fixed suffix and reconstruct each next canvas and final display',()=>{
  assert.deepEqual(data,lab.cases)
  assert.deepEqual(data.variants.map(r=>r.index),[0,1,2,5])
  for(const v of data.variants) {
    let candidates=0
    for(const row of [0,1]) {
      let next=v.steps[0].before[row]
      for(const [i,s] of v.steps.entries()) {
        const {cells,count,accepted,display}=replayStep(data,v.index,i+1,row)
        assert.deepEqual(next,s.before[row])
        assert.equal(count,cells.filter(c=>c.before==='M').length)
        assert.equal(accepted,cells.filter(c=>c.state==='写入').length)
        assert.equal(accepted,s.budgets[row])
        assert.equal(cells.filter(c=>c.choice).length,count)
        for (const [j,c] of cells.entries()) {
          if(v.steps[0].before[row][j]!==5) assert.equal(c.after,v.steps[0].before[row][j])
          if(c.state==='待定') assert.equal(c.after,5)
        }
        candidates+=count
        next=cells.map(c=>c.after)
        if(i<3) assert.equal(display,null)
      }
      assert(!next.includes(5))
      const answer=next.filter((_,i)=>v.steps[0].before[row][i]===5)
      assert.deepEqual(answer.slice(0,answer.includes(4)?answer.indexOf(4):answer.length),v.display[row])
    }
    assert.equal(candidates,v.index===2?32:22)
    assert.equal(candidates,v.candidates)
  }
})

test('a pending B can become A, EOS does not stop the last model call, and an empty display is valid',()=>{
  const show=(k,n,r=0)=>replayStep(data,k,n,r)
  assert.deepEqual(show(0,1).cells[2],{before:'M',choice:'B',state:'待定',after:5})
  assert.deepEqual(show(0,2).cells[2],{before:'M',choice:'A',state:'写入',after:0})
  assert.equal(show(0,3).cells[3].after,4)
  assert.equal(show(0,4).cells[6].before,'M')
  assert.equal(show(0,4).display,'A A')
  assert.equal(show(2,4).display,'空串')
  assert.equal(show(2,1,1).accepted,0)
  assert.equal(show(0,4,1).count,0)
  for(const args of [[-1,1],[3,1],[1,5],[1,1,2],[0,1.5]]) assert.throws(()=>show(...args),RangeError)
})

test('only the stated oracle gives TV of 1/(2S) and each mask count gets a third',()=>{
  assert.equal(lab.diffusion.trajectories,11)
  for(let n=1;n<=16;n++) assert.equal(lab.diffusion.tv[n],'1/'+2*n)
  assert.equal((lab.diffusion.grouped.reduce((a,b)=>a+b)/3).toFixed(8),'1.66467838')
})

test('909 to 911 show the numbers and the new sections in article and search HTML',async()=>{
  const md=await createMarkdownRenderer(resolve('docs'), config.markdown, config.base)
  for (const [i,path] of Object.keys(lab.pages).entries()) {
    const raw=read(path)
    const env=()=>({relativePath:path.slice(5),cleanUrls:true})
    const tags=[['first-after-resume','three-readouts'],['ssd-first-cell','ssd-reset-cut'],['seven-subsets','same-reveal-step','four-denoising-rounds']][i]
    for (const html of [await md.renderAsync(raw,env()),await config.themeConfig.search.options._render(raw,env(),md)]) {
      assert(html.includes('katex-html')&&!html.includes('katex-error'))
      for (const tag of tags) assert.equal(html.split('id="'+tag+'"').length,2,tag)
      for (const value of [['0.666667','0.537883'],['0.39375','0.365'],['1.66467838','0.1943']][i]) assert(html.includes(value),value)
    }
  }
})
