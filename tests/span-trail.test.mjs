import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { boundaries, sample, inspectChunk, readSpan } from '../docs/.vitepress/theme/utils/span-trail.mjs'
const {raw,snapshots}=JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/data/span-trail.json',import.meta.url)))

test('normalize CRLF and CR, leaving code points intact',()=>{
  assert.deepEqual(boundaries(sample).ends,[0,3,4,8,9,11,13,16])
  assert.deepEqual(boundaries('A\r中\u2028').ends,[0,1,2,5,8])
  assert.equal(readSpan(sample,5,6).hex,'0d 0a')
  assert.equal(readSpan(sample,2,5).raw,'🙂e\u0301')
  for(const range of [[1,1],[3,2],[0,8],[-1,2],[1,.1]]) assert.throws(()=>readSpan(sample,...range),RangeError)
})
test('separate table header, title and rows, adding only two LF separators',()=>{
  const table=snapshots[0][10]
  const x=inspectChunk(raw[table.file],table)
  assert.deepEqual(x.spans.map(s=>[s.from,s.to]),[[50,93],[0,7],[8,50]])
  assert.equal(x.size,94)
  assert.equal(x.joined,2)
  assert.equal(x.search,[x.spans[1].text,x.spans[2].text,x.spans[0].text].join('\n'))
})
test('all stored spans match the independently sliced source',()=>{
  let count=0
  for (const row of snapshots.flat()) {
    const full=raw[row.file]
    for (const x of inspectChunk(full,row).spans) {
      assert.equal(x.raw.replace(/\r\n?/gu,'\n'),x.text)
      assert.equal(x.raw,Buffer.from(full).subarray(x.start,x.end).toString())
      assert.equal(x.text,Array.from(full.replace(/\r\n?/gu,'\n')).slice(x.from,x.to).join(''))
      count++
    }
  }
  assert.equal(count,157)
})
test('same words keep independent source permissions and versions',()=>{
  const [first,second]=snapshots
  assert.equal(raw[first[0].file],raw[first[3].file])
  assert.notEqual(raw[first[0].file],raw[second[1].file])
  assert.deepEqual(first[3].allow,['teacher'])
  assert.deepEqual(second[4].allow,[])
  assert.deepEqual(snapshots.map(s=>s.length),[14,14,15,18])
})
