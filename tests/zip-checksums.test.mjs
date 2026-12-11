import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { mkdtemp, mkdir, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { test } from 'node:test'
import { checksumText } from '../scripts/build-zip-checksums.mjs'

test('the reader list distinguishes equal filenames by path and hashes the current bytes', async () => {
  const root = await mkdtemp(join(tmpdir(), 'book-checksums-'))
  const files = ['labs/z/same.zip', 'labs/a/same.zip', 'labs/z/old.zip', 'labs/a/notes.txt']
  const sum = value => createHash('sha256').update(value).digest('hex')
  const history = [{path:'labs/z/old.zip'}]
  try {
    for (const folder of ['z', 'a']) await mkdir(join(root, 'labs', folder), {recursive:true})
    for (const [i, file] of files.entries()) await writeFile(join(root, file), String(i))
    const list = () => checksumText(root, history)
    const expected = value => sum('1')+'  labs/a/same.zip\n'+sum(value)+'  labs/z/same.zip\n'
    assert.equal(await list(), expected('0'))
    await writeFile(join(root, files[0]), 'x')
    assert.equal(await list(), expected('x'))
  } finally {
    await rm(root, {force:true, recursive:true})
  }
})
