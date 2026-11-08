import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'

const read = path => readFileSync(new URL(path, import.meta.url), 'utf8')
const data = JSON.parse(read('../docs/.vitepress/theme/data/stock-infilling.json'))
const reference = '../labs/164-stock-infilling/reference-run/'

test('the reader preserves all 48 held-out stock_62 records including unfinished spans', () => {
  const rows = read(reference+'predictions.jsonl').trimEnd().split('\n').map(line=>JSON.parse(line))
  assert.ok(JSON.parse(read(reference+'split.json')).test.includes(data.parent))
  assert.equal(data.parent, 62)
  assert.equal(data.sample.length, 48)
  assert.deepEqual(data.sample, rows.filter(row=>row.split==='test' && row.parent===data.parent))
  for (const row of data.sample) {
    const card = data.cards[row.event]
    assert.equal(card.prefix, 'def stock_62(count):\n    return count ')
    assert.equal(card.suffix, ' 9\n# '+row.event)
    assert.deepEqual(card.histories[row.format].slice(-2), row.format==='psm' ? [row.event,'<mid>'] : ['count',' '])
  }
})

test('every test denominator and result is taken from the CPU report', () => {
  const models = JSON.parse(read(reference+'summary.json')).models
  assert.deepEqual(Object.keys(models), Object.keys(data.test))
  for (const [name, model] of Object.entries(models)) {
    assert.deepEqual(data.test[name], model.measurements.filter(row=>row.split==='test'))
    assert.ok(data.test[name].every(row=>row.examples===48))
  }
})
