import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { solveCoordinate, showValue, trials } from '../docs/.vitepress/theme/utils/acoustic-step.mjs'

const read = name => readFileSync(name,'utf8')
const catalog = JSON.parse(read('docs/.vitepress/theme/data/catalog.json'))
const proof = JSON.parse(read('research/first-edition-review/model-report-versions-20261227.json'))

test('every cited model report has a source for the revision observed during review',()=>{
  const seen=new Set()
  let positions=0
  const latest=new Map(proof.arxiv.map(([id,rev])=>[id,rev]))
  const old=proof.evidence.coverage
  for(const page of catalog.filter(p=>p.kind==='model')){
    const references=page.sources.map(s=>s.url.match(/^https:\/\/arxiv\.org\/(?:html|pdf|abs)\/(\d+\.\d+)(v\d+)$/)).filter(Boolean)
    for(const [,id,rev] of references){
      seen.add(id)
      positions++
      assert.ok(references.some(r=>r[1]===id&&r[2]===latest.get(id)),page.id+' '+id)
      if (id in old.earlierOnly) {
        assert.ok(proof.evidence.files[id+rev],id+rev)
        assert.ok(references.some(r=>r[1]===id&&r[2]===old.earlierOnly[id][0][2]))
      }
    }
  }
  assert.equal(positions,old.arxivPositions+Object.keys(old.earlierOnly).length)
  assert.deepEqual(seen,new Set(latest.keys()))
})

test('the scalar example follows the v2 forward step, including the sign of the empty condition',()=>{
  const {forward,guided,reversedSignAtSameStart}=proof.evidence.example
  function fraction(s){const [a,b]=s.split('/').map(Number);return a/b}
  const first=solveCoordinate(0,1)
  assert.equal(first.v,fraction(guided))
  assert.equal(first.current,fraction(forward))
  // Keep the inverse example on the same exact grid as the displayed points.
  assert.equal(first.from*800-first.dx*800,fraction(reversedSignAtSameStart)*800)
  assert.equal(showValue(first.from-first.dx),'0.26875')
  assert.equal(showValue(first.current),'0.13125')
  assert.equal(showValue(first.v),'−0.55')
  assert.equal(showValue(-0),'0')
  const page=read('docs/zh-cn/models/voxtral-tts.md')
  for(const n of ['0.13125','0.26875','-0.06875','2603.25551v1#page=6','2603.25551v2#page=6','<AcousticStep />'])
    assert.ok(page.includes(n))
})

test('all nine positions in each of the three examples agree with the independent closed forms',()=>{
  assert.equal(trials.length,3)
  for (const [pick,change] of [[0,-11],[1,11],[2,0]]) {
    for(let n=0;n<=8;n++){
      const d=solveCoordinate(pick,n)
      assert.equal(d.step,n)
      assert.equal(d.current,(32+change*n)/160)
      assert.equal(d.from,n?(32+change*(n-1))/160:null)
      assert.equal(d.t,n/8)
      assert.equal(d.dx,change/160)
      assert.equal(d.v,change/20)
      assert.ok(Math.abs(1.2*d.c-0.2*d.u-d.v)<1e-14)
      assert.equal(d.points.length,9)
      for(const [i,p] of d.points.entries()){
        assert.equal(p.t,i/8)
        assert.equal(p.x,(32+change*i)/160)
        assert.ok(-0.4<=p.x&&p.x<=0.8)
      }
    }
  }
})

test('no movement beyond the eight steps or between presets',()=>{
  for (const bad of [-1,.5,9,NaN,Infinity,null,true,'1',undefined]){
    assert.throws(()=>solveCoordinate(bad,0),RangeError)
    assert.throws(()=>solveCoordinate(0,bad),RangeError)
  }
  assert.throws(()=>solveCoordinate(3,1),RangeError)
})
