// Only the 2 + 2 + 4 teaching fixture. Use votes so all intermediate quantities are integers.
const keys = ['00','10','01','11']
const parents = ['P1','P1','P2','P2','P3','P3','P3','P3']
const ids = parents.map((_,i) => 'Q'+(i+1))
const sign = key => key[0] === key[1] ? 1 : -1
const requireThat = (ok,reason) => { if (!ok) throw new Error(reason) }

function fraction(n,d) {
  let a=Math.abs(n), b=d
  while (b) [a,b]=[b,a%b]
  return d===a ? String(n/a) : (n/a)+'/'+(d/a)
}

function votes(row,weights) {
  return row.reduce((sum,value,i) => sum + value*weights[i],0)
}

function distribution(weights) {
  // Extending every prefix by a zero preserves its sum. A one adds the next weight.
  let counts=[1]
  for (const w of weights) {
    const next=Array(counts.length+w).fill(0)
    counts.forEach((count,i) => {
      next[i]+=count
      next[i+w]+=count
    })
    counts=next
  }
  return counts
}

function describe(known,hidden,weights) {
  const total=weights.reduce((x,y)=>x+y,0)
  const offset=Object.entries(known).reduce((sum,[key,row])=>sum+sign(key)*votes(row,weights),0)
  const points=distribution(weights).map((count,score)=>{
    const numerator=offset+sign(hidden)*score
    return {score, count, numerator, value:fraction(numerator,total)}
  }).sort((a,b)=>a.numerator-b.numerator)
  return {total, offset, weights, points, maximumCount:Math.max(...points.map(p=>p.count)),
          zeroCount:points.find(p=>p.numerator===0)?.count ?? 0}
}

export function concealCondition(fixture,hidden) {
  requireThat(fixture?.schema==='controlled-comparisons-author-table-v1' &&
    fixture.provenance==='author_constructed_not_model_measurements','expected_teaching_table')
  requireThat(keys.includes(hidden),'invalid_hidden_condition')
  requireThat(fixture.questions?.length===8 && ids.every((id,i)=>
    fixture.questions.some(q=>q.id===id && q.parent===parents[i])),'invalid_groups')
  const known={}
  const seen=new Set()
  for (const cell of fixture.cells) {
    requireThat([cell.a,cell.b].every(n=>n===0||n===1),'invalid_factor')
    const key=String(cell.a)+cell.b
    requireThat(!seen.has(key),'duplicate_condition')
    seen.add(key)
    if (key===hidden) continue // do not even read the concealed scores
    requireThat(cell.scores && Object.keys(cell.scores).length===8 && ids.every(id=>
      Object.hasOwn(cell.scores,id) && [0,1].includes(cell.scores[id])),'invalid_known_scores')
    known[key]=ids.map(id=>cell.scores[id])
  }
  requireThat(keys.every(key=>key===hidden||seen.has(key)),'missing_known_condition')
  return {
    hidden, coefficient:sign(hidden),
    question:describe(known,hidden,[1,1,1,1,1,1,1,1]),
    parent:describe(known,hidden,[2,2,2,2,1,1,1,1])
  }
}

export function tryAnswer(problem,bits) {
  requireThat(typeof bits==='string' && /^[01]{8}$/.test(bits),'expected_eight_binary_digits')
  const row=[...bits].map(Number)
  function outcome(rule) {
    const score=votes(row,rule.weights)
    const point=rule.points.find(p=>p.score===score)
    return {score, mean:fraction(score,rule.total), interaction:point.value, count:point.count}
  }
  return {bits, question:outcome(problem.question),parent:outcome(problem.parent)}
}
