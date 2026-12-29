import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { residentKV, gib } from '../docs/.vitepress/theme/utils/resident-kv.mjs'

const { cases } = JSON.parse(readFileSync(new URL('../research/first-edition-review/part11k-goals-20261229-labs.json', import.meta.url)))
test('九种并发和总容量的缓存、载荷与余量按字节核算', () => {
  assert.equal(cases.length, 9)
  for (const [c,t,cache,total,remaining] of cases) {
    assert.deepEqual(residentKV(c, t), { weights: 20e9, cache, total, remaining })
  }
  assert.equal(gib(residentKV(8, 2048).total), '19.376')
  assert.ok(residentKV(32, 4096).remaining < 0)
})
test('只接收表内的容量和并发选项', () => {
  for (const args of [[4,2048],[16,0],['8',4096]]) assert.throws(() => residentKV(...args), RangeError)
})
