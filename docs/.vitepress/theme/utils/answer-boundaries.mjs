// Fixed examples are ASCII. Display decoded boundaries, including leading spaces.
export function boundarySteps(example) {
  const { prefix, answer, before, together, decoded } = example
  const text = prefix + answer
  if (!/^[\x20-\x7E\n]+$/.test(text) || decoded.join('') !== text || decoded.length !== together.length) {
    throw new Error('示例文字和分词记录不一致')
  }
  const stable = before.every((n, i) => n === together[i])
  let end = 0
  const rows = decoded.map((piece, i) => {
    const start = end
    end += piece.length
    const role = end <= prefix.length ? '前缀' : start >= prefix.length ? '回答' : '跨界'
    const counted = i >= before.length && i > 0
    return { piece, id: together[i], role, counted }
  })
  return { rows, stable, kept: rows.filter(r => r.counted).map(r => r.piece).join('') }
}

export const visibleSpace = s => s.replaceAll(' ', '␣').replaceAll('\n', '↵')
