import { test } from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, readdirSync } from 'node:fs'
import { readInput, skippedInputs } from './support/sparse-inputs.mjs'
import { validatePoints, selectedPoint, formatDistance } from '../docs/.vitepress/theme/utils/flow-points.mjs'

const root = 'docs/public/labs/flow-points/'
const sparse = skippedInputs([root], key => key.endsWith('.json'))
const load = (file = 'M8--linear--full--test.json') => JSON.parse(readInput(root + file, sparse))

test('all twelve Lab111 previews support both the full-set maximum and arbitrary visible slots', () => {
  const local = existsSync(root) ? readdirSync(root).filter(k => k.endsWith('.json')) : []
  const files = [...local, ...Array.from(sparse.keys(), key => key.slice(root.length))].sort()
  assert.equal(files.length, 12)
  const routes = new Set()
  let outside = 0
  for (const file of files) {
    const fields = file.slice(0,-5).split('--')
    const split = fields.pop(), route = fields.join('/')
    routes.add(route)
    const doc = validatePoints(load(file), route, split)
    for (const r of doc.rows) {
      const high = selectedPoint(doc, r, null)
      assert.deepEqual(high, { id: r.worst, distance: r.maximum, actual: r.actual, fine: r.fine })
      if (high.id >= 256) outside++
      for (let i = 0; i < 256; i++) {
        const sample = selectedPoint(doc, r, i)
        assert.equal(sample.id, i)
        assert.deepEqual(sample.actual, r.dots[i])
        assert.deepEqual(sample.fine, doc.baseline[i])
        const [x,y] = sample.actual, [a,b] = sample.fine
        assert.ok(Math.abs(sample.distance - Math.sqrt((x-a)**2 + (y-b)**2)) < 1e-12)
      }
    }
  }
  assert.equal(routes.size, 6)
  assert.ok(outside > 0 && outside < 120)
})

test('63 stops being the maximum at 64 evaluations for both higher-order methods', () => {
  const doc = load()
  const rows = doc.rows.filter(r => r.method !== 'euler' && r.nfe >= 16)
  assert.deepEqual(rows.map(r => selectedPoint(doc, r, null).id), [63, 63, 2427, 2427])
  assert.deepEqual(rows.map(r => formatDistance(selectedPoint(doc,r,63).distance)),
    ['0.854900', '0.768298', '0.026828', '0.003530'])
  assert.equal(formatDistance(0), '0.000000')
  assert.equal(formatDistance(4.2e-8), '4.200e-8')
  for (const n of [undefined, -1, 256, '63', 1.5]) assert.throws(() => selectedPoint(doc,rows[0],n), RangeError)
})

test('incomplete combinations and inconsistent point metadata are rejected before display', () => {
  const check = d => validatePoints(d,'M8/linear/full','test')
  for (const change of [
    d => { d.split='dev' }, d => { d.route='G/linear/full' }, d => { d.count=1024 },
    d => { d.extent=0 }, d => { d.baseline.pop() }, d => { d.rows[5]=d.rows[4] },
    d => { d.rows[5].steps=4 }, d => { d.rows[5].method='bogus' }, d => { d.rows[1].nfe=3 },
    d => { d.rows[2].sliced=null }, d => { d.rows[8].mean=-1 }, d => { d.rows[5].worst=4096 },
    d => { d.rows[9].dots[8][1]=NaN }, d => { d.rows[8].actual[1]=0 },
    d => { d.rows[5].fine=null }, d => { d.rows[5].worst=62 }, d => { d.rows[5].dots[63]=[0,0] },
    d => { d.rows[9].dots[5]=[3,3] }, d => { d.rows[9].maximum=0 }
  ]) {
    const d=load()
    change(d)
    assert.throws(() => check(d),Error)
  }
})
