import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { tracePlaces } from '../docs/.vitepress/theme/utils/graph-paths.mjs'

const load = name => JSON.parse(readFileSync(new URL('../labs/202-graph-paths/' + name, import.meta.url)))
const graph = load('cards.json')
const cases = load('observed.json')
const first = { join: 'name', hops: 2, require: false, missing: false }

test('候选、路径、名次、引用和是否足够逐项对回 16 个离线结果', () => {
  const keys = new Set()
  for (const ref of cases) {
    keys.add([ref.join,ref.hops,ref.require,ref.missing].join('/'))
    assert.deepEqual(tracePlaces(graph,ref),ref)
  }
  assert.equal(keys.size,16)
})

test('改变记录顺序不应消除并列或改变接线', () => {
  const reversed = { ...graph, rows: [...graph.rows].reverse() }
  for (const ref of cases) assert.deepEqual(tracePlaces(reversed,ref),ref)
  assert.deepEqual(tracePlaces(graph,first).delivered,['PINE','TILE'])
})

test('换显示名只影响按名称连接，撤掉 03 后不能用另一门课代答', () => {
  const renamed = { ...graph, names: { ...graph.names, V4: '合唱入门课' } }
  assert.deepEqual(tracePlaces(renamed,first).delivered,['PINE'])
  for (const r of cases) {
    if (r.join === 'id') assert.deepEqual(tracePlaces(renamed,r),r)
    if (r.missing) assert.equal(tracePlaces(graph,r).answer,'资料不足')
  }
})

test('删掉两条无关的指向东厅的记录能改变首位，但不会改变路径编号', () => {
  const slim = { ...graph, rows: graph.rows.slice(0,6) }
  const opts = { ...first, join:'id', hops:3 }
  const before = tracePlaces(graph,opts)
  const after = tracePlaces(slim,opts)
  assert.equal(before.answer,'资料不足')
  assert.equal(after.answer,'松木教室')
  const paths = x => x.candidates.map(p => p.rows.join('/')).sort()
  assert.deepEqual(paths(before),paths(after))
})

test('避免把非布尔值当成开关或接受范围外的深度', () => {
  for (const change of [{join:'label'},{hops:1},{hops:'3'},{require:'false'},{missing:0}])
    assert.throws(() => tracePlaces(graph,{...first,...change}),RangeError)
})
