import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {compareCodes} from '../docs/.vitepress/theme/utils/vq-positions.mjs'
const data=JSON.parse(readFileSync('docs/.vitepress/theme/data/vq-positions.json'))
const { grids, anchor, trials }=data

test('the same count need not cover the same positions',()=>{
  const r=compareCodes(grids,55)
  assert.equal(r.first,26)
  assert.equal(r.second,26)
  assert.deepEqual(r.counts,[30,8,8,18])
  assert.equal(r.cells.filter(c=>c.a!==c.b).length,29)
})
test('all 64 code labels on both grids have consistent margins',()=>{
  const [a,b]=grids.map(g=>g.flat())
  for(let i=0;i<64;i++) {
    const r=compareCodes(grids,i)
    assert.equal(r.counts.reduce((x,y)=>x+y,0),64)
    assert.equal(r.first,a.filter(v=>v===i).length)
    assert.equal(r.second,b.filter(v=>v===i).length)
    assert.equal(r.counts[3],a.filter((v,j)=>v===i&&b[j]===i).length)
  }
  assert.equal(new Set([...a,...b]).size,18)
})
test('both swaps preserve every code frequency, while different codes change the saved output',()=>{
  const [y,x]=anchor
  assert.equal(grids[0][y][x],55)
  for(const r of trials){
    const [v,u]=r.other,copy=structuredClone(grids[0])
    assert.equal(copy[v][u],r.code)
    const tmp=copy[v][u]
    copy[v][u]=copy[y][x]
    copy[y][x]=tmp
    assert.deepEqual(copy.flat().sort((a,b)=>a-b),grids[0].flat().sort((a,b)=>a-b))
    assert.equal(r.changes,r.code===55?0:2)
    assert.equal(r.mae>0,r.changes===2)
    assert.ok(r.maximum>=r.mae)
  }
})
test('reject invalid grid geometry and out-of-range codes',()=>{
  assert.throws(()=>compareCodes(grids,64),RangeError)
  assert.throws(()=>compareCodes(grids.slice(1),55),RangeError)
  const copy=structuredClone(grids)
  copy[1][7][4]=-1
  assert.throws(()=>compareCodes(copy,0),RangeError)
})
