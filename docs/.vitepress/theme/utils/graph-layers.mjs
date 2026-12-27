// Each answer is a set of nodes for ONE question. Never deduplicate across questions.
export const nodes = ['A', 'B', 'C', 'D', 'E']
export const questions = [
  { title: '从 A 走两步', gold: ['D', 'E'] },
  { title: '从 A 走一步', gold: ['B', 'C'] }
]

export function scoreLayers(answers) {
  if (!Array.isArray(answers) || answers.length !== questions.length) {
    throw new TypeError('每道题都要有一组答案，未作答用空数组。')
  }
  let correct = 0, total = 0, exact = 0, sum = 0
  const rows = questions.map(({ gold }, index) => {
    const answer = answers[index]
    if (!Array.isArray(answer) || !answer.every(node => nodes.includes(node))) {
      throw new TypeError('请从五个节点里选择。')
    }
    const selected = new Set(answer)
    const hits = gold.filter(node => selected.has(node)).length
    const count = gold.length + selected.size
    const f1 = 2 * hits / count
    correct += hits
    total += count
    exact += Number(count === 2 * hits)
    sum += f1
    return {
      hits, count, f1,
      missed: gold.filter(node => !selected.has(node)),
      extra: nodes.filter(node => selected.has(node) && !gold.includes(node))
    }
  })
  return { rows, exact, mean: sum / rows.length, pooled: 2 * correct / total, correct, total }
}
