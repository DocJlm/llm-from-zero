// Only fill explicitly sparse paths in author-side checks. A missing regular file remains an error.
import { existsSync, readFileSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import assert from 'node:assert/strict'

export function skippedInputs(paths, include) {
  const values = new Map()
  if (!existsSync('.git')) return values
  const entries = execFileSync('git',['ls-files','-t','--stage','-z','--',...paths],
    {encoding:'utf8',maxBuffer:8*1024*1024}).split('\0')
  const skipped = []
  for (const entry of entries) {
    const info = /^S 100644 ([a-f0-9]{40,64}) 0\t([^\0]+)$/.exec(entry)
    if (info && include(info[2]) && !existsSync(info[2])) skipped.push(info)
  }
  if (!skipped.length) return values
  const input = skipped.map(([,id])=>id+'\n').join('')
  const data = execFileSync('git',['cat-file','--batch'],{input,maxBuffer:80*1024*1024})
  let pos = 0
  for (const [,id,name] of skipped) {
    const end = data.indexOf(10,pos)
    assert.ok(end>pos)
    const [oid,kind,size] = data.toString('ascii',pos,end).split(' ')
    assert.equal(oid,id)
    assert.equal(kind,'blob')
    assert.match(size,/^\d+$/)
    pos = end+1
    values.set(name,data.subarray(pos,pos+Number(size)))
    pos += Number(size)
    assert.equal(data[pos++],10)
  }
  assert.equal(pos,data.length)
  return values
}

export function readInput(path, skipped) {
  return skipped.get(path) ?? readFileSync(path)
}
