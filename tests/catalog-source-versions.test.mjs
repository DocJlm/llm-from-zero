import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { collectPages } from '../docs/.vitepress/content.mjs'

test('The offline catalog retains the current source order and versions for every page', () => {
  const actual = JSON.parse(readFileSync('docs/.vitepress/theme/data/catalog.json','utf8'))
  // Compare the JSON representation, including YAML dates serialized as ISO strings.
  const pages = JSON.parse(JSON.stringify(collectPages()))
  assert.equal(actual.length, pages.length)
  const index = new Map(actual.map(page => [page.id, page]))
  assert.equal(index.size, pages.length)
  for (const page of pages) {
    const row = index.get(page.id)
    assert.ok(row, page.slug)
    assert.equal(row.slug, page.slug)
    assert.deepEqual(row.sources, page.sources, 'Regenerate source entries for '+page.slug)
  }
})
