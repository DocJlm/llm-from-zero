import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, existsSync } from 'node:fs'
import { createHash, webcrypto } from 'node:crypto'
import { packs, media, data } from './support/media-data.mjs'
import { lookupMaterial } from '../docs/.vitepress/theme/utils/media-index.mjs'
import { fileSHA256, recordedPath } from '../docs/.vitepress/theme/utils/lab-downloads.mjs'

const root = 'docs/public/'
const sha = bytes => createHash('sha256').update(bytes).digest('hex')
const select = (code, name) => lookupMaterial(packs, media, code, name)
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
  assert.equal(paths.size,2282)
  assert.equal(hashes.length,1951)
  assert.equal(collisions,167)
  assert.equal(linked.size,28)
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

test('113 份网页 WAV 均能另存说明，两个提示音实验按各自记录追到文件', () => {
  const names=new Set()
  for(const [hash,item] of Object.entries(media.index)){
    for(const path of item.paths.filter(p=>p.endsWith('.wav'))){
      const match=select(hash,'unnamed.wav')
      const group=match.groups.find(g=>g.paths.includes(path))
      assert.ok(group?.credit?.startsWith('/labs/'),path)
      assert.ok(credit(group.credit.slice(1)).trim().length>0,group.credit)
      names.add(path)
    }
  }
  assert.equal(names.size,113)
  const json=name=>JSON.parse(readFileSync(name,'utf8'))
  const clips=json('docs/.vitepress/theme/data/study-controls.json').clips
  const records=json('labs/169-chime-blocks/processor-results.json').cases
  const reference=json('labs/169-chime-blocks/reference.json')
  const tested=new Set()
  function check(family,file,hash,channels,frames){
    const name='labs/'+family+'/'+file
    const note='labs/'+family+'/'+family+'-origin.txt'
    assert.ok(names.has(name))
    const bytes=data(name)
    assert.equal(sha(bytes),hash)
    assert.equal(bytes.toString('ascii',0,4),'RIFF')
    assert.equal(bytes.toString('ascii',8,16),'WAVEfmt ')
    assert.equal(bytes.readUInt32LE(16),16)
    assert.equal(bytes.readUInt16LE(20),1)
    assert.equal(bytes.readUInt16LE(22),channels)
    assert.equal(bytes.readUInt32LE(24),16000)
    assert.equal(bytes.readUInt16LE(34),16)
    assert.equal(bytes.toString('ascii',36,40),'data')
    assert.equal(bytes.readUInt32LE(40),frames*channels*2)
    assert.equal(bytes.length,44+frames*channels*2)
    const item=select(hash)
    assert.equal(item.groups.find(g=>g.paths.includes(name)).credit,'/'+note)
    assert.equal(item.packages.some(p=>p.name===family+'.zip'),family==='study-controls')
    const lines=credit(note).split(/\r?\n/)
    const i=lines.findIndex(row=>row.startsWith(file+'　'))
    assert.ok(i>=0)
    assert.equal(lines[i+1],hash)
    if(channels===1) assert.ok(lines[i].includes(frames.toLocaleString('en-US')+' 个采样点'))
    tested.add(name)
  }
  assert.deepEqual(clips.map(c=>c.ms),[0,200,0])
  for(const c of clips)check('study-controls',c.clip+'.wav',c.sha256,2,24000)
  assert.equal(records.length,8)
  for(const record of records){
    const row=reference.find(item=>item.case===record.case)
    assert.equal(record.wav_sha256.length,row.files.length)
    record.wav_sha256.forEach((h,i)=>check('chime-blocks',h.slice(0,16)+'.wav',h,1,row.files[i].samples))
  }
  assert.equal(tested.size,11)
})

test('identify recorded readings and keep generated voice files out of public media', () => {
  const samples = JSON.parse(credit('labs/clock-asr-samples/samples.json')).rows
  let recordings = 0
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
  const lesson = JSON.parse(readFileSync('research/first-edition-review/part16-voice-record/lesson.json'))
  const saved = lesson.samples.flatMap(s => s.variants).filter(v => v.file)
  assert.equal(saved.length,29)
  for (const v of saved) {
    assert.ok(!media.index[v.file_sha256])
    assert.ok(!existsSync(root+'labs/generated-speech/'+v.file))
  }
  assert.equal(recordings,12)
  assert.equal(Object.keys(media.descriptions).length, recordings + 21)
})
