import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, statSync } from 'node:fs'
import { createHash } from 'node:crypto'

const url = file => new URL('../' + file, import.meta.url)
const read = file => readFileSync(url(file))
const json = file => JSON.parse(read(file))
const sha = file => createHash('sha256').update(read(file)).digest('hex')
const dir = 'research/first-edition-review/'
const revisions = json(dir+'reader-paths-20261214.json')
const index = json(dir+'reader-revision-index-20261214.json')
const first = json(dir+'lab122-reader-revision-20261214.json')
const entries = new Map(Object.entries(revisions.archives))
entries.set('labs/122-capability-project/capability-project-v2.zip', {
  original:first.source, reader:first.archive, bytes:first.bytes
})
const publicDir = 'docs/public/'
const guide = read(publicDir+'notices/reader-versions.txt').toString().replace(/^\uFEFF/, '')
const chart = new Map(read(publicDir+'labs/archive-checksums.txt').toString().trim().split('\n')
  .map(row => [row.slice(66), row.slice(0,64)]))
const routes = json('scripts/pages-downloads.json')

test('the reader version list matches the active downloads, retaining distinct original hashes',()=>{
  const [title, instructions, ...sections] = guide.trim().split('\n\n')
  assert.equal(title,'《零基础入门大模型》实验下载版本对照')
  assert.match(instructions,/answer-pairs\.zip/)
  assert.equal(sections.length,16)
  assert.equal(entries.size,16)
  const seen = new Set()
  for (const section of sections) {
    const [name, current, original] = section.split('\n')
    assert.ok(!seen.has(name) && entries.has(name))
    seen.add(name)
    const row = entries.get(name)
    assert.equal(current,'  路径修订版  '+row.reader)
    assert.equal(original,'  原包        '+row.original)
    assert.notEqual(row.reader,row.original)
    assert.equal(chart.get(name),row.reader)
    assert.equal(sha(publicDir+name),row.reader)
    assert.equal(statSync(url(publicDir+name)).size,row.bytes)
    assert.ok(!routes.history.some(x=>x.path===name))
  }
  const attachments = routes.release.filter(r=>entries.has(r.path))
  assert.equal(attachments.length,4)
  for (const item of attachments) {
    const r = entries.get(item.path)
    assert.equal(item.bytes,r.bytes)
    assert.equal(item.sha256,r.reader)
  }
  assert.ok(read('docs/zh-cn/resources/index.md').toString().includes('](/notices/reader-versions.txt)'))
})

test('all revised sidecars and the two warehouse download tables identify their own bytes',()=>{
  assert.equal(index.packages,sha(dir+'reader-paths-20261214.json'))
  for (const [name, record] of Object.entries(index.files)) {
    if (name.endsWith('.zip')) continue
    if (name !== 'scripts/pages-downloads.json') {
      assert.equal(sha(name),record.reader,name)
      continue
    }
    // The 16 path repairs predate the Lab133 chart export. Reconstruct that
    // release table byte for byte, changing only the one later attachment.
    const { archive } = json(dir+'plot-labels-20261227.json')
    const matching = routes.release.filter(r => r.path === 'labs/133-index-pool/indexpool-v1.zip')
    assert.equal(matching.length,1)
    const [entry] = matching
    assert.equal(archive.path,entry.path)
    assert.equal(archive.current,entry.sha256)
    assert.equal(archive.bytes,entry.bytes)
    assert.equal(chart.get(entry.path),entry.sha256)
    assert.equal(sha(publicDir+entry.path),entry.sha256)
    assert.equal(statSync(url(publicDir+entry.path)).size,entry.bytes)
    const previous = read(name).toString().replace(entry.sha256,archive.previous)
      .replace('"bytes": '+entry.bytes+',','"bytes": 9043268,')
    assert.equal(Buffer.byteLength(previous),record.bytes)
    assert.equal(createHash('sha256').update(previous).digest('hex'),record.reader)
    assert.equal(sha(name),'d0899014a75f54616b704cc599f6fa75b8ffee42367caafacf34b1ec6a608b67')
  }
  const folder = 'docs/public/labs/157-warehouse-route/'
  for (const version of ['v2','v3']) {
    const assets = json(folder+'download-manifest-'+version+'.json').assets
    assert.equal(assets.length,13)
    for (const row of assets) {
      assert.equal(row.sha256,sha(row.path))
      assert.equal(row.bytes,statSync(url(row.path)).size)
    }
  }
  assert.equal(json(folder+'source-manifest.json').format,'warehouse-source-bundle-v1')
  assert.equal(json(folder+'source-manifest-v2.json').format,'warehouse-source-bundle-v2')
})

test('the companion provenance is checked against the archives originally used',()=>{
  const cap = json('labs/124-research-reporting/project-walk/sources.json').archives
  const paragraph = json('labs/123-assistant-research/paragraphs.json')
  for (const name of ['capability-project-v2','assistant-research-v1']) {
    const source = cap[name]
    assert.equal(entries.get(source.path).original,source.sha256)
    const edited = name === 'capability-project-v2' ? first.changed : Object.keys(entries.get(source.path).edited)
    for (const key of Object.keys(source.members)) assert.ok(!edited.includes(key))
  }
  assert.equal(paragraph.archive,cap['assistant-research-v1'].sha256)
})
