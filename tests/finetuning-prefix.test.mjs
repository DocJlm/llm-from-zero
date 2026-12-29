import test from 'node:test'
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'

test('The Qwen prefix still starts with the user after running the SmolLM3 example', () => {
  const page = readFileSync('docs/zh-cn/course/10-finetuning/chat-templates-and-labels.md','utf8')
  const trace = JSON.parse(readFileSync('research/first-edition-review/part10a-goals-20261229-tokens.json','utf8'))
  const code = [...page.matchAll(/^```python\n([\s\S]*?)^```/gm)].map(m => m[1])
  assert.equal(code.length, 9)
  assert.deepEqual(code.map(s => createHash('sha256').update(s).digest('hex')), trace.blocks.map(r => r.source))
  assert.equal(trace.mismatch, 1)
  assert.equal(trace.before[trace.mismatch], 8948)
  assert.equal(trace.prefix[trace.mismatch], 872)
  assert.deepEqual(trace.full.slice(0,16), trace.prefix)
  assert.equal(trace.full.length, 26)
  assert.deepEqual(trace.blocks[6].stdout, ['26 0'])
  assert.match(trace.blocks[8].stdout[0], /^'<\|im_start\|>user\\n解释梯度。/)
  assert.deepEqual(trace.newTargets, [24,25,26])
  assert.ok(trace.released)
})
