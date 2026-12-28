import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { locateFrame, differenceFromPNG } from '../docs/.vitepress/theme/utils/cifar-snapshots.mjs'

const text = path => readFileSync(path,'utf8').replaceAll('\r\n','\n')
const json = path => JSON.parse(text(path))
const review = 'research/first-edition-review/'
const [cifar,oldStar] = json(review+'reader-runs-20261227-examples.json').entries.map(r=>r.record)
const [star] = json(review+'package-companions-20261228-runs.json').records
const source = 'docs/.vitepress/theme/data/cifar-observations.json'
const lesson = json(review+'part16-c-native/lesson.json')
const snapshots = json(source)
const chapter = text('docs/zh-cn/course/16-multimodal/image-diffusion.md')
const sha = bytes => createHash('sha256').update(bytes).digest('hex')

test('the two offline examples use current downloads, published frames and the rehearsed code',()=>{
  const sums = text('docs/public/labs/archive-checksums.txt').split('\n')
  const revision=json('docs/.vitepress/notice-versions.json').find(r=>r.path===star.zip)
  assert.equal(oldStar.zip,star.zip)
  assert.equal(oldStar.sha256,revision.previous)
  assert.equal(star.sha256,revision.current)
  assert.equal(star.members,oldStar.members+1)
  assert.deepEqual(star.evidence,oldStar.evidence)
  assert.deepEqual(star.commands.map(c=>[c.command,c.exit]),oldStar.commands.map(c=>[c.command,c.exit]))
  for(const row of [cifar,star]) assert.ok(sums.includes(row.sha256+'  '+row.zip))
  assert.equal(sha(readFileSync(source)),cifar.evidence.arrayPrefixes)
  assert.equal(sha(readFileSync(review+'part16-c-native/lesson.json')),cifar.evidence.lesson)
  const example=chapter.split('{#which-state}')[1].split('```python\n')[1].split('\n```')[0]
  assert.equal(sha(example),cifar.commands[0].snippet)
  assert.deepEqual(cifar.commands[0].stdout,['809 799 True','799 789 False'])
})

test('input comes from the preceding update, estimates use this call, final uses the last call',()=>{
  let n=0
  for(const [route,rows] of Object.entries(lesson.routes)){
    const count=Number(route.match(/\d+$/)[0])
    const schedule=Array.from({length:count},(_,i)=>999-i*1000/count)
    rows.forEach(({times,frames,initial_sha256},slot)=>{
      const lookup=snapshots.routes[route][slot]
      assert.equal(lookup.state_999,initial_sha256.slice(0,12))
      for(const [position,time] of [...times,undefined].entries()){
        const final=position===6
        const index=schedule.indexOf(time)
        if(!final)assert.ok(index>=0)
        for(const view of ['state','clean']){
          const point=locateFrame(route,time,view,final)
          const key=final?'final':view+'_'+time
          assert.equal(point.key,key)
          assert.ok(frames[key])
          assert.match(lookup[key],/^[0-9a-f]{12}$/)
          if(final)assert.deepEqual(point,{key,source:'update',from:schedule.at(-1),to:-1})
          else if(view==='clean')assert.deepEqual(point,{key,source:'estimate',from:time})
          else if(position===0)assert.deepEqual(point,{key,source:'initial'})
          else assert.deepEqual(point,{key,source:'update',from:schedule[index-1],to:time})
          if(!final||view==='state')n++
        }
      }
    })
  }
  assert.equal(n,156)
  assert.throws(()=>locateFrame('ddim50',9,'state',false),RangeError)
  assert.throws(()=>locateFrame('ddim333',999,'state',false),RangeError)
})

test('the displayed integer PNG difference and the unrounded difference use distinct inputs',()=>{
  for(const [i,sample] of cifar.evidence.paired.entries()){
    assert.equal(sample.floatDifference,lesson.display_float_mean_absolute_difference[i].ddim100_ddim50)
    assert.equal(snapshots.pixelSums[i],sample.pixelSum)
    const d=differenceFromPNG(sample.pixelSum)
    assert.equal(d,sample.pixelSum/783360)
    assert.notEqual(d,sample.floatDifference)
    assert.ok(Math.abs(d-sample.floatDifference)<=1/255)
  }
  assert.equal(differenceFromPNG(snapshots.pixelSums[1]).toFixed(5),'0.00975')
  assert.equal(cifar.evidence.paired[1].floatDifference.toFixed(5),'0.00973')
})

test('the diagnostic lesson preserves checkpoint selection, missing objects and complete failures',()=>{
  const p=text('docs/zh-cn/labs/star-surface.md')
  const {partial,final,selected,recovery}=star.evidence
  const expected=star.commands.filter(c=>c.exit===0).map(c=>'python -B '+c.command)
  const commands=p.split('## 6.')[1].split('## 7.')[0].split('\n').filter(l=>l.startsWith('python -B '))
  assert.deepEqual(commands,expected)
  assert.equal(selected.step,3)
  assert.equal(selected.parameter_sha256,final.parameter_sha256)
  assert.deepEqual(recovery.steps_compared,[4,5,6])
  assert.deepEqual([partial,final].map(x=>[x.total,x.successes,x.runtime_errors,x.complete]),[[4,0,0,false],[4,0,0,true]])
  assert.deepEqual([partial,final].map(x=>x.records.filter(r=>r.status==='missing').length),[3,0])
  assert.ok(final.records.every(r=>r.status==='no_surface'&&r.included_in_denominator))
  assert.equal(final.material_error_observed_mean,null)
})
