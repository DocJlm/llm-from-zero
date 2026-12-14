import assert from 'node:assert/strict'
import test from 'node:test'
import { lanes, routes, steps } from '../docs/.vitepress/theme/route-steps.mjs'

test('every step has one distinct card per documented route', () => {
  assert.deepEqual(lanes, ['自助柜', '服务台'])
  assert.deepEqual(steps.map(pair => pair[0]), ['预约','收取柜码','开柜取机'])
  assert.deepEqual(steps.map(pair => pair[1]), ['出示证件','签字','当面领机'])
})

for (const same of [false, true]) {
  test('all eight camera sequences under ' + (same ? 'same procedure' : 'step order'), () => {
    const all = ['000','001','010','011','100','101','110','111']
    const allowed = same ? ['000','111'] : all
    for (const word of all) {
      const current = routes([...word].map(Number), same)
      assert.deepEqual(current.paths.map(p => p.join('')), allowed)
      assert.equal(current.adjacent.length, same ? 2 : 4)
      assert.equal(current.accepted, allowed.includes(word))
      assert.deepEqual(current.changes, [1,2].filter(i => word[i - 1] !== word[i]))
    }
  })
}
