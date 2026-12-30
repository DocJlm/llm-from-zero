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
const homes = json(dir+'reader-packages-20261229.json').archives
const homeAppendix = Object.entries(homes).map(([path,r]) => {
  assert.ok(!entries.has(path))
  entries.set(path,{ original:r.before, reader:r.after, bytes:r.bytes })
  return '\n\n'+path+'\n  路径修订版  '+r.after+'\n  原包        '+r.before
}).join('')
const publicDir = 'docs/public/'
const guide = read(publicDir+'notices/reader-versions.txt').toString().replace(/^\uFEFF/, '')
const chart = new Map(read(publicDir+'labs/archive-checksums.txt').toString().trim().split('\n')
  .map(row => [row.slice(66), row.slice(0,64)]))
const routes = json('scripts/pages-downloads.json')
const workbooks = json('docs/.vitepress/application-versions.json')
const revision = json(dir+'application-packs-20261227.json')
const patch = json(dir+'cache-workbook-20261227.json')
const voice = json('docs/.vitepress/voice-version.json')
const updated = workbooks.find(row=>row.path==='labs/application-retrieval/application-retrieval.zip')
const originalBytes = revision.archives['application-retrieval'].previousBytes
const supplements = json('docs/.vitepress/notice-versions.json')
const replacement = name => [updated,voice,...supplements].find(x=>x.path===name)
const current = (name,row) => {
  const later = replacement(name)
  return later ? {reader:later.current, bytes:later.bytes} : row
}
const hex = text => createHash('sha256').update(text).digest('hex')

test('the reader version list matches the active downloads, retaining distinct original hashes',()=>{
  const [title, instructions, ...sections] = guide.trim().split('\n\n')
  assert.equal(title,'《零基础入门大模型》实验下载版本对照')
  assert.match(instructions,/answer-pairs\.zip/)
  assert.equal(Object.keys(homes).length,3)
  assert.equal(sections.length,19)
  assert.equal(entries.size,19)
  const seen = new Set()
  for (const section of sections) {
    const [name, current, original] = section.split('\n')
    assert.ok(!seen.has(name) && entries.has(name))
    seen.add(name)
    const row = entries.get(name)
    assert.equal(current,'  路径修订版  '+row.reader)
    assert.equal(original,'  原包        '+row.original)
    assert.notEqual(row.reader,row.original)
    const later = replacement(name)
    const live = later?.current ?? row.reader
    if (later) assert.equal(later.previous,row.reader)
    if (name===updated.path) {
      assert.equal(updated.previous,row.reader)
      assert.equal(originalBytes,row.bytes)
    }
    assert.equal(chart.get(name),live)
    assert.equal(sha(publicDir+name),live)
    assert.equal(statSync(url(publicDir+name)).size,later?.bytes ?? row.bytes)
    assert.ok(!routes.history.some(x=>x.path===name))
  }
  const attachments = routes.release.filter(r=>entries.has(r.path))
  assert.equal(attachments.length,5)
  for (const item of attachments) {
    const r = current(item.path,entries.get(item.path))
    assert.equal(item.bytes,r.bytes)
    assert.equal(item.sha256,r.reader)
  }
  assert.ok(read('docs/zh-cn/resources/index.md').toString().includes('](/notices/reader-versions.txt)'))
})

test('all revised sidecars and the two warehouse download tables identify their own bytes',()=>{
  assert.equal(index.packages,sha(dir+'reader-paths-20261214.json'))
  for (const [name, record] of Object.entries(index.files)) {
    if (name.endsWith('.zip')) continue
    if (name==='docs/public/notices/reader-versions.txt') {
      const note = 'speech-generation.zip 现用版仅附合成记录与本地复现代码，不附录音。下列两版仅供对照，现用版 SHA-256 为 '+voice.current+'。\n'
      const added = '星形曲面工作流、门洞推理资产、门洞评估和预约翻译源码包已补入 THIRD_PARTY_NOTICES.md。下列 star-surface-workflow-v1.zip 的路径修订版也已更新。四份包补入前后的 SHA-256 见 experiment-packages.txt。\n'
      assert.ok(guide.includes(added) && guide.includes(note))
      const newer = read(name).toString()
      assert.ok(newer.endsWith(homeAppendix+'\n'))
      const earlier = newer.replace(homeAppendix,'').replace(note,'').replace(added,'')
        .replace('两版的数据样例、模型权重、作答和评分保持原样。训练系统包的 Lab67 恢复程序还更新了原报告的校验值，两份检查点中的程序摘要随之改变。各包所含材料不同，详见包内说明。','两版的实验程序、数据样例、模型权重、作答和评分保持原样。各包所含材料不同，详见包内说明。')
      assert.equal(hex(earlier),patch.guide)
      assert.equal(hex(earlier.replace(updated.current,patch.previous)),revision.guide)
      assert.ok(revision.update.includes(patch.previous))
      assert.equal(patch.update,revision.update.replace(patch.previous,updated.current))
      const prior = earlier.replace(patch.update+'\n','')
      assert.equal(Buffer.byteLength(prior),record.bytes)
      assert.equal(hex(prior),record.reader)
      continue
    }
    if (name==='docs/public/labs/130-glmv-curriculum-sampling/SHA256SUMS.txt') {
      const handout=json(dir+'glmv-handout-20261228.json')
      const path='labs/130-glmv-curriculum-sampling/glmv-curriculum-sampling-v3.zip'
      assert.equal(chart.get(path),handout.current)
      assert.equal(sha(publicDir+path),handout.current)
      assert.equal(statSync(url(publicDir+path)).size,handout.bytes)
      assert.equal(chart.get(path.replace('-v3.zip','-v2.zip')),handout.previous)
      assert.equal(sha(name),handout.sums)
      const line=handout.current+'  '+path.split('/').at(-1)+'\n'
      const full=read(name).toString()
      assert.equal(full.split(line).length,2)
      const prior=full.replace(line,'')
      assert.equal(Buffer.byteLength(prior),record.bytes)
      assert.equal(hex(prior),record.reader)
      continue
    }
    if (name==='docs/public/labs/154-star-surface/SHA256SUMS.txt') {
      const item = supplements.find(s=>s.path.startsWith('labs/154-'))
      const now = read(name).toString()
      assert.equal(now.split(item.current).length,2)
      assert.equal(Buffer.byteLength(now),record.bytes)
      assert.equal(hex(now.replace(item.current,item.previous)),record.reader)
      continue
    }
    if (name !== 'scripts/pages-downloads.json') {
      assert.equal(sha(name),record.reader,name)
      continue
    }
    // Recover the exact delivery plan before the reader-only log adjustments.
    const [rl] = Object.keys(homes).filter(path => routes.release.some(row=>row.path===path))
    assert.equal(rl,'labs/reinforcement-experiments/reinforcement-experiments.zip')
    const row = homes[rl]
    const render = (bytes,sha256) => JSON.stringify({path:rl,bytes,sha256},null,2).replaceAll('\n','\n    ')
    const currentPlan = read(name).toString()
    const newRow = render(row.bytes,row.after)
    assert.equal(currentPlan.split(newRow).length,2)
    let beforeNotices = currentPlan.replace(newRow,render(row.oldBytes,row.before))
    for(const s of supplements){
      const after = JSON.stringify({path:s.path,bytes:s.bytes,sha256:s.current},null,2).replaceAll('\n','\n    ')
      const prior = JSON.stringify({path:s.path,bytes:s.previousBytes,sha256:s.previous},null,2).replaceAll('\n','\n    ')
      assert.equal(beforeNotices.split(after).length,2)
      beforeNotices = beforeNotices.replace(after,prior)
    }
    // Undo the later Lab133 and Lab91 exports, then verify both earlier tables.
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
    const previous = beforeNotices.replace(entry.sha256,archive.previous)
      .replace(updated.current,updated.previous)
      .replace('"bytes": '+updated.bytes+',','"bytes": '+originalBytes+',')
      .replace('"bytes": '+entry.bytes+',','"bytes": 9043268,')
    assert.equal(Buffer.byteLength(previous),record.bytes)
    assert.equal(createHash('sha256').update(previous).digest('hex'),record.reader)
    const pins = new Map([
      ['5e69310f75430d14b43112a9f0425b206232df61c3671e22eb0a74b01e3b06a7',revision.plan],
      ['39397294e075ba21fe2793ebe5a119c7d33ee23ad837d281d917d6c6bade002c',
       'b16c7641f170a70534c0b25f96c20a13b5b7f3ca7ab8b1c68c0c54e6f2a7f343']
    ])
    assert.equal(updated.current,patch.current)
    assert.deepEqual(updated.retired,[patch.previous,patch.intermediate])
    const lastTable = beforeNotices.replace(updated.current,patch.previous)
      .replace('"bytes": '+updated.bytes+',','"bytes": '+patch.previousBytes+',')
    assert.equal(hex(lastTable),pins.get(record.reader))
    // Reconstruct the two original entries, including the older Lab95 fixture refresh.
    const [retrieval,study,evidence]=workbooks
    assert.equal(retrieval,updated)
    assert.equal(study.retired.length,1)
    for (const row of [study,evidence]) {
      assert.equal(chart.get(row.path),row.current)
      assert.equal(sha(publicDir+row.path),row.current)
      assert.equal(statSync(url(publicDir+row.path)).size,row.bytes)
    }
    const previousWorkbooks=[retrieval,{
      path:study.path,previous:study.retired[0],current:study.previous,bytes:study.previousBytes
    }]
    assert.equal(hex(JSON.stringify(previousWorkbooks,null,2)+'\n'),patch.index)
    const first = previousWorkbooks.map(row=>row.path===updated.path
      ? {path:row.path,previous:row.previous,current:patch.previous,bytes:patch.previousBytes} : row)
    assert.equal(hex(JSON.stringify(first,null,2)+'\n'),revision.index)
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
