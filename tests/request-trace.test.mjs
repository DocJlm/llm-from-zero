import test from 'node:test'
import assert from 'node:assert/strict'
import { traceStep, names } from '../docs/.vitepress/theme/utils/request-trace.mjs'

test('Lab23 四条记录共 22 次选择，回放只接入上一枚，不重抽', () => {
  const paths = { greedy:'1346', base:'134513130123', filtered:'1346', truncated:'13' }
  assert.deepEqual(Object.keys(names),Object.keys(paths))
  for(const [name,ids] of Object.entries(paths)){
    const prefix = ['<BOS>','我']
    for(let i=1;i<=ids.length;i++){
      const r=traceStep(name,i)
      assert.equal(r.count,ids.length)
      assert.deepEqual(r.prefix,prefix)
      assert.equal(r.picked.join(''),ids.slice(0,i))
      assert.equal(r.visible,r.selected===6 ?
        prefix.slice(2).join('') : [...prefix.slice(2),r.token].join(''))
      assert.equal(r.status,i<ids.length?'继续':ids.endsWith('6')?'遇到 EOS':'用完新增预算')
      if(r.interval)assert.ok(r.interval[0]<=r.draw && r.draw<r.interval[1])
      prefix.push(r.token)
    }
  }
})

test('同一前缀与同一抽签数，过滤改变的是抽签区间', () => {
  const x=traceStep('base',4), y=traceStep('filtered',4)
  assert.deepEqual(x.prefix,y.prefix)
  assert.equal(x.draw,y.draw)
  assert.ok(Math.abs(x.interval[0]-.07)<1e-12 && Math.abs(x.interval[1]-.1)<1e-12)
  assert.deepEqual(y.interval,[0,1])
  assert.equal(x.visible,'学AI。你')
  assert.equal(y.visible,'学AI。')
  assert.equal(traceStep('greedy',4).draw,null)
  assert.equal(traceStep('base',12).visible,'学AI。你学AI学AI我学用AI')
})

test('不允许越过预算，不能从另一条记录借步', () => {
  for (const args of [['greedy',5],['truncated',3],['base',0],['filtered',1.2],['toString',1]])
    assert.throws(()=>traceStep(...args),RangeError)
  traceStep('greedy',1).picked.push(9)
  assert.deepEqual(traceStep('greedy',1).picked,[1])
})
