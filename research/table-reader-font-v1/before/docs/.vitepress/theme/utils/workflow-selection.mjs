export function denominatorChange(oldMinutes, newMinutes) {
  if (![oldMinutes, newMinutes].every(v => Number.isFinite(v) && v >= .1 && v <= 60)) throw new RangeError('Time must be between 0.1 and 60 minutes')
  return {speed: oldMinutes / newMinutes - 1, time: (oldMinutes - newMinutes) / oldMinutes, saved: oldMinutes - newMinutes}
}

export function selectionDistribution(candidates, questions = 20, threshold = 15) {
  if (!Number.isInteger(candidates) || candidates < 1 || candidates > 100 || !Number.isInteger(questions) || questions < 1 || questions > 20 || !Number.isInteger(threshold) || threshold < 1 || threshold > questions) throw new RangeError('Invalid finite selection parameters')
  let choose = 1, cumulative = 0, previousMaximumCDF = 0
  const rows = []
  for (let correct = 0; correct <= questions; correct++) {
    if (correct) choose *= (questions - correct + 1) / correct
    cumulative += choose / 2 ** questions
    const maximumCDF = Math.min(1, cumulative) ** candidates
    rows.push({correct, probability: Math.max(0, maximumCDF - previousMaximumCDF)})
    previousMaximumCDF = maximumCDF
  }
  return {rows, mean: rows.reduce((sum, row) => sum + row.correct / questions * row.probability, 0),
    tail: rows.slice(threshold).reduce((sum, row) => sum + row.probability, 0), heldout: .5}
}
