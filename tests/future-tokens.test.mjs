import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { createMarkdownRenderer } from 'vitepress'
import config from '../docs/.vitepress/config.mjs'
import { futureCell } from '../docs/.vitepress/theme/utils/future-tokens.mjs'

const read = path => readFileSync(new URL('../' + path, import.meta.url), 'utf8')
const data = JSON.parse(read('docs/.vitepress/theme/data/future-tokens.json'))
const lab = JSON.parse(read('research/first-edition-review/part09d-goals-20261229-labs.json'))

for (const mode of ['parallel','sequential']) {
  test(mode+' inputs and targets agree with all three offsets in both Lab49 rows', () => {
    assert.deepEqual(data,lab.cases)
    const counts=[0,0,0], active=[0,0,0], costs=[0,0,0]
    for(const line of [0,1]) for(let pos=0;pos<8;pos++) for(const offset of [1,2,3]){
      const c=futureCell(data,mode,line,pos,offset)
      const label=data.labels[line][pos][offset-1]
      assert.equal(c.active,data.active[mode][offset-1][line][pos])
      assert.equal(c.target,label===-100?null:pos+offset)
      assert.equal(c.roles[pos],'anchor')
      assert.equal(c.roles.filter(r=>r==='target').length,Number(label!==-100))
      if(c.active) active[offset-1]++
      if(mode==='parallel') assert.deepEqual(c.teacher,[])
      for (const t of c.teacher){
        assert.equal(mode,'sequential')
        assert.equal(data.docs[line][t],data.docs[line][pos])
        assert(t>pos&&t<pos+offset&&data.tokens[line][t]!==0)
      }
      if(label!==-100){
        assert(c.active)
        assert.equal(data.tokens[line][c.target],label)
        assert.equal(c.teacher.length,mode==='parallel'?0:offset-1)
        counts[offset-1]++
      }else assert.equal(c.coefficient,0)
      costs[offset-1]+=c.coefficient
    }
    assert.deepEqual(counts,[7,4,1])
    assert.deepEqual(active,mode==='parallel'?[10,10,10]:[10,7,4])
    assert.deepEqual(costs.map(v=>v.toFixed(2)),['1.00','0.10','0.10'])
  })
}

test('teacher token, ignored label, missing input and cross-document cases are distinct',()=>{
  const c=futureCell(data,'sequential',1,0,3)
  assert.deepEqual(c.teacher,[1,2])
  assert(c.active&&c.target===null)
  assert.equal(futureCell(data,'sequential',1,1,3).active,false)
  assert.equal(futureCell(data,'parallel',0,3,1).target,null)
  assert.equal(futureCell(data,'parallel',0,7,1).active,false)
  assert.equal(futureCell(data,'parallel',0,1,3).target,null)
  for (const args of [['other',0,0,1],['parallel',0,8,1],['parallel',2,0,1],['parallel',0,0,0]]) {
    assert.throws(()=>futureCell(data,...args),RangeError)
  }
})

test('v1 and v2 agree at the default alpha but the v1 group statistic does not track alpha',()=>{
  assert.deepEqual(lab.loads.drops,[240,240,240])
  assert.deepEqual(Object.values(lab.loads.losses).map(x=>x.toFixed(6)),['2.419196','2.436191','2.436980'])
  const [off,base,triple]=lab.alpha
  assert.equal(off.old,base.fixed)
  assert.equal(off.fixed,0)
  assert.equal(triple.old,base.fixed)
  assert(Math.abs(triple.fixed-3*base.fixed)<1e-15)
})

test('moving just one teacher vector affects only later predictions, with all targets fixed',()=>{
  assert(Object.values(lab.probe.parallel.perturb).flat().every(x=>x===0))
  assert.deepEqual(Object.values(lab.probe.sequential.perturb).map(row=>row.map(Number).map(x=>Number(x.toFixed(6)))),
    [[0,.076966,.027518],[0,0,.145946],[0,0,0],[0,0,0]])
  for(const mode of Object.values(lab.probe)){
    assert.deepEqual(mode.rows.map(r=>r.counts),[[5,3,1],[2,1,0]])
    const cost=mode.rows.reduce((acc,{sums:[a,b,c]})=>acc+a/7+b*.025+c*.1,0)
    assert(Math.abs(cost-mode.loss)<1e-14)
  }
})
test('907 and 908 preserve the new examples, formulas and search anchors in HTML',async()=>{
  const md=await createMarkdownRenderer(resolve('docs'), config.markdown, config.base)
  for (const [i,path] of Object.keys(lab.pages).entries()) {
    const raw=read(path)
    const env=()=>({relativePath:path.slice(5),cleanUrls:true})
    const tags=i?['one-offset-three','restore-offset-loss','perturb-teacher-input']:['which-row-overflows','change-router-alpha']
    for (const html of [await md.renderAsync(raw,env()),await config.themeConfig.search.options._render(raw,env(),md)]) {
      assert(html.includes('katex-html')&&!html.includes('katex-error'))
      for (const tag of tags) assert.equal(html.split('id="'+tag+'"').length,2)
      for (const value of i?['0.145946','1.832024','0.663995']:['2.419196','0.07041031','0.02347010']) {
        assert(html.includes(value),value)
      }
    }
  }
})
