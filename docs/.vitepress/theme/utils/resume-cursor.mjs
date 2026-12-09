// Scalar quadratic loss, two consecutive records per update. The next unread
// record in the input queue can be ahead of the next uncommitted record.
export const targets = Object.freeze([2, 6, 1, 3, 3, 5, -1, 1])

export function advance({ weight, momentum, cursor, step }) {
  if (![weight, momentum].every(Number.isFinite) ||
      !Number.isSafeInteger(cursor) || cursor < 0 || cursor % 2 || cursor + 2 > targets.length ||
      !Number.isSafeInteger(step) || step < 0 || step >= targets.length / 2) {
    throw new RangeError('Expected a complete pair of targets and finite scalar state')
  }
  const ids = [cursor, cursor + 1]
  const mean = (targets[cursor] + targets[cursor + 1]) / 2
  const gradient = weight - mean
  const next = momentum / 2 + gradient
  return {
    ids, mean, gradient,
    weight: weight - next / 2, momentum: next, cursor: cursor + 2, step: step + 1
  }
}

export function resumeTrace(reset, skip) {
  const saved = advance({ weight: 0, momentum: 0, cursor: 0, step: 0 })
  const start = {
    step: saved.step, weight: saved.weight,
    momentum: reset ? 0 : saved.momentum,
    cursor: skip ? saved.cursor + 2 : saved.cursor
  }
  const first = advance(start)
  return { start, rows: [first, advance(first)] }
}
