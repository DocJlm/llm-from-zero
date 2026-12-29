export const priors = [0.2, 0.4, 0.5, 0.6, 0.8]

export function paths(prior, same) {
  if (!priors.includes(prior) || typeof same !== 'boolean') throw new RangeError('算例以外的参数')
  const other = 1 - prior
  const bv = same ? 0.1 : 0.9
  const first = prior * 0.8 + other * 0.2
  const second = prior * 0.1 + other * bv
  const left = prior * 0.8 * 0.1
  const right = other * 0.2 * bv
  const seq = left + right
  const posterior = prior * 0.8 / first
  const conditional = seq / first
  const responsibility = left / seq
  const round = value => Number(value.toFixed(6))
  return Object.fromEntries(Object.entries({
    prior, other, bv, first, second, left, right, seq, token: first * second,
    posterior, conditional, responsibility, gradient: prior - responsibility
  }).map(([key,value]) => [key,round(value)]))
}

// Only highlight a citation whose supplied position matches the passage, including newlines.
export function splitPassage(source, located) {
  if (!located) return [source, '', '']
  const [a,b] = located.codepoints
  const chars = Array.from(source)
  if (![a,b].every(Number.isInteger) || a < 0 || b <= a || b > chars.length ||
      chars.slice(a,b).join('') !== located.quote) throw new RangeError('引文位置有误')
  return [chars.slice(0,a).join(''), located.quote, chars.slice(b).join('')]
}

export function passages(row) {
  return row.evidence.map(item => {
    const citations = row.citations.filter(c => c.evidence_id === item.id)
    if (citations.length > 1) throw new RangeError('本练习每段最多标一处')
    return { ...item, citation:citations[0], parts:splitPassage(item.text, citations[0]) }
  })
}
