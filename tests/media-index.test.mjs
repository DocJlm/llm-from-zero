import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, existsSync } from 'node:fs'
import { createHash, webcrypto } from 'node:crypto'
import lookup from '../docs/.vitepress/theme/data/lab-downloads.data.js'
import files from '../docs/.vitepress/theme/data/media-index.data.js'
import { lookupMaterial } from '../docs/.vitepress/theme/utils/media-index.mjs'
import { fileSHA256, recordedPath } from '../docs/.vitepress/theme/utils/lab-downloads.mjs'

const packs = lookup.load()
const media = files.load()
const root = 'docs/public/'
const sha = bytes => createHash('sha256').update(bytes).digest('hex')
const select = (code, name) => lookupMaterial(packs, media, code, name)
const data = name => readFileSync(root + name)
const credit = name => data(name).toString('utf8')

test('each public teaching file has a readable destination, and no ZIP can mask its digest', () => {
  const paths = new Set()
  const linked = new Set()
  const hashes = Object.keys(media.index)
  let collisions = 0
  for (const hash of hashes) {
    const record = select(hash)
    assert.equal(record.kind, 'media')
    assert.equal(recordedPath(record), null)
    assert.ok(record.count > 0)
    if (record.count > 1) collisions++
    assert.deepEqual(record.groups.flatMap(row => row.paths).sort(), [...media.index[hash].paths].sort())
    for (const g of record.groups) {
      assert.ok(g.title && g.topic)
      assert.ok(existsSync('docs' + g.link.replace(/\/$/, '/index') + '.md'), g.link)
      if (g.credit) assert.ok(credit(g.credit.slice(1)).length)
      for (const name of g.paths) {
        assert.ok(!paths.has(name) && !name.includes('..') && !/[:\\]/.test(name))
        paths.add(name)
        const bytes = data(name)
        assert.equal(bytes.length, record.bytes)
        assert.equal(sha(bytes),hash)
      }
    }
    for (const pkg of record.packages) {
      const actual = packs.find(p => p.hash === pkg.hash)
      assert.equal(pkg.link, actual.lesson.link)
      assert.equal(pkg.name, actual.name)
      linked.add(pkg.name)
    }
  }
  assert.equal(paths.size,2311)
  assert.equal(hashes.length,1980)
  assert.equal(collisions,167)
  assert.equal(linked.size,29)
})

test('the same table at two locations is one byte sequence and belongs to two lessons', async () => {
  const a = data('images/resolution/P1.png')
  const b = data('labs/114-evidence/page-01.png')
  assert.ok(a.equals(b))
  const hash = await fileSHA256(new Blob([a]),webcrypto.subtle)
  const match = select(hash.toUpperCase(), 'renamed.zip')
  assert.equal(match.renamed,true)
  assert.equal(match.count,2)
  assert.equal(match.packages.length,2)
  assert.equal(new Set(match.groups.map(x => x.link)).size,2)
  for (const name of ['P1.png','page-01.png']) assert.equal(select(hash,name).renamed,false)
  b[b.length-1] ^= 1
  assert.equal(select(sha(b),'P1.png').kind,'unknown')
  assert.equal(select(hash.slice(0,63)).kind,'invalid')
  assert.equal(select(sha(data('labs/first-four-labs/first-four-labs.zip')),'P1.png').kind,'current')
})

test('aliasing and cancellation preserve the ambiguity of an observed signal', () => {
  for (const [a,b] of [['alias_3k_8k','alias_5k_8k'],['mono_mean','silence']]) {
    const pair = [a,b].map(n => 'labs/104-audio/'+n+'.wav')
    const raw = data(pair[0])
    assert.ok(raw.equals(data(pair[1])))
    const result = select(sha(raw))
    assert.equal(result.count,2)
    assert.deepEqual(result.groups[0].paths,pair)
    assert.equal(result.groups[0].credit,'/labs/104-audio/ORIGIN.md')
  }
})

test('21 份独立 SVG 各自有可读说明，旧布局与当前导出按字节区分', () => {
  let count = 0, labels = 0
  for (const [hash, entry] of Object.entries(media.index)) {
    for (const path of entry.paths) {
      if (path === 'favicon.svg' || !path.endsWith('.svg')) continue
      const body = data(path).toString('utf8')
      const result = select(hash, '任选的文件名.png')
      count++
      const lines = body.match(/<text /g)
      assert.ok(lines.length > 0)
      labels += lines.length
      assert.match(body, /aria-labelledby="chart-title" aria-describedby="chart-description"/)
      assert.doesNotMatch(body, /(?:MicrosoftYaHei|LastResortHE|STIXSizeOneSym|DejaVuSans)-|<script\b|<image\b/)
      for (const part of result.detail.split('　')) assert.ok(body.includes('>'+part+'<'))
      assert.equal(result.renamed, true)
    }
  }
  assert.equal(count, 21)
  assert.equal(labels, 536)
  const pick = p => select(sha(data(p)))
  assert.match(pick('images/gemini/routing.svg').detail, /初版布局/)
  assert.doesNotMatch(pick('images/gemini/routing-v2.svg').detail, /初版布局/)
  assert.match(pick('images/training/first-lm-loss.svg').detail, /5\.027.*0\.190/)
  const gate = pick('labs/133-index-pool/gate-results.svg')
  assert.match(gate.detail, /0\.398、0\.396、0\.398/)
  assert.deepEqual(gate.packages.map(p => p.name), ['indexpool-v1.zip'])
})

test('distinguish recorded readings, sample-rate changes and generated voice samples', () => {
  const samples = JSON.parse(credit('labs/clock-asr-samples/samples.json')).rows
  let recordings = 0, synthetic = 0
  for (const item of samples) {
    const {original,relabelled,resampled} = item.audio
    assert.equal(original.pcm_sha256,relabelled.pcm_sha256)
    assert.notEqual(original.sha256,relabelled.sha256)
    assert.notEqual(original.pcm_sha256,resampled.pcm_sha256)
    for (const audio of Object.values(item.audio)) {
      const result = select(audio.sha256)
      assert.ok(result.detail.includes(item.reader))
      assert.ok(result.detail.includes(String(audio.rate)+' Hz'))
      assert.equal(result.groups[0].credit,'/labs/clock-asr-samples/CREDITS.txt')
      recordings++
    }
  }
  for (const [hash, row] of Object.entries(media.index)) {
    if (!row.paths[0].startsWith('labs/generated-speech/')) continue
    const result = select(hash)
    assert.equal(result.groups[0].credit,'/labs/generated-speech/CREDITS.txt')
    assert.match(result.detail,/预置声线 (zf_001|af_maple) · 语速参数 [\d.]+/)
    assert.ok(!result.detail.includes('朗读'))
    synthetic++
  }
  assert.equal(recordings,12)
  assert.equal(synthetic,29)
  assert.equal(Object.keys(media.descriptions).length, recordings + synthetic + 21)
})
