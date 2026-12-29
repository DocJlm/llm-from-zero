import assert from 'node:assert/strict'
import test from 'node:test'
import { readFileSync } from 'node:fs'
import { profileEvent } from '../docs/.vitepress/theme/utils/profile-events.mjs'

const data = JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/data/lab67-bmm.json', import.meta.url)))

test('T8 的同形状调用来自两段计算', () => {
  for (const [id, stage, path] of [[157,'forward',[157,143,4,1]], [739,'backward',[739,736,735,480,1]]]) {
    const event = profileEvent(data,'T8',id)
    assert.deepEqual([event.left,event.right],[[4,8,8],[4,8,4]])
    assert.deepEqual(event.path.map(pair => pair[0]),path)
    assert.equal(event.stage,stage)
    assert.deepEqual([event.group.length,event.forward,event.backward],[6,2,4])
  }
})

test('逐个事件核对左右两个输入，T4 的 12 次不与 T8 混算', () => {
  for (const [shape, rows] of Object.entries(data)) {
    assert.equal(rows.length,12)
    assert.equal(new Set(rows.map(r => r.id)).size,12)
    for (const row of rows) {
      const result = profileEvent(data,shape,row.id)
      assert.equal(result.path[0][0],row.id)
      assert.equal(result.path[0][1],'aten::bmm')
      const expected = rows.filter(r => JSON.stringify([r.left,r.right]) === JSON.stringify([row.left,row.right]))
      assert.deepEqual(result.group,expected)
      assert.equal(result.forward+result.backward,expected.length)
      if (shape==='T4') assert.deepEqual([result.forward,result.backward],[4,8])
    }
  }
  assert.throws(() => profileEvent(data,'T16',123),RangeError)
  assert.throws(() => profileEvent(data,'T4',-1),RangeError)
})
