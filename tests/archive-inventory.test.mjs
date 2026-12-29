import { test } from 'node:test'
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'

// Run even in a sparse author checkout, before expanding any ZIP.
const text = file => readFileSync(new URL('../docs/' + file, import.meta.url), 'utf8').replaceAll('\r\n', '\n')

test('archive changes are reflected in both reader indexes before ZIP extraction', () => {
  const chart = text('public/labs/archive-checksums.txt')
  const digest = createHash('sha256').update(chart).digest('hex')
  const hashes = new Map(chart.trimEnd().split('\n').map(line => {
    const [hash, name] = line.split('  ')
    assert.match(hash, /^[a-f0-9]{64}$/)
    assert(name.endsWith('.zip'))
    return [name, hash]
  }))
  const media = JSON.parse(text('.vitepress/media-packs.json'))
  const tensors = JSON.parse(text('.vitepress/tensor-files.json'))
  assert.equal(media.checksums, digest, 'regenerate the media index with scripts/index-media-packs.py --write')
  assert.equal(tensors.listSHA256, digest, 'regenerate the tensor index with scripts/index-tensor-files.py --write')
  const current = new Set(hashes.values())
  for (const key of Object.keys(media.archives)) assert(current.has(key), key)
  for (const [name, entry] of Object.entries(tensors.packages)) assert.equal(entry.hash, hashes.get(name), name)
})
