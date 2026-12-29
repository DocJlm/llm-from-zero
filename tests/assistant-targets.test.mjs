import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { assistantTargets } from '../docs/.vitepress/theme/utils/assistant-targets.mjs'

const read = path => readFileSync(path, 'utf8')
const receipt = JSON.parse(read('research/reading/smollm-switches-20261227-trial.json'))
const { templates, settings, model } = receipt.experiment

test('Every position, ID and label follows the paired SmolLM3 templates', () => {
  assert.equal(templates.cases.length, 4)
  assert.equal(templates.tokenPad, templates.tokenEnd)
  assert.notEqual(settings.later.pad, templates.tokenPad)
  for (const c of templates.cases) {
    const { early, later } = c.records
    assert.deepEqual(early.ids, later.ids)
    assert.deepEqual(early.prefix, later.prefix)
    assert.equal(later.targets.length, c.example === 'one' ? 3 : 6)
    if (c.example !== 'one') continue
    for (const snapshot of [early, later]) {
      for (const erase of [true, false]) {
        const run = assistantTargets({later: snapshot === later, thinking:c.thinking, erase})
        assert.equal(run.total, snapshot.ids.length)
        assert.equal(run.answer, later.targets[0])
        assert.deepEqual(run.cells.map(c => c.id), snapshot.ids.slice(17))
        assert.deepEqual(run.cells.map(c => +c.active), snapshot.mask.slice(17))
        assert.deepEqual(run.cells.filter(c => c.lost).map(c => c.position), erase ? snapshot.wronglyRemoved : [])
        assert.deepEqual(run.targets, snapshot.targets.filter(pos => !erase || snapshot.ids[pos] !== templates.tokenPad))
        assert.equal(run.cells[run.answer-17].name,'4')
      }
    }
  }
})

test('The two cache entry points are different only when a separate generation file takes precedence', () => {
  assert.deepEqual(model.actualFlags,[1,1,1,0])
  assert.equal(settings.later.bare,false)
  assert.equal(settings.base.bare,true)
  assert.equal(settings.later.generationFieldPresent,false)
  assert.equal(settings.later.parsedGeneration,true)
  for (const rows of [model.plain,model.loaded]) {
    assert.equal(rows.length,3)
    for (const row of rows) {
      const on = row.mode === 'on' || (row.mode === 'inherit' && rows === model.loaded)
      assert.equal(Boolean(row.bare),row.mode === 'on')
      assert.deepEqual(row.calls.map(c => c[0]),on ? [4,1,1] : [4,5,6])
      assert.deepEqual(row.sequence,model.plain[0].sequence)
      assert.equal(row.sequence.length,7)
      if (!on) assert.equal(row.cache,null)
      else {
        assert.equal(row.cache.bytes,1536)
        assert.equal(row.cache.layers.length,4)
        for (const { shape, bytes } of row.cache.layers) {
          assert.deepEqual(shape,[1,1,6,8])
          assert.equal(bytes,384)
        }
      }
    }
  }
  assert.deepEqual(model.phases.map(p => p.cache.bytes),[1024,1280,1536,1792])
  assert.ok(model.phases.every(p => p.maxAbs < 1e-6))
})

test('The source checks and classroom example match the inspected versions', () => {
  assert.equal(receipt.weightsDownloaded,false)
  assert.equal(receipt.identicalResults,true)
  const hash = s => createHash('sha256').update(s).digest('hex')
  for (const [kind, h] of [['inputs',receipt.loader],['trial',receipt.experiment.check]]) {
    assert.equal(hash(read('research/reading/smollm-switches-20261227-'+kind+'.py')),h)
  }
  const page=read('docs/zh-cn/course/10-finetuning/chat-templates-and-labels.md')
  const code=page.split('{#assistant-span}')[1].split('```python\n')[1].split('\n```')[0]
  // Only the two occurrences of the shared variable changed in this archived listing.
  assert.equal(code.match(/\bsmol_messages\b/g)?.length,2)
  assert.equal(hash(code.replaceAll('smol_messages','messages')),'2fdc84d9ee1f749f70603c942446a8f6e050f7c6d030be9ca93e375b5800139c')
  const run=JSON.parse(read('research/first-edition-review/part10a-goals-20261229-tokens.json'))
  assert.equal(hash(code+'\n'),run.blocks[7].source)
  assert.ok(page.includes('<AssistantTargets />'))
  for (const key of ['early','later']) assert.ok(code.includes(receipt.sources[key].revision))
  const topic=read('docs/zh-cn/models/smollm.md')
  assert.ok(topic.includes('#four-plus-three') && topic.includes('#assistant-span'))
})
