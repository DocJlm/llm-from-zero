import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import test from 'node:test'
import { groups, counts, byTurn, gradeChange, pointAfterRounding, size, target } from '../docs/.vitepress/theme/utils/vision-scores.mjs'

const path = 'research/first-edition-review/vision-denominators-20261228'
const proof = JSON.parse(readFileSync(path+'.json'))
const close = (a,b) => assert.ok(Math.abs(a-b)<1e-12,[a,b].join(' / '))
const entries = groups.flatMap(({lengths},i) => lengths.flatMap((n,j) =>
  Array.from({length:n},()=>Array.from({length:j+1},(_,k)=>[i,k+1])).flat()))
function direct(selected, transfer) {
  const marks = entries.map((_,i) => 5 + Number(i===selected) -
    Number(transfer && i===selected-entries[selected][1]+1))
  const mean = a => a.reduce((x,y)=>x+y,0)/a.length
  const averages = []
  for (const field of [0,1]) {
    for (const key of new Set(entries.map(e=>e[field]))) {
      averages.push(mean(marks.filter((_,i)=>entries[i][field]===key)))
    }
  }
  return [mean(marks)-5,mean(averages)-5]
}

test('MM-MT-Bench lengths reproduce the recorded data, including absent turns', () => {
  assert.equal(createHash('sha256').update(readFileSync(path+'.py')).digest('hex'),proof.program)
  assert.equal(entries.length,121)
  assert.deepEqual(byTurn,[92,23,5,1])
  groups.forEach(({key,lengths},i)=>{
    assert.deepEqual(proof.pixtral.groups[key],lengths)
    proof.pixtral.oneMore[key].forEach((fraction,t)=>{
      if(!fraction) {
        assert.equal(counts[i][t],0)
        assert.throws(()=>gradeChange(i,t+1),RangeError)
      } else {
        const [n,d]=fraction.split('/').map(Number)
        close(gradeChange(i,t+1).macro,n/d)
        assert.equal(gradeChange(i,t+1).count,entries.filter(([c,k])=>c===i&&k===t+1).length)
      }
    })
  })
  assert.throws(()=>gradeChange(0,1,true),RangeError)
})

test('Moving one point or adding one agrees with direct averaging for every real position', () => {
  let weight=0, checked=0
  entries.forEach(([c,t],i)=>{
    for(const transfer of t===1?[false]:[false,true]){
      const r=gradeChange(c,t,transfer)
      const [micro,macro]=direct(i,transfer)
      close(r.micro,micro)
      close(r.macro,macro)
      if(!transfer)weight+=r.macro
      checked++
    }
  })
  close(weight,1)
  assert.equal(checked,150)
  close(gradeChange(0,4,true).macro,91/828)
})

test('A point originally inside the label can cross the left side on the integer grid', () => {
  const row=proof.point.tenthMisses.find(r=>r.id==='android_studio_macos_63')
  assert.deepEqual(row.box,target)
  assert.deepEqual(row.size,size)
  const r=pointAfterRounding(10,0)
  assert.deepEqual([r.x.start,r.y.start],[485.4,263.2])
  assert.deepEqual([r.x.saved,r.y.saved],row.grid)
  assert.equal(r.x.end,483.84)
  assert.equal(r.y.end,263.52)
  assert.equal(r.hit,false)
  assert.equal(pointAfterRounding(10,1).hit,true)
  assert.equal(pointAfterRounding(50,0).hit,true)
})

test('All 102 display states follow nearest-grid rounding and inclusive edge comparisons', () => {
  for(let percent=0;percent<=50;percent++){
    for(const digit of [0,1]){
      const r=pointAfterRounding(percent,digit)
      const grid=digit===0?1000:10000
      for (const [i,axis] of [r.x,r.y].entries()){
        const origin=target[i]*100+(target[i+2]-target[i])*percent
        const tick=Math.round(axis.saved*(digit===0?1:10))
        const error=tick*size[i]*100-origin*grid
        assert.ok(-50*size[i]<error && error<=50*size[i])
        close(axis.end,tick*size[i]/grid)
      }
      assert.equal(r.hit,r.x.end>=484 && r.x.end<=498 && r.y.end>=262 && r.y.end<=274)
    }
  }
  assert.throws(()=>pointAfterRounding(12.5,1),RangeError)
  assert.throws(()=>pointAfterRounding(10,2),RangeError)
})

test('SmolVLM and Glimmer point to the same crop explanation, with the old anchor retained', () => {
  const text = path => readFileSync('docs/zh-cn/'+path+'.md','utf8')
  const lesson = text('labs/crop-coordinates')
  assert.equal(lesson.split('{#crop-to-original}').length,2)
  assert.equal(lesson.split('id="沿着裁切顺序换算一次"').length,2)
  for(const page of ['models/smolvlm','papers/glimmer-grounding']) {
    assert.ok(text(page).includes('/zh-cn/labs/crop-coordinates#crop-to-original)'))
  }
})
