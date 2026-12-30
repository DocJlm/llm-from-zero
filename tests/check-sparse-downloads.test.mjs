import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { mkdtemp, mkdir, readFile, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { test } from 'node:test'
import { indexedDownload, indexedSums, verifySparseDownloads } from '../scripts/check-sparse-downloads.mjs'

const sha=bytes=>createHash('sha256').update(bytes).digest('hex')
const A='labs/a/train.zip', B='labs/b/train.zip', C='labs/b/retired.zip'

async function setup(t) {
  const root=await mkdtemp(join(tmpdir(),'sparse-download-test-'))
  t.after(()=>rm(root,{recursive:true,force:true}))
  const path=name=>join(root,'docs/public',name)
  const git=(...args)=>execFileSync('git',args,{cwd:root,windowsHide:true})
  git('init','--quiet','--object-format=sha1')
  git('config','core.autocrlf','false')
  await mkdir(join(root,'scripts'))
  for (const name of ['labs/a','labs/b']) await mkdir(path(name),{recursive:true})
  const plan=join(root,'scripts/pages-downloads.json')
  const sums=path('labs/archive-checksums.txt')
  const first=Buffer.from([0,255,0,10,13])
  const second=Buffer.from([1,2,3,4])
  const chart=sha(first)+'  '+A+'\n'+sha(second)+'  '+B+'\n'
  const distribution={history:[{path:C}],release:[{path:B,bytes:4,sha256:sha(second)}]}
  for (const [name,body] of [[A,first],[B,second],[C,'retired']]) await writeFile(path(name),body)
  await writeFile(join(root,'.gitattributes'),'*.zip -text\n')
  await writeFile(plan,JSON.stringify(distribution))
  await writeFile(sums,chart)
  git('add','--','.gitattributes','docs/public/labs','scripts')
  async function hide(name){
    git('update-index','--skip-worktree','--','docs/public/'+name)
    await rm(path(name))
  }
  return {root,check:()=>verifySparseDownloads(root),path,first,second,chart,sums,plan,distribution,git,hide}
}

test('read-only ZIP check gives identical results for local, mixed and sparse inputs', async t=>{
  const {check,path,chart,sums,git,hide}=await setup(t)
  const expected={current:2,fromGit:0,bytes:9,attachments:1}
  assert.deepEqual(await check(),expected)
  await hide(C)
  await hide(B)
  assert.deepEqual(await check(),{...expected,fromGit:1})
  await hide(A)
  const old=git('ls-files','-t','--stage')
  assert.deepEqual(await check(),{...expected,fromGit:2})
  assert.equal(await readFile(sums,'utf8'),chart)
  assert.deepEqual(git('ls-files','-t','--stage'),old)
  for(const n of [A,B,C])await assert.rejects(readFile(path(n)),{code:'ENOENT'})
})

test('one indexed download distinguishes deleted, omitted and changed files',async t=>{
  const {root,path,first,hide}=await setup(t)
  const desired={bytes:first.length,sha256:sha(first)}
  assert.deepEqual(await indexedDownload(root,A),{...desired,fromGit:false})
  await rm(path(A))
  await assert.rejects(indexedDownload(root,A),/未标为按需省略/)
  await writeFile(path(A),first)
  await hide(A)
  assert.deepEqual(await indexedDownload(root,A),{...desired,fromGit:true})
  await assert.rejects(readFile(path(A)),{code:'ENOENT'})
  await writeFile(path(A),'different')
  await assert.rejects(indexedDownload(root,A),/与 Git 索引不同/)
  await assert.rejects(indexedDownload(root,'labs/a/unknown.zip'),/没有登记/)
})

test('read the matching small checksum file without restoring it or accepting another copy',async t=>{
  const {root,path,git,hide,first}=await setup(t)
  const name='labs/a/SHA256SUMS.txt'
  const bytes=Buffer.from(sha(first)+'  train.zip\n')
  await writeFile(path(name),bytes)
  git('add','--','docs/public/'+name)
  assert.deepEqual(await indexedSums(root,name),bytes)
  await rm(path(name))
  await assert.rejects(indexedSums(root,name),/未标为按需省略/)
  await writeFile(path(name),bytes)
  await hide(name)
  assert.deepEqual(await indexedSums(root,name),bytes)
  await assert.rejects(readFile(path(name)),{code:'ENOENT'})
  await writeFile(path(name),'other')
  await assert.rejects(indexedSums(root,name),/与 Git 索引不同/)
  await assert.rejects(indexedSums(root,'labs/b/SHA256SUMS.txt'),/没有登记/)
})

test('a missing normal file, extra ZIP or locally altered ZIP is not silently read from Git',async t=>{
  const {check,path,first,chart,sums}=await setup(t)
  await rm(path(A))
  await assert.rejects(check,/未标为按需省略/)
  await writeFile(path(A),'changed')
  await assert.rejects(check,/与 Git 索引不同/)
  await writeFile(path(A),first)
  await writeFile(path('labs/b/new.zip'),'extra')
  await assert.rejects(check,/未登记/)
  assert.equal(await readFile(sums,'utf8'),chart)
})

test('a correct checksum list cannot conceal stale release bytes or a retired attachment',async t=>{
  const {check,plan,distribution,hide,chart,sums}=await setup(t)
  await hide(B)
  const write=item=>writeFile(plan,JSON.stringify({...distribution,release:[item]}))
  const [item]=distribution.release
  await write({...item,bytes:5})
  await assert.rejects(check,/附件版本/)
  await write({...item,sha256:'0'.repeat(64)})
  await assert.rejects(check,/附件版本/)
  await write({...item,path:C})
  await assert.rejects(check,/附件清单/)
  assert.equal(await readFile(sums,'utf8'),chart)
})

test('the selected object is from the index and a stale chart is never regenerated',async t=>{
  const {check,path,sums,git,hide,second,chart}=await setup(t)
  await writeFile(path(A),Buffer.from([2,4,6,8]))
  git('add','--','docs/public/'+A)
  await hide(A)
  await assert.rejects(check,/校验总表不符/)
  assert.equal(await readFile(sums,'utf8'),chart)
  await writeFile(sums,sha(Buffer.from([2,4,6,8]))+'  '+A+'\n'+sha(second)+'  '+B+'\n')
  assert.equal((await check()).bytes,8)
})
