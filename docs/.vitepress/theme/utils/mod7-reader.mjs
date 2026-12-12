export const modes = {
  clean: '原顺序',
  reverse: '整对倒序',
  rotate_y: '只移答案'
}

const value = (a,b,x) => (a*x+b)%7

// The stored score always uses the original rule. Solve the *visible* pairs
// independently so that an impossible prompt never silently gets a new label.
export function compatibleRules(pairs,q) {
  let rules = Array.from({length:42},(_,i)=>({ a:1+Math.floor(i/7), b:i%7 }))
  const counts = [rules.length]
  for (const [x,y] of pairs) {
    rules = rules.filter(({a,b})=>value(a,b,x)===y)
    counts.push(rules.length)
  }
  const rule = rules.length===1 ? rules[0] : null
  const outputs = [...new Set(rules.map(({a,b})=>value(a,b,q)))].sort((x,y)=>x-y)
  return { counts, rule, outputs, target:outputs.length===1 ? outputs[0] : null }
}

export function observe(question, k, mode) {
  if (![0,1,2,4].includes(k) || !Object.hasOwn(modes, mode) || (k < 2 && mode !== 'clean')) {
    throw new RangeError('无此评测条件')
  }
  const row = question.cases[mode + k]
  const normal = question.cases['clean' + k]
  if (!row || row.ids.length !== 2*k+1 || row.ids.at(-1) !== question.q || row.answers.length !== 5) {
    throw new Error('评测记录与题号不一致')
  }
  const pairs = Array.from({length:k}, (_,i)=>[row.ids[2*i],row.ids[2*i+1]-7])
  const visible = compatibleRules(pairs, question.q)
  const remaining = [0,1,2,3,4,5,6].filter(n=>!pairs.some(([,y])=>n===y))
  const responses = row.answers.map((value,i)=>({
    value, hit:value===question.answer, changed:value!==normal.answers[i], original:normal.answers[i]
  }))
  return { pairs, remaining, responses, visible, hits:responses.filter(r=>r.hit).length,
    visibleHits:visible.target===null ? null : responses.filter(r=>r.value===visible.target).length,
    changes:responses.filter(r=>r.changed).length }
}

// Each seed has four predictions in a fixed order: A, B, A reversed, B reversed.
export function pairedView(group,reverse=false) {
  const order = reverse ? [...group.support].reverse() : group.support
  const sides = group.rules.map(([a,b])=>({
    a,b, pairs:order.map(x=>[x,value(a,b,x)]), target:value(a,b,group.q)
  }))
  const start = reverse ? 2 : 0
  const comparisons = group.predictions.map(row=>{
    const left = row[start], right = row[start+1]
    const hitA = left===sides[0].target, hitB = right===sides[1].target
    return {left,right,hitA,hitB,changed:left!==right,
      outcome:hitA ? (hitB?'两边都对':'只对 A') : (hitB?'只对 B':'两边都错')}
  })
  return { sides, comparisons, same:sides[0].target===sides[1].target,
    both:comparisons.filter(r=>r.hitA&&r.hitB).length, changes:comparisons.filter(r=>r.changed).length }
}
