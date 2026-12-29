import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { compareStages, stages } from '../docs/.vitepress/theme/utils/reasoning-stages.mjs'

const { cases } = JSON.parse(readFileSync(new URL('../research/first-edition-review/part11i-goals-20261229-labs.json', import.meta.url)))

test('表 3 的四项分数在全部有序配对中保持小数点后一位', () => {
  assert.equal(cases.length, 25)
  for (const [a, b, first, second, ...delta] of cases) {
    const r = compareStages(a, b)
    assert.deepEqual([r.left.from, r.right.from, ...r.changes], [first, second, ...delta])
    assert.equal(r.text, compareStages(b, a).text)
  }
  assert.deepEqual(stages.filter(s => s.from === 'V3-Base').map(s => s.name), ['Zero','Dev1','Dev3'])
})

test('调换相减方向不改变权重与材料的来路', () => {
  assert.match(compareStages('R1','Dev3').text, /从 Dev3 继续训练得到 R1/)
  assert.match(compareStages('Dev3','Dev2').text, /通过筛好的回答/)
  assert.match(compareStages('Dev1','Dev3').text, /都从 V3-Base/)
  assert.throws(() => compareStages('R1-0528','R1'), RangeError)
})
