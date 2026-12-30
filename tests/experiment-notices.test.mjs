import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { existsSync, readFileSync } from 'node:fs'
import { basename } from 'node:path/posix'
import { test } from 'node:test'
import { fileURLToPath } from 'node:url'
import { indexedDownload, indexedSums } from '../scripts/check-sparse-downloads.mjs'

const read = name => readFileSync(new URL('../'+name,import.meta.url))
const hash = buf => createHash('sha256').update(buf).digest('hex')
const notice = name => read('docs/public/notices/'+name)
const rawIndex = notice('experiment-packages.txt')
const index = rawIndex.toString('utf8')

test('standalone Chinese lookup opens as UTF-8 without an HTTP charset',()=>{
  assert.deepEqual([...rawIndex.subarray(0,3)],[0xef,0xbb,0xbf])
  const content=new TextDecoder('utf-8',{fatal:true}).decode(rawIndex)
  assert.ok(content.startsWith('《零基础入门大模型》实验下载包来源与许可查找表'))
  assert.ok(!content.includes('\uFEFF'))
})
const [header,...blocks] = index.split('\n◆ ')
const rebuild = 'Review the ZIP identity and run python scripts/experiment-notices.py --write after npm run catalog'

test('public experiment index covers the active checksum list once, with the same paths and bytes',()=>{
  const expected = read('docs/public/labs/archive-checksums.txt').toString().trim().split('\n')
    .map(line=>line.split('  ')).map(([sha,name])=>[name,sha])
  const found = blocks.map(block=>{
    const [name,digest,path] = block.split('\n')
    assert.match(digest,/^  ZIP SHA-256  [a-f0-9]{64}$/)
    assert.ok(path.startsWith('  教材路径  '))
    const file = path.slice('  教材路径  '.length)
    assert.equal(name,basename(file))
    return [file,digest.slice(-64)]
  })
  assert.equal(new Set(found.map(([name])=>name)).size,found.length)
  assert.deepEqual(found.sort(([a],[b])=>a<b?-1:a>b?1:0),expected,rebuild)
  const {history} = JSON.parse(read('scripts/pages-downloads.json'))
  for(const {path} of history)assert.ok(!found.some(([key])=>key===path))
})

test('offline additions match release bytes, companion locations and sidecars',async()=>{
  const root = fileURLToPath(new URL('../',import.meta.url))
  const checkout = existsSync(new URL('../.git',import.meta.url))
  const raw=read('docs/.vitepress/notice-versions.json')
  assert.equal(hash(raw),'0e68614437218d2eb7881efec4b911a76b1e9f42f6ac571a8b267034ff23a6e1')
  const {release}=JSON.parse(read('scripts/pages-downloads.json'))
  for(const {path,member,previous,current,bytes} of JSON.parse(raw)){
    if(checkout){
      const data=await indexedDownload(root,path)
      assert.equal(data.sha256,current)
      assert.equal(data.bytes,bytes)
    }else{
      const data=read('docs/public/'+path)
      assert.equal(hash(data),current)
      assert.equal(data.length,bytes)
    }
    assert.deepEqual(release.filter(r=>r.path===path),[{path,bytes,sha256:current}])
    const name=basename(path)
    const block=blocks.find(b=>b.startsWith(name+'\n'))
    assert.ok(block.includes('  另见  '+member+'\n'))
    assert.ok(block.includes('  补入来源说明前的 SHA-256  '+previous))
    if(!path.startsWith('labs/156-')){
      const sidecar=path.replace(name,'SHA256SUMS.txt')
      const contents=checkout ? await indexedSums(root,sidecar) : read('docs/public/'+sidecar)
      const sums=contents.toString().split(/\r?\n/)
      assert.deepEqual(sums.filter(x=>x.endsWith('  '+name)),[current+'  '+name])
    }
  }
})

test('browser and CPU evidence identify exactly the four current supplementary downloads',()=>{
  const root='research/first-edition-review/package-companions-20261228-'
  const runs=JSON.parse(read(root+'runs.json'))
  const site=JSON.parse(read(root+'site.json'))
  const revisions=read('docs/.vitepress/notice-versions.json')
  assert.equal(runs.driver,hash(read(root+'runs.py')))
  assert.equal(runs.index,hash(revisions))
  assert.equal(site.versions,runs.index)
  assert.equal(site.driver,hash(read(root+'site.py')))
  assert.equal(site.probe,hash(read(root+'site.js')))
  assert.deepEqual(site.visits.errors,[])
  assert.deepEqual(site.visits.controls.map(r=>[r.width,r.checks.length]),[[320,13],[1280,13]])
  for(const row of site.visits.controls)assert.equal(row.download,hash(read('THIRD_PARTY_NOTICES.md')))
  assert.deepEqual(runs.records.map(r=>[r.zip,r.sha256]),JSON.parse(revisions).map(r=>[r.path,r.current]))
  const [,assets,evaluation]=runs.records
  assert.deepEqual([assets.members,evaluation.members],[81,97])
  assert.deepEqual([assets.outputs,evaluation.outputs],[29,77])
  assert.deepEqual([...assets.commands,...evaluation.commands].map(c=>c.exit),[0,0,0,0])
  const [start,resume,check]=evaluation.commands
  assert.equal(start.command,resume.command+' --max-worlds 1')
  assert.equal(resume.command,check.command)
})

test('both reader downloads are unchanged copies of the book files',()=>{
  for(const [source,dest] of [['LICENSE.md','BOOK-LICENSE.txt'],['THIRD_PARTY_NOTICES.md','THIRD_PARTY_NOTICES.txt']]){
    assert.deepEqual(notice(dest),read(source),rebuild)
    assert.ok(header.includes(hash(read(source))))
  }
})

test('distinguish package-specific declarations, missing neighbour files and matching wheel names',()=>{
  const entries = new Map(blocks.map(block=>[block.split('\n')[0],block]))
  const cases = filter => blocks.filter(filter).map(block=>block.split('\n')[0]).sort()
  assert.deepEqual(cases(b=>b.includes('包内 MIT 声明')),
    ['operation-order-v1.zip','revision-ledger-v1.zip','shop-count-v1.zip'])
  assert.deepEqual(cases(b=>b.includes('未放在同一目录')),[])
  assert.deepEqual(cases(b=>b.includes('专门说明本实验的材料')),[
    'mimo-evidence-v1.zip','neural-networks-v1.zip','seed-code-companion-v1.zip'
  ])
  assert.deepEqual(cases(b=>b.includes('补入来源说明前的 SHA-256')),[
    'doorway-assets-v1.zip','doorway-evaluation-v1.zip','star-surface-workflow-v1.zip','translation-source-v1.zip'
  ])
  assert.match(entries.get('parallel-pairs.zip'),/查来源记录/)
  assert.match(entries.get('two-counter-source-v2.zip'),/外层的 THIRD_PARTY_NOTICES/)
  const names = [...header.matchAll(/来自 ([^\n]+)\n  wheel SHA-256  ([0-9a-f]{64})/g)]
  assert.deepEqual(names.map(r=>r[1]),['assistant-workbook.zip','llm-evidence-assistant-0.1.0.dev2-local.zip'])
  assert.notEqual(names[0][2],names[1][2])
})
