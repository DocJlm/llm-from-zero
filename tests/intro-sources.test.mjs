import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { readerSources, findSources } from '../docs/.vitepress/theme/utils/reader-sources.mjs'
import { inspectWeight, trainStep, predict } from '../docs/.vitepress/theme/utils/one-parameter.mjs'

const item = { title: '源资料', url: 'https://example.org/p#ref', version: 'v1' }

test('All non-navigation pages have unique, usable reader source entries', () => {
  const pages = JSON.parse(readFileSync('docs/.vitepress/theme/data/catalog.json', 'utf8'))
  for (const page of pages.filter(p => p.kind !== 'navigation')) {
    const rows = readerSources(page.sources, page.id)
    assert.equal(rows.length, page.sources.length)
    for (const row of rows) assert.ok(row.host && row.version && row.title)
  }
})

test('Source parser rejects unsafe schemes, credentials, duplicates and blanks', () => {
  for (const bad of [null, [], [item, item], [{}], [{ ...item, title: '  ' }], [{ ...item, version: false }]]) {
    assert.throws(() => readerSources(bad, 'test'), /in test/)
  }
  for (const url of ['javascript:void(0)', '//example.org', 'https://', 'https:///abc',
    'https://name:pass@test.com', 'https://x/\n', 'file:///tmp/a']) {
    assert.throws(() => readerSources([{...item, url}], 'test'), /in test/)
  }
})

test('Filter title, version, URL or all, preserving date, numeric labels and HTTP warning', () => {
  const rows = readerSources([item, { title:'Second', url:'http://example.org/next', version:2024 },
    { title: '日期', url:'https://example.com', version:new Date('2026-01-01') }], 'test')
  assert.equal(rows[1].host, 'example.org · HTTP')
  assert.equal(rows[2].version, '2026-01-01')
  assert.deepEqual(findSources(rows, 'second'), [rows[1]])
  assert.deepEqual(findSources(rows, ' 2024 '), [rows[1]])
  assert.deepEqual(findSources(rows, 'P#REF'), [rows[0]])
  assert.deepEqual(findSources(rows, '  '), rows)
  assert.deepEqual(findSources(rows, 'missing'), [])
})

test('Fifteen training states agree exactly with the closed form and untrained input', () => {
  for (const rate of [0.1, 0.2, 0.5]) {
    let state = inspectWeight(0)
    for (let n = 0; n <= 4; n++) {
      const residual = -2 * (1 - 5 * rate) ** n
      const w = 2 + residual
      assert.equal(state.weight, w)
      assert.equal(state.loss, 2.5 * residual ** 2)
      assert.equal(predict(state.weight, 3), 3 * w)
      if (n < 4) state = trainStep(state.weight, rate).after
    }
  }
})
