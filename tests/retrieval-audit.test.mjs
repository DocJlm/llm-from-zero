import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { depths, explain, measure } from '../docs/.vitepress/theme/utils/retrieval-audit.mjs'

const data = JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/data/retrieval-audit.json',import.meta.url),'utf8'))

test('池覆盖、排名、装包和内容四种结果能独立变化', () => {
  const c = data.C01
  assert.equal(c.groups.rerank_pool.includes('T01'),true)
  assert.equal(c.order.reranked.indexOf('T01'),3)
  assert.deepEqual(measure(c.order.final,c.target,3),{ids:['T05','T06','T03'],precision:'1/3',recall:'1/2',rr:'1'})
  assert.equal(measure(c.order.final,c.target,6).precision,'1/6')
  assert.equal(measure(data.C05.order.final,data.C05.target,3).recall,'1/3')
  assert.deepEqual(data.C08.order,data.C09.order)
  assert.deepEqual(data.C09.groups.packet_registry,['T05','T06'])
  assert.equal(c.answers.F01[1],true)
  assert.equal(c.answers.F02[1],false)
  assert.equal(c.answers.F42[1],null)
})
test('主平均三题、空榜、空白提问和作者指定候选', () => {
  assert.deepEqual(Object.keys(data).filter(k=>data[k].macro),['C01','C02','C03'])
  assert.deepEqual(measure(data.C06.order.final,[],3),{ids:[],precision:'0',recall:'无定义',rr:'0'})
  assert.equal(data.C07.target,null)
  assert.throws(()=>measure([],null,3))
  for (const id of ['C07','C12','C13']) assert.deepEqual(data[id].order,{})
  assert.throws(()=>measure(['A','A'],['A'],3))
  assert.throws(()=>measure([],[],5))
  assert.throws(()=>explain('C99'))
  let answers=0,ordered=0
  for(const [id,row] of Object.entries(data)) {
    if(!row.macro) assert.ok(explain(id))
    answers+=Object.keys(row.answers).length
    for(const list of Object.values(row.order)) for(const k of depths) {
      assert.ok(measure(list,row.target,k).ids.length<=k)
      ordered++
    }
  }
  assert.deepEqual([answers,ordered],[20,150])
})
