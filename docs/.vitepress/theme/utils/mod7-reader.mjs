export const modes = {
  clean: '原顺序',
  reverse: '整对倒序',
  rotate_y: '只移答案'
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
  const remaining = [0,1,2,3,4,5,6].filter(n=>!pairs.some(([,y])=>n===y))
  const responses = row.answers.map((value,i)=>({
    value, hit:value===question.answer, changed:value!==normal.answers[i], original:normal.answers[i]
  }))
  return { pairs, remaining, responses, hits:responses.filter(r=>r.hit).length,
    changes:responses.filter(r=>r.changed).length }
}
