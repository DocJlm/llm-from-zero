import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { formatMagnitude, inspectUpdate } from '../docs/.vitepress/theme/utils/optimizer-objects.mjs'

const bytes = name=>readFileSync(new URL('../'+name,import.meta.url))
const hash = name=>createHash('sha256').update(bytes(name)).digest('hex')
const record = JSON.parse(bytes('docs/.vitepress/theme/data/optimizer-objects.json'))
const [keep,stale,rebuild] = record.trials

test('第 1004 课从当前目录能解析到实测组件',()=>{
  const article = new URL('../docs/zh-cn/course/10-finetuning/lora-low-rank-updates.md',import.meta.url)
  const text = readFileSync(article,'utf8')
  const path = text.match(/import OptimizerObjects from '([^']+)'/)[1]
  assert.deepEqual(readFileSync(new URL(path,article)),bytes('docs/.vitepress/theme/components/OptimizerObjects.vue'))
  assert.ok(text.includes('<OptimizerObjects />'))
})

test('记录来自同一组可重放的 CPU 程序，换矩阵两组的输入与梯度逐字节一致',()=>{
  assert.equal(record.source,hash('research/reading/self-internlm-20261214-optimizer.py'))
  assert.equal(record.driver,hash('research/first-edition-review/optimizer-objects.py'))
  assert.deepEqual(record.trials.map(r=>r.scenario),['keep','stale','rebuild'])
  assert.equal(stale.before,rebuild.before)
  assert.equal(stale.gradients,rebuild.gradients)
  assert.notEqual(stale.before,keep.before)
  assert.equal(record.learning_rate,.01)
})
test('切换第几层或投影时全模型计数不变，矩阵尺寸与分组查询一致',()=>{
  for (const [i,t] of record.trials.entries()) {
    for(const n of [0,1]) for(const p of 'qkvo'){
      const r = inspectUpdate(t,n,p)
      assert.deepEqual([r.tracked,r.nonzero,r.updated],[[16,16,16],[0,8,0],[16,8,8]][i])
      assert.deepEqual(r.pair.map(x=>x.size),['8 × 64', 'kv'.includes(p)?'4 × 8':'64 × 8'])
      assert.deepEqual(r.pair.map(x=>x.label),['A','B'])
    }
  }
})
test('同名重挂时非零梯度保留，旧优化器没有更新当前对象',()=>{
  for (const x of stale.rows){
    const y = rebuild.rows.find(r=>r.key===x.key)
    assert.equal(x.gradient,y.gradient)
    assert.equal(x.tracked,false)
    assert.equal(y.tracked,true)
    assert.equal(x.change,0)
    assert.equal(x.gradient>0,x.key.endsWith('B'))
    assert.ok(Math.abs(y.change-.01*y.gradient)<1e-8)
  }
})
test('显示极小的改动，不把非零舍成零',()=>{
  assert.equal(formatMagnitude(0),'0')
  assert.equal(formatMagnitude(.0045268107),'0.00453')
  assert.equal(formatMagnitude(.0000452681),'0.0000453')
  for(const t of record.trials) for(const x of t.rows)
    assert.equal(Number(formatMagnitude(x.change))>0,x.change>0)
  for (const v of [NaN,-1,Infinity]) assert.throws(()=>formatMagnitude(v))
  assert.throws(()=>inspectUpdate(keep,2,'o'))
  assert.throws(()=>inspectUpdate(stale,0,'m'))
  assert.throws(()=>inspectUpdate({rows:keep.rows.slice(1)},0,'q'))
})
