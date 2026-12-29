import assert from 'node:assert/strict'
import test from 'node:test'
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { formats, overlap } from '../docs/.vitepress/theme/utils/expert-overlap.mjs'

const read = path => readFileSync(new URL('../' + path, import.meta.url), 'utf8').replaceAll('\r\n', '\n')
const sha = text => createHash('sha256').update(text).digest('hex')
const evidence = JSON.parse(read('research/first-edition-review/mistral-five-20261229.json'))

test('Nano and Flash use the two matrix payloads and their own block scales', () => {
  const files = Object.entries(evidence.manifests).map(([name, hash]) => {
    const text = read('research/manifests/' + name + '.json')
    assert.equal(sha(text), hash)
    return JSON.parse(text)
  })
  const { models } = files.find(x => x.models)
  assert.deepEqual(models.map(m => m.name), Object.keys(formats))
  for (const m of models) {
    const { latent, hidden } = m
    assert.deepEqual(formats[m.name], { latent, hidden, layers: m.namespaces.length })
    const result = overlap(m.name, 0)
    const slots = m.routed * m.namespaces.length
    assert.equal(result.packed * slots, m.payloadByGroup.packed)
    assert.equal(result.scales * slots, m.payloadByGroup.scale)
    assert.equal(result.bankBytes, m.arithmetic.routedBytes)
  }
})

test('twenty assignments can involve ten to twenty different routed experts', () => {
  const pairs = new Set()
  for (const row of evidence.overlap) {
    const state = overlap(row.model, row.overlap)
    pairs.add([row.model, row.overlap].join('/'))
    const { first, second, unique, assignments, bytes } = state
    for (const ids of [first, second]) {
      assert.equal(ids.length, 10)
      assert.equal(new Set(ids).size, 10)
      assert(ids.every(n => Number.isInteger(n) && n >= 0 && n < 512))
    }
    assert.equal(first.filter(n => second.includes(n)).length, row.overlap)
    assert.equal(unique, 20 - row.overlap)
    assert.deepEqual([assignments, unique, bytes], [row.calls, row.unique, row.bytes])
  }
  assert.equal(pairs.size, 22)
  for (const n of [-1, 11, 0.5, '2', NaN, undefined]) assert.throws(() => overlap('Nano', n), RangeError)
  assert.throws(() => overlap('toString', 0), RangeError)
})

test('Large 4 reader table traces position selection separately from compressed KV', () => {
  const paper = read('docs/zh-cn/papers/mistral-general.md').split('{#large4-two-kinds}')[1].split('\n## ')[0]
  const rows = Array.from(paper.matchAll(/^\| (\d+) \| (\d+) \| (\d+) \|$/gm), m => m.slice(1).map(Number))
  assert.deepEqual(rows.map(r => r[0]), [7, 16, 17, 18, 35, 39, 43])
  for (const row of rows) assert.deepEqual(row, evidence.traces[row[0]])
  const lab = read('docs/zh-cn/labs/revision-ledger.md')
  const example = lab.split('{#positions-versus-values}')[1].split('```python\n')[1].split('```')[0]
  assert.equal(sha(example), evidence.example)
  for (const line of evidence.outputs) assert(lab.includes(line))
  assert(lab.includes(JSON.stringify(evidence.lab162_pairs).replaceAll(',', ', ')))
})
