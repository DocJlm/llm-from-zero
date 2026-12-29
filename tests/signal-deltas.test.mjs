import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import {seriesFor,indexAt} from '../docs/.vitepress/theme/utils/signal-deltas.mjs'
const read=p=>JSON.parse(readFileSync(p,'utf8'))
const pairs=read('docs/.vitepress/theme/data/signal-deltas.json')
const {signal}=read('research/first-edition-review/part16-audio-record/lesson.json')
test('六对逐位置差值平均后能回到整段记录',()=>{
  assert.equal(pairs.length,6)
  for(const [i,pair] of pairs.entries()){
    const row=signal[i]
    assert.deepEqual([pair.left,pair.right],[row.left,row.right])
    for(const key of ['mel','encoder']){
      const a=seriesFor(pair,key)
      assert.equal(a.values.length,key==='mel'?row.mel_frames:row.positions)
      const mean=a.values.reduce((s,x)=>s+x,0)/a.values.length
      assert.ok(Math.abs(row[key+'_mean_abs']-mean)<3e-7)
      if(a.peak===0)assert.equal(a.firstPeak,null)
      else assert.equal(a.values[a.firstPeak],a.peak)
    }
  }
})
test('同一秒的两处索引按时间对齐，奇数帧向前取整',()=>{
  const mel=seriesFor(pairs[3],'mel'),enc=seriesFor(pairs[3],'encoder')
  assert.equal(mel.values[indexAt(1000,mel)],.00000034)
  assert.equal(enc.values[indexAt(1000,enc)],.55732626)
  assert.equal(indexAt(990,enc),49)
  assert.equal(indexAt(2000,enc),99)
  assert.equal(indexAt(-1,mel),0)
  assert.throws(()=>indexAt(NaN,mel),RangeError)
})
test('拒收非有限差值与错误的两档长度',()=>{
  assert.throws(()=>seriesFor({mel:[0],encoder:[0]},'mel'),/grid/)
  assert.throws(()=>seriesFor({mel:[0,Infinity],encoder:[0]},'mel'),/invalid/)
})
