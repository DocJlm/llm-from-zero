import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { compareAdam, gradients, times, betas, policies, epsilon, rate } from '../docs/.vitepress/theme/utils/adam-epsilon.mjs'

const bytes = path => readFileSync(new URL('../'+path, import.meta.url))
const run = JSON.parse(bytes('research/first-edition-review/adam-epsilon-20261230.json'))
const source = bytes('docs/zh-cn/course/04-neural-networks/optimizers-and-learning-rate.md').toString('utf8')
const near = (x,y) => assert.ok(Math.abs(x-y) < 2e-14, x+' differs from '+y)

test('第 409 课的小梯度反例与运行记录、原文入口一致', () => {
  assert.equal(createHash('sha256').update(bytes('research/first-edition-review/adam-epsilon-20261230.py')).digest('hex'),run.driver)
  assert.equal(run.torch,'2.8.0+cpu')
  assert.ok(run.maxAbsMapped<1e-13)
  assert.ok(source.includes(run.handoutRevision+'/cs336_assignment1_basics.pdf'))
  assert.ok(source.includes(run.handoutRevision+'/tests/test_optimizer.py#L7-L48'))
  assert.ok(source.includes('<AdamEpsilon />') && source.includes('{#adam-epsilon}'))
  assert.ok(bytes('docs/zh-cn/papers/ultrascale-pipeline.md').toString().includes('optimizers-and-learning-rate#adam-epsilon'))
  const l = run.linearFloat32
  assert.ok(l.closeWithAtol1eMinus4 && !l.exact)
  const diffs = l.pytorch.flat().map((v,i)=>Math.abs(v-l.handout.flat()[i]))
  assert.equal(Math.max(...diffs), l.maxAbs['1000'])
  assert.ok(l.maxAbs['1000']>0 && l.maxAbs['1000']<1e-4)
})

test('页面的 54 个组合与逐步更新的独立结果一致', () => {
  const positions = { same:'handout', first:'firstStepOnly', each:'adjusted' }
  let checked=0
  for (const g of gradients) for (const b of betas) for (const t of times) {
    const records=run.rows.filter(x=>x.beta2===b && x.step===t && x.gradient===g)
    assert.equal(records.length,1)
    const [row]=records
    for(const k of policies) {
      const r=compareAdam(g,t,b,k)
      near(r.torch,row.pytorch)
      near(r.other,row[positions[k]])
      near(r.q,row.q)
      near(r.difference,Math.abs(row.pytorch-row[positions[k]]))
      assert.ok(r.torch>0 && r.torch<rate && r.other>0 && r.other<rate)
      if (k==='each') near(r.effective/epsilon,1)
      checked++
    }
  }
  assert.equal(checked,54)
})

test('首步换算不适用于第十步，零梯度与反号也独立检查', () => {
  const first=compareAdam(1e-8,1,.99,'same')
  near(first.torch,.05)
  near(first.other,.1/11)
  near(compareAdam(1e-8,1,.99,'first').difference,0)
  assert.ok(compareAdam(1e-8,10,.99,'first').other>.075)
  assert.equal(run.rows.length,30)
  for(const b of betas) for(const t of times) {
    const at=g=>run.rows.find(r=>r.beta2===b && r.step===t && r.gradient===g)
    for(const k of ['pytorch','handout','adjusted','firstStepOnly']){
      near(at(0)[k],0)
      near(at(1e-8)[k],-at(-1e-8)[k])
    }
  }
})

test('越界的步数、二阶矩系数、小量策略与输入类型不进入展示', () => {
  for(const bad of [[0,1,.99,'same'],['2',1,.99,'each'],[2,0,.99,'same'],[2,1,1,'each'],[2,1,.99,'unexpected']]){
    assert.throws(()=>compareAdam(...bad),RangeError)
  }
})
