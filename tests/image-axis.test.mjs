import { test } from 'node:test'
import { strict as assert } from 'node:assert'
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { flipGroups } from '../docs/.vitepress/theme/utils/image-axis.mjs'

const read = path => JSON.parse(readFileSync(path, 'utf8'))
const samples = read('docs/.vitepress/theme/data/image-input-examples.json')
  .examples.find(x => x.id === 'I01').stages[0].samples
const { trials } = read('research/first-edition-review/axis-inputs-20261227.json')

test('I01 is the same 36 decoded values used in the CPU run', () => {
  const bytes = Buffer.from(samples.flat(2))
  assert.equal(bytes.length, 36)
  assert.equal(createHash('sha256').update(bytes).digest('hex'), trials.rgb.original)
  assert.deepEqual(samples[0][0], [10, 5, 245])
  assert.deepEqual(samples[2][3], [120, 60, 135])
})

for (const [alpha, name] of [[false, 'rgb'], [true, 'rgba']]) {
  test(name+' flip matches every result position in all three input layouts', () => {
    const c = alpha ? 4 : 3
    const before = structuredClone(samples)
    const expected = trials[name].results
    for (const mode of ['one', 'raw', 'batch']) {
      const {shape, width, count, groups} = flipGroups(samples, mode, alpha)
      assert.deepEqual(shape, mode === 'batch' ? [1, 3, 4, c] : [3, 4, c])
      assert.equal(count, mode === 'raw' ? 3 : 1)
      assert.equal(width, mode === 'raw' ? c : 4)
      assert.equal(groups.length, 12)
      assert.equal(new Set(groups.map(g => g.number)).size, 12)
      for (const [index, g] of groups.entries()) {
        assert.equal(g.y * 4 + g.x, index)
        assert.equal(g.from, mode === 'raw' ? g.x : 3 - g.x)
        assert.equal(g.number, 4 * g.y + g.from + 1)
        assert.deepEqual(g.channels.slice(0, 3), before[g.y][g.from])
        assert.deepEqual(g.values, expected[mode].samples[g.y][g.x])
      }
      assert.deepEqual(samples, before)
      assert.deepEqual(expected[mode].warnings,
        mode === 'raw' && !alpha ? {SuspiciousMultiImageShapeWarning: 1} : {})
    }
    assert.equal(expected.one.sha256, expected.list.sha256)
    assert.notEqual(expected.one.sha256, expected.raw.sha256)
  })
}

test('axis slips are visible at the encoder even if the output shapes match', () => {
  for (const r of [trials.jpeg, trials.jpeg32]) {
    const [h, w] = r.shape
    assert.deepEqual(r.results.one.jpegSaves, [['RGB', w, h, 31]])
    assert.deepEqual(r.results.raw.jpegSaves, Array.from({length:h}, () => ['L', 3, w, 31]))
    assert.equal(r.differentGroups, h * w)
  }
  assert.throws(() => flipGroups(samples, 'unknown', false), RangeError)
})
