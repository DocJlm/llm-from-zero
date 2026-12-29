import test from 'node:test'
import assert from 'node:assert/strict'
import { reservationRounds } from '../docs/.vitepress/theme/utils/batch-reservations.mjs'

test('两请求上限与 12 槽预留，每轮只给新请求记账一次', () => {
  const frames=reservationRounds('continuous',12)
  assert.deepEqual(frames.map(x=>[x.before,x.added,x.freed,x.reserved]),[
    [0,10,4,6],[6,6,0,12],[12,0,6,6],[6,0,6,0]
  ])
  assert.deepEqual(frames[1].offsets,[0,1,5])
  assert.deepEqual(frames[1].rows.map(x=>x.cached),[3,3,4])
  assert.deepEqual(frames[1].rows.map(x=>x.status),['本轮生成','已完成','本轮生成'])
})

test('C 的等待轮数相同，原因可能不同', () => {
  const fixed=reservationRounds('locked',12)
  const tight=reservationRounds('continuous',10)
  assert.equal(fixed[1].wait,'整批还没结束')
  assert.equal(tight[1].wait,'还差 2 个预留槽')
  assert.deepEqual(fixed.map(f=>f.rows),tight.map(f=>f.rows))
  assert.equal(tight[4].rows[2].input,4)
  assert.equal(tight[3].reserved,0)
})

test('每条请求有限、无重复输出，四条路径都恰好处理 13 行输入', () => {
  for (const mode of ['locked','continuous']) for(const capacity of [10,12]){
    const frames=reservationRounds(mode,capacity)
    assert.equal(frames.reduce((a,r)=>a+r.offsets.at(-1),0),13)
    assert.deepEqual(frames.at(-1).rows.map(x=>x.output),[4,1,2])
    assert.ok(frames.every(r=>r.before+r.added<=capacity && r.reserved>=0))
    assert.equal(frames.at(-1).reserved,0)
  }
  assert.throws(()=>reservationRounds('locked',8),RangeError)
})
