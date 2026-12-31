// Inputs and outputs are integers in hundredths of a percent.
export const maxQuestions = 1319
export const displayedScores = Object.freeze([6338, 6937])

export function showScore(points) {
  if (!Number.isInteger(points) || points < 0 || points > 10000) throw new RangeError('score')
  return Math.floor(points / 100) + '.' + String(points % 100).padStart(2, '0') + '%'
}

export function scoreCounts(n) {
  if (!Number.isInteger(n) || n < 1 || n > maxQuestions) throw new RangeError('questions')
  return displayedScores.map(target => {
    const below = Math.floor(target * n / 10000)
    const above = Math.ceil(target * n / 10000)
    const near = [...new Set([below, above])].map(count => ({
      count,
      // round half up with integer operands, including exact ties
      points: Math.floor((20000 * count + n) / (2 * n))
    }))
    return { target, near, match: near.find(v => v.points === target)?.count ?? null }
  })
}

export function compatibleCounts() {
  const result = []
  for (let n = 1; n <= maxQuestions; n++) {
    if (scoreCounts(n).every(row => row.match !== null)) result.push(n)
  }
  return result
}
