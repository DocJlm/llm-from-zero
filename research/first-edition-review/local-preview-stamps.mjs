import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { createHash } from 'node:crypto'
import assert from 'node:assert/strict'

const sha = raw=>createHash('sha256').update(raw).digest('hex')
export function localPreview(root) {
  const info={deployable:false,uploaded:false,driver:sha(readFileSync(new URL('local-book-preview.mjs', import.meta.url)))}
  for(const kind of ['normal','pages']) {
    const raw=readFileSync(join(root,kind+'-preview.json'))
    const build=JSON.parse(raw)
    assert.equal(build.kind,kind)
    assert.equal(build.deployable,false)
    assert.equal(build.uploaded,false)
    assert.equal(build.driver,info.driver)
    assert.equal(build.tag,kind==='pages'?'first-edition-rehearsal':null)
    assert.match(build.commit,/^[0-9a-f]{40}$/)
    if(kind==='normal') info.commit=build.commit
    assert.equal(build.commit,info.commit)
    info[kind]=sha(raw)
  }
  return info
}
