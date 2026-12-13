import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { compareRole } from '../docs/.vitepress/theme/utils/glm-role.mjs'

const read = path => JSON.parse(readFileSync(new URL('../'+path,import.meta.url)))
const samples = read('docs/.vitepress/theme/data/glm-role-examples.json')

test('四组角色和正文的 16 条编号逐项对回 CPU 分词结果', () => {
  const saved = read('research/manifests/self-chatglm-20261214.json').tokenizer
  assert.deepEqual(saved.examples,samples)
  assert.deepEqual(samples.map(row=>row.command),[64794,64795,64796,64797])
  assert.deepEqual(samples.map(row=>row.role),['system','user','assistant','observation'])
  for(const row of samples) for(const route of [0,1,2]) {
    const view=compareRole(row,route)
    assert.equal(view.single,route===2 || (route===1 && ['user','assistant'].includes(row.role)))
    for(const [i,line] of view.lines.entries()) {
      const j=i===0 ? route : 3
      assert.deepEqual(line.tokens.map(e=>e.id),row.routes[j])
      assert.equal(line.visible.replaceAll('␣',' ').replaceAll('↵','\n'),row.decoded[j])
      const lead=line.tokens.filter(e=>e.kind!=='tail').map(e=>e.id)
      assert.deepEqual(lead,i===1 ? [row.command] : row.marker[route])
      assert.equal(line.tokens.filter(e=>e.kind==='role').length,i===1 || view.single ? 1 : 0)
    }
  }
})

test('标记变为一个系统编号以后，正文起点仍多出一个位置', () => {
  const before=compareRole(samples[0],1)
  assert.equal(before.firstDifference,1)
  assert.deepEqual(before.lines[0].tokens.slice(0,5).map(t=>t.id),[906,31007,13361,31007,30994])
  const after=compareRole(samples[0],2)
  assert.deepEqual(after.lines.map(r=>r.tokens.length),[7,8])
  assert.equal(after.firstDifference,4)
  assert.equal(after.lines[1].tokens[3].id,30910)
  assert.deepEqual(after.lines[1].tokens.slice(4),after.lines[0].tokens.slice(3))
})

test('助手消息长度相同也不能跳过逐个比较', () => {
  const view=compareRole(samples[2],1)
  assert.deepEqual(view.lines.map(r=>r.tokens.length),[6,6])
  assert.equal(view.firstDifference,4)
  assert.deepEqual(view.lines.map(r=>r.tokens[3].id),[54645,36755])
  assert.ok(view.lines[1].visible.includes('↵␣三页。'))
})

test('拒绝错配标记和不支持的编码入口，完全一致时没有差异位置', () => {
  assert.throws(()=>compareRole(samples[0],3), RangeError)
  const sample=structuredClone(samples[0])
  sample.routes[2]=sample.routes[3]
  sample.decoded[2]=sample.decoded[3]
  assert.equal(compareRole(sample,2).firstDifference,null)
  sample.marker[2]=[999]
  assert.throws(()=>compareRole(sample,2),/标记/)
})
