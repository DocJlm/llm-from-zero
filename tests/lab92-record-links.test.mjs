import test from 'node:test'
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { basename } from 'node:path'

const lab = 'labs/92-rag-evaluation/'
const upstream = 'labs/91-grounded-answers/results/reference-v1/'
const report = lab + 'results/reference-v1/'
const invalid = upstream + 'invalid-checks.json'
const binding = lab + 'source-bindings.json'
const freeze = 'research/application-rag-eval-lab-freeze.json'

function validate(read) {
  const json = file => JSON.parse(read(file))
  function check(entries, count, prefix = '') {
    const seen = new Set()
    assert.equal(entries.length, count)
    for (const entry of entries) {
      assert.ok(!seen.has(entry.path) && entry.path.split('/').every(part =>
        part && part !== '.' && part !== '..' && !part.includes('\\') && !part.includes(':')))
      seen.add(entry.path)
      const name = prefix + entry.path
      const bytes = read(name)
      assert.equal(bytes.length, entry.bytes, 'size: ' + name)
      assert.equal(createHash('sha256').update(bytes).digest('hex'),entry.sha256,'digest: ' + name)
    }
    return seen
  }
  const saved = json(report + 'report.json')
  const frozen = json(freeze).files
  assert.deepEqual(frozen,saved.input_file_hashes)
  assert.ok(check(frozen,13).has(binding))
  const sources = json(binding).files
  assert.deepEqual(sources,saved.source_file_hashes)
  assert.ok(check(sources,68).has(upstream+'report.json'))
  const copied = check(saved.artifacts,14)
  for (const {path} of [...frozen,{path:lab+'evaluate.py'}]) {
    const name = report + (path.endsWith('.py') ? 'code/' : 'inputs/') + basename(path)
    assert.ok(copied.has(name))
    assert.ok(read(name).equals(read(path)), 'copy: ' + name)
  }
  // Lab92 consumes the report, not necessarily every artifact the report identifies.
  assert.ok(check(json(upstream+'report.json').artifacts,171,upstream).has('invalid-checks.json'))
}

test('Lab92 follows all source bindings and copies into the 171 Lab91 artifacts',()=>{
  validate(path=>readFileSync(path))
})

test('a same-length change to a nested artifact fails even if the outer report did not change',()=>{
  const before=readFileSync(invalid)
  const changed=Buffer.from(before)
  changed[0]^=1
  assert.throws(()=>validate(path=>path===invalid?changed:readFileSync(path)),error=>
    error.code==='ERR_ASSERTION'&&error.message.includes('digest: '+invalid))
  assert.ok(before.equals(readFileSync(invalid)))
})
