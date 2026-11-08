// All rewards are in units of 1/10000, as in Lab163.
export const rewardGroups = {
  all_correct: [
    { outcome: 'correct', language: true, notes: 0 },
    { outcome: 'correct', language: true, notes: 6 },
    { outcome: 'correct', language: false, notes: 0 },
    { outcome: 'correct', language: false, notes: 6 }
  ],
  all_wrong: [
    { outcome: 'wrong', language: true, notes: 0 },
    { outcome: 'wrong', language: false, notes: 0 },
    { outcome: 'wrong', language: true, notes: 6 }
  ],
  equal_reward: [0, 1, 2].map(notes => ({ outcome: 'correct', language: true, notes }))
}

export function scoreCandidate({ outcome, language, notes }) {
  const length = 14 + 3 * notes - Number(outcome === 'missing_eos')
  if (outcome === 'missing_eos') return { length, total: 0, parts: null }
  const parts = {
    format: 1000,
    task: outcome === 'correct' ? 9000 : 0,
    language: language ? 1000 : 0,
    length: -Math.min(1000, Math.max(0, (length - 20) * 1000 / 12))
  }
  return { length, parts, total: Object.values(parts).reduce((sum, value) => sum + value, 0) }
}

export function compareGroup(candidates) {
  const scores = candidates.map(scoreCandidate)
  const mean = scores.reduce((sum, score) => sum + score.total, 0) / scores.length
  return {
    scores,
    mean,
    advantages: scores.map(score => score.total - mean),
    filtered: scores.every(score => score.total === scores[0].total)
  }
}

export function clipContribution(ratio, advantage, upper) {
  const bounded = Math.max(0.8, Math.min(1 + upper, ratio))
  return Math.min(ratio * advantage, bounded * advantage)
}
