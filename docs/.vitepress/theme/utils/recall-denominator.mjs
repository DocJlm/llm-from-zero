// Four Lab92 examples at the fixed cutoff k=3. This is not a general Python truth-value evaluator.
const rules = ['defined', 'truth', 'zero', 'text']

function reduce(n, d) {
  let a = n
  let b = d
  while (b) [a, b] = [b, a % b]
  return d === a ? String(n / a) : `${n / a}/${d / a}`
}

export function recallMean(source, selected, policy) {
  if (!rules.includes(policy)) throw new RangeError('未定义的筛选规则')
  const all = new Set(source.map(r => r.id))
  const picked = new Set(selected)
  if (source.length !== 4 || all.size !== 4 || picked.size !== selected.length ||
      selected.some(id => !all.has(id))) throw new RangeError('请核对题号')
  let n = 0
  let d = 1
  const terms = []
  const rows = source.map(({ id, hits, total, score, text }) => {
    if (![hits,total].every(v => Number.isInteger(v) && v >= 0 && v <= 3) || hits > total ||
        score !== (total ? hits / total : null) || text !== (total ? reduce(hits,total) : null)) {
      throw new TypeError('请核对 ' + id + ' 的命中数、相关项和保存的分数')
    }
    const checked = picked.has(id)
    const include = checked && (policy === 'zero' ||
      (policy === 'defined' && score !== null) ||
      (policy === 'truth' && Boolean(score)) ||
      (policy === 'text' && Boolean(text)))
    const value = text ?? '0'
    let reason = '未选'
    if (include) {
      // Under the deliberately incorrect zero-filling rule, a missing score contributes 0/1.
      const divisor = total || 1
      n = n * divisor + d * hits
      d *= divisor
      terms.push(value)
      reason = total === 0 ? '补零计入' : '计入'
    } else if (checked) {
      reason = total === 0 ? '无分母，排除' : '漏掉零分'
    }
    return { id, hits, total, score, text, checked, include, reason, wrong: checked && include !== (total > 0) }
  })
  const count = terms.length
  return { rows, terms, count, mean: count ? reduce(n, d * count) : null }
}
