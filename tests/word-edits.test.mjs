import { test } from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {alignWords} from '../docs/.vitepress/theme/utils/word-edits.mjs'
const read=p=>JSON.parse(readFileSync(p,'utf8'))
const data=read('docs/.vitepress/theme/data/transcript-units.json')
const {english}=read('research/first-edition-review/part16-audio-record/lesson.json')
test('四条朗读的五种条件分别和两份存档计数对齐',()=>{
  let n=0
  for(const row of english)for(const [name,saved] of Object.entries(row.conditions)){
    const words=data[row.id+'/'+name]
    for(const backend of ['whisper','ctc']){
      const a=alignWords(words.reference,words[backend])
      const b=backend==='ctc'?saved.ctc.score:saved.whisper.scores.normalized
      for(const metric of ['distance','S','D','I','N'])assert.equal(a[metric],b[metric])
      assert.deepEqual(a.script.flatMap(v=>v.ri===null?[]:[v.ref]),words.reference)
      assert.deepEqual(a.script.flatMap(v=>v.hj===null?[]:[v.hyp]),words[backend])
      n++
    }
  }
  assert.equal(n,40)
})
test('空参考不产生词错误率，插入会让非空例超过百分之百',()=>{
  assert.equal(alignWords([],[]).wer,null)
  assert.equal(alignWords([],['you']).I,1)
  const w=data['5142-33396-0000/relabelled']
  const a=alignWords(w.reference,w.ctc)
  assert.deepEqual([a.S,a.D,a.I,a.N,a.wer],[5,0,1,5,1.2])
})
test('并列的最短编辑路径先走对角线，并保留原下标',()=>{
  assert.deepEqual(alignWords(['a','b'],['b','a']).script.map(r=>r.op),['substitute','substitute'])
  assert.deepEqual(alignWords(['a','a'],['a']).script.map(r=>r.op),['delete','equal'])
  assert.throws(()=>alignWords('ab',[]),TypeError)
  assert.throws(()=>alignWords(Array(1000).fill('a'),Array(1000).fill('b')),RangeError)
})
