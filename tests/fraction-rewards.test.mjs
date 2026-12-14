import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { compareRewards } from '../docs/.vitepress/theme/utils/fraction-rewards.mjs'

const read = p => JSON.parse(readFileSync(new URL('../'+p, import.meta.url)))
const data = read('docs/.vitepress/theme/data/fraction-rewards.json')
const saved = read('research/manifests/self-qwen3-checks-20261214.json').evidence.rewards
const known = saved.illustrative_sums.filter(row => row.gold === '4')

test('all eight fixed inputs match the CPU trace including the actual numeric capture', () => {
  assert.equal(known.length,8)
  assert.deepEqual(data.map(r=>[r.field,r.first,r.parts,r.sum]),
    known.map(r=>[r.field,r.numeric_capture,r.parts,r.sum]))
})

test('a matched numerator reverses the ordering for 8/2 and 4/2', () => {
  const a=compareRewards(data,'4/2','parts')
  assert.deepEqual(a.rows.map(r=>[r.read,r.rest,r.sum]),[['8','/2',-4.5],['4','/2',0.5]])
  assert.equal(a.winner,'乙得分高')
  const b=compareRewards(data,'4/2','lab')
  assert.deepEqual(b.rows.map(r=>[r.read,r.rest,r.sum]),[['8/2','',1.1],['4/2','',0.1]])
  assert.equal(b.winner,'甲得分高')
})

test('the first number cannot distinguish a range of different denominators', () => {
  const pairs=['4/2','4/0','4/1']
  assert.deepEqual(pairs.map(k=>compareRewards(data,k,'parts').rows[1].sum),[.5,.5,.5])
  assert.deepEqual(pairs.map(k=>compareRewards(data,k,'lab').rows[1].sum),[.1,0,1.1])
})

test('Lab63 compares the entire value and separates syntax from numerical error', () => {
  for(const [field,score,value] of [['4/1',1.1,'4'],['4.0',1.1,'4'],['4',1.1,'4'],['5',.1,'5'],
                                   ['4/2',.1,'2'],['4/0',0,null],['4e1',0,null]]) {
    const trial=compareRewards(data,field,'lab')
    assert.deepEqual(trial.rows.map(r=>r.field),['8/2',field])
    assert.equal(trial.rows[1].sum,score)
    assert.equal(data.find(t=>t.field===field).value,value)
    assert.equal(trial.winner,score===1.1?'两份同分':'甲得分高')
  }
})

test('no arbitrary expression evaluation, invalid choices or mismatched trace rows', () => {
  for(const bad of ['2+2','8/2','4/3','',null]) assert.throws(()=>compareRewards(data,bad,'lab'))
  assert.throws(()=>compareRewards(data,'4','outside'))
  assert.throws(()=>compareRewards(data.slice(1),'4','parts'))
  const corrupt=structuredClone(data)
  corrupt[0].parts[1]=0
  assert.throws(()=>compareRewards(corrupt,'4','parts'))
})
