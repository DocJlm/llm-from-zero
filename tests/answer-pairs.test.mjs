import test from 'node:test'
import assert from 'node:assert/strict'
import { readInput, skippedInputs } from './support/sparse-inputs.mjs'
import { createHash } from 'node:crypto'
import { makeGroups, countPairs, frequentAnswers, modes } from '../docs/.vitepress/theme/utils/answer-pairs.mjs'

const sparse=skippedInputs([
  'docs/public/labs/122-capability-project/capability-project-v2.zip',
  'docs/public/labs/answer-pairs/answer-pairs.zip',
  ...['pairs','audit','bundle'].map(name=>'research/first-edition-review/part17-lab122-'+name+'.json'),
  'research/first-edition-review/lab122-reader-revision-20261214.json'
],()=>true)
const bytes = path=>readInput(path,sparse)
const read = path=>JSON.parse(bytes(path))
const digest = path=>createHash('sha256').update(bytes(path)).digest('hex')
const prefix = 'research/first-edition-review/part17-lab122-'
const old = 'docs/.vitepress/theme/data/capability-project-examples.json'
const data = read(old), links = read('docs/.vitepress/theme/data/answer-pairs.json')
const pairs = read(prefix+'pairs.json'), bundle = read(prefix+'bundle.json')

test('Lab122 fixed answers and companion ZIP match the two independent inspections',()=>{
  assert.equal(digest(old),links.viewer)
  assert.equal(digest(prefix+'pairs.json'),links.cases)
  assert.equal(digest(prefix+'audit.json'),links.replay)
  assert.equal(digest('labs/122-capability-project/pair_answers.py'),pairs.source)
  assert.equal(digest('docs/public/labs/122-capability-project/capability-project-v2.zip'),links.archive)
  assert.equal(digest(bundle.archive),bundle.sha256)
  for (const [file,h] of Object.entries(bundle.members)) if(file!=='START.txt')assert.equal(digest(file),h)
  assert.equal(links.answers,560)
  assert.equal(links.groups.length,40)
})

test('Lab122 distinguishes the V2 reader revision from the archived source',()=>{
  const revision = read('research/first-edition-review/lab122-reader-revision-20261214.json')
  const archived = read(prefix+'audit.json').stage.archive
  const current = 'labs/122-capability-project/capability-project-v2.zip'
  const asset = read('scripts/pages-downloads.json').release.filter(r=>r.path===current)
  assert.equal(links.archive, revision.archive)
  assert.equal(links.legacy_archive, archived)
  assert.equal(archived, revision.source)
  assert.notEqual(revision.source, revision.archive)
  assert.deepEqual(asset, [{path:current,bytes:bytes('docs/public/'+current).length,sha256:links.archive}])
  assert.deepEqual([...new Set(pairs.cases.map(r=>r.archive))], [links.archive])
  const page = bytes('docs/zh-cn/labs/capability-project.md').toString()
  const guide = bytes('labs/122-capability-project/PAIR_ANSWERS.md').toString()
  for (const id of [archived, links.archive]) {
    assert.ok(page.includes(id.slice(0,12)))
    assert.ok(guide.includes(id))
  }
})

test('Lab122 36 comparisons by 3 definitions reproduce the ID sets and output histograms',()=>{
  assert.equal(pairs.cases.length,36)
  for (const c of pairs.cases) {
    const groups = makeGroups(data,links,c.model,c.split,c.task)
    for (const mode of Object.keys(modes)) {
      const r = countPairs(groups,mode)
      assert.deepEqual({n:r.n, before:r.before, after:r.after, retention:r.retention, ...r.ids},c[mode])
    }
    for (const side of ['before','after']) {
      const distinct = frequentAnswers(groups,side)
      for (const key of ['a','b']) {
        const normalize = items => items.map(v=>JSON.stringify([v.text,v.stop,v.count])).sort()
        const actual = distinct.filter(x=>x[key]).map(x=>({text:x.answer.raw.text,stop:x.answer.raw.stop_reason,count:x[key]}))
        assert.deepEqual(normalize(actual),normalize(c.by_template[key][side]))
      }
    }
  }
})

test('Lab122 correct twice with one repeated output and an empty denominator for both',()=>{
  const g = makeGroups(data,links,'lora-17081','train','copy')
  assert.deepEqual(g.map(t=>t.truth),[100,101,102,104,105,106,107,108,109,110,111,112])
  assert.deepEqual(frequentAnswers(g,'after').map(x=>[x.answer.value,x.a,x.b]),[['111',12,12]])
  assert.deepEqual(countPairs(g,'question').rows[0],['lost','neither'])
  assert.deepEqual(countPairs(g,'question').rows[10],['gained','kept'])
  assert.deepEqual(countPairs(g,'at_least_one').ids.lost,['g000'])
  assert.equal(countPairs(g,'both').retention,null)
})

test('Lab122 matches by ID, rejects bad groups, missing rows, duplicate IDs and inconsistent scores',()=>{
  const view=(d,l=links)=>makeGroups(d,l,'lora-17081','train','copy')
  const copy=structuredClone(data)
  const a=copy.old_records.base['cpu-old-train']
  a.reverse()
  assert.deepEqual(view(copy),view(data))
  const changed=structuredClone(links)
  const g=changed.groups.find(g=>g.task==='copy'&&g.split==='train')
  g.ids.b=g.ids.a
  assert.throws(()=>view(copy,changed),/wrong pairing/)
  const r=a.find(r=>r.task==='copy')
  r.score.correct=!r.score.correct
  assert.throws(()=>view(copy),/unexpected answer/)
  r.score.correct=!r.score.correct
  a.push(r)
  assert.throws(()=>view(copy),/duplicate/)
  a.pop()
  a.splice(a.indexOf(r),1)
  assert.throws(()=>view(copy),/unexpected answer/)
  assert.throws(()=>countPairs(view(data),'other'),/unknown unit/)
})
