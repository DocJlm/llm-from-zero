import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {concealCondition,tryAnswer} from '../docs/.vitepress/theme/utils/missing-condition.mjs'

const read=path=>JSON.parse(readFileSync(path))
const {fixture}=read('docs/.vitepress/theme/data/controlled-comparisons-examples.json')
const audited=read('research/first-edition-review/part17-lab118-audit.json').enumeration
const flip=s=>s==='00' || s==='11' ? 1 : -1
const cell=(f,key)=>f.cells.find(c=>String(c.a)+c.b===key)
const modes=['question','parent']
const asVotes=(s,d)=>{
  const [n,q=1]=s.split('/').map(Number)
  assert.equal(d%q,0)
  return n*(d/q)
}

test('the authored scores, question IDs and groups match the offline exercise',()=>{
  assert.deepEqual(fixture,read('labs/118-controlled-comparisons/author-table-v1.json'))
})

for (const key of ['00','10','01','11']) {
  test('all completions of '+key+' give the audited counts and paired contrasts',()=>{
    const problem=concealCondition(fixture,key)
    const reference=audited.by_hidden_cell[key]
    const tally={question:{},parent:{}}
    for (let i=0;i<256;i++) {
      const bits=i.toString(2).padStart(8,'0')
      const answer=tryAnswer(problem,bits)
      const deltas=[...bits].map((bit,j)=>{
        const get=k=>k===key ? Number(bit) : cell(fixture,k).scores['Q'+(j+1)]
        return (get('11')-get('01'))-(get('10')-get('00'))
      })
      for (const mode of modes) {
        const row=answer[mode], d=mode==='question'?8:12
        const expected=values=>values.reduce((n,v,j)=>n+v*(d===12 && j<4?2:1),0)
        assert.equal(asVotes(row.interaction,d),expected(deltas))
        assert.equal(asVotes(row.mean,d),expected([...bits].map(Number)))
        assert.equal(row.count,reference[mode].counts[row.interaction])
        tally[mode][row.interaction]=(tally[mode][row.interaction]??0)+1
      }
    }
    assert.equal(problem.coefficient,flip(key))
    for (const mode of modes) {
      const {points,zeroCount}=problem[mode]
      assert.deepEqual(tally[mode],reference[mode].counts)
      assert.deepEqual(Object.fromEntries(points.map(t=>[t.value,t.count])),tally[mode])
      assert.equal(zeroCount,reference[mode].zero)
      assert.equal(points[0].value,reference[mode].minimum)
      assert.equal(points.at(-1).value,reference[mode].maximum)
      for (let i=1;i<points.length;i++) assert.equal(points[i].numerator-points[i-1].numerator,1)
    }
  })
  test('never read the hidden scores of '+key+', even after reordering or removing the cell',()=>{
    const copy=structuredClone(fixture)
    const expected=concealCondition(copy,key)
    copy.questions.reverse()
    copy.cells.reverse()
    const hidden=cell(copy,key)
    Object.defineProperty(hidden,'scores',{get(){throw Error('leaked concealed score')}})
    assert.deepEqual(concealCondition(copy,key),expected)
    copy.cells=copy.cells.filter(c=>c!==hidden)
    assert.deepEqual(concealCondition(copy,key),expected)
  })
}
test('invalid groups, cells or hypotheses do not become zero scores',()=>{
  const problem=concealCondition(fixture,'11')
  for(const v of ['101','0111111x','110011111',11001111,null])assert.throws(()=>tryAnswer(problem,v),/binary/)
  assert.throws(()=>concealCondition(fixture,'12'),/invalid_hidden/)
  for (const [edit,error] of [
    [f=>f.questions[3].parent='P1',/invalid_groups/],
    [f=>f.cells.shift(),/missing_known/],
    [f=>f.cells[0].a=true,/invalid_factor/],
    [f=>f.cells.push(f.cells[3]),/duplicate/],
    [f=>f.cells[0].scores.Q2=null,/invalid_known/],
    [f=>f.cells[0].scores.Q2=true,/invalid_known/]
  ]) {
    const copy=structuredClone(fixture)
    edit(copy)
    assert.throws(()=>concealCondition(copy,'11'),error)
  }
})
