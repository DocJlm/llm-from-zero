import test from 'node:test'
import assert from 'node:assert/strict'
import {stopPlayback} from '../docs/.vitepress/theme/utils/stop-playback.mjs'

const demo={decision:180,queued:320,flush:false,rejectOld:false}
test('Dropping the buffer and dropping late packets solve different problems',()=>{
  const rows=[demo,{...demo,flush:true},{...demo,rejectOld:true},{...demo,flush:true,rejectOld:true}].map(stopPlayback)
  assert.deepEqual(rows.map(x=>x.last),[600,340,540,220])
  assert.deepEqual(rows.map(x=>x.gap),[0,60,0,0])
  assert.deepEqual(rows.map(x=>x.audible),[600,280,540,220])
  assert.equal(stopPlayback({...demo,queued:60}).gap,0)
  assert.equal(stopPlayback({...demo,queued:40}).gap,20)
})

test('All slider and checkbox combinations agree with a discrete 20 ms player',()=>{
  let checked=0
  for(let decision=60;decision<=400;decision+=20)for(let queued=0;queued<=480;queued+=20)
    for(const flush of [false,true])for(const rejectOld of [false,true]){
      const observed=stopPlayback({decision,queued,flush,rejectOld})
      const q=[],played=[]
      for(let t=0;t<1000;t+=20){
        if(t===decision){
          q.push('device','device')
          if(!flush)for(let i=0;i<queued;i+=20)q.push('buffer')
        }
        if(t===decision+100&&!rejectOld)q.push('late','late','late')
        played.push(t<decision?'decision':q.shift()??'gap')
      }
      const end=played.findLastIndex(x=>x!=='gap')+1
      assert.equal(observed.last,end*20)
      assert.equal(observed.audible,played.filter(x=>x!=='gap').length*20)
      assert.equal(observed.gap,observed.last-observed.audible)
      const expanded=observed.segments.flatMap(x=>Array(x.duration/20).fill(x.key))
      assert.deepEqual(expanded,played.slice(0,end))
      assert.ok(observed.last<=1000)
      checked++
    }
  assert.equal(checked,1800)
})

test('Nonintegral frames and ambiguous policies are refused',()=>{
  for(const patch of [{decision:50},{decision:420},{queued:NaN},{queued:-20},{queued:501},{queued:77},
                      {flush:'false'},{rejectOld:0},{decision:'180'},{queued:Infinity}]){
    assert.throws(()=>stopPlayback({...demo,...patch}))
  }
})
