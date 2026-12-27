import {test} from 'node:test'
import assert from 'node:assert/strict'
import loader from '../docs/.vitepress/theme/data/lab-downloads.data.js'
import {identifyDownload, tensorFiles} from '../docs/.vitepress/theme/utils/lab-downloads.mjs'

const packs = loader.load()
const get = name => packs.find(p => p.name === name)
const hit = hash => identifyDownload(packs, hash)
const count = name => tensorFiles(hit(get(name).hash))

test('the four file suffixes count locations in current packages, also inside the sdist', () => {
  const totals = {}
  const inventories = packs.map(p => count(p.name)).filter(Boolean)
  assert.equal(inventories.length, 36)
  for (const {formats, total} of inventories) {
    assert.equal(total, Object.values(formats).reduce((a,b)=>a+b,0))
    for (const [ext,n] of Object.entries(formats)) totals[ext] = (totals[ext] || 0) + n
  }
  assert.deepEqual(totals, {'.pt':3133,'.safetensors':1,'.qpack':20,'.bin':145})
  assert.equal(inventories.reduce((n,p)=>n+p.nested,0),6)
  assert.deepEqual(count('assistant-workbook.zip'), {formats:{'.bin':88}, total:88, distinct:85, nested:1})
})

test('copies at several levels do not imply several distinct models', () => {
  assert.equal(count('checkpoint-selection.zip').formats['.pt'], 10 * (1 + 3*96))
  assert.deepEqual(count('two-counter-source-v2.zip'), {formats:{'.pt':3}, total:3, distinct:1, nested:2})
  assert.deepEqual(count('capability-project-v2.zip'),
    {formats:{'.pt':30,'.safetensors':1}, total:31, distinct:29, nested:0})
})

test('old revisions, nested members and similar names cannot inherit current counts', () => {
  const pkg = get('capability-project-v2.zip')
  assert.equal(hit(pkg.original).kind,'original')
  assert.equal(tensorFiles(identifyDownload(packs,pkg.hash,'renamed.zip')),pkg.inventory)
  for (const absent of [hit(pkg.original), identifyDownload(packs,'0'.repeat(64),pkg.name),
      {...hit(pkg.hash),hash:pkg.original}, hit('invalid'), undefined, null]) {
    assert.equal(tensorFiles(absent),null)
  }
  for (const p of packs) {
    for (const member of [...p.inside,...p.older]) assert.equal(tensorFiles(hit(member.hash)), null)
  }
  assert.equal(count('parallel-pairs.zip'),null)
})
