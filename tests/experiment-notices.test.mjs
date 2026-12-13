import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { basename } from 'node:path/posix'
import { test } from 'node:test'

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
  assert.deepEqual(cases(b=>b.includes('未放在同一目录')),[
    'doorway-assets-v1.zip','doorway-evaluation-v1.zip','star-surface-workflow-v1.zip','translation-source-v1.zip'
  ])
  assert.match(entries.get('parallel-pairs.zip'),/查来源记录/)
  assert.match(entries.get('two-counter-source-v2.zip'),/外层的 THIRD_PARTY_NOTICES/)
  const names = [...header.matchAll(/来自 ([^\n]+)\n  wheel SHA-256  ([0-9a-f]{64})/g)]
  assert.deepEqual(names.map(r=>r[1]),['assistant-workbook.zip','llm-evidence-assistant-0.1.0.dev2-local.zip'])
  assert.notEqual(names[0][2],names[1][2])
})
