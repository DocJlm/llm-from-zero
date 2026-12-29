// One batch of 4 prompts × 4 samples is consumed by two consecutive updates.
export function rolloutBudget(step) {
  if (!Number.isInteger(step) || step < 0 || step > 24) throw new RangeError('请选择已完成的更新数')
  const finished = Math.floor(step / 2)
  const sampled = Math.ceil(step / 2)
  const pending = step % 2 ? sampled : null
  return {
    finished, pending, cursor: 4 * sampled, left: 24 - step,
    newAnswers: 16 * (12 - sampled),
    batches: Array.from({ length: 12 }, (_, i) => Math.max(0, Math.min(2, step - 2 * i)))
  }
}
