// Integer hundredths are exact for this dictionary and these four choices.
export const settings = Object.freeze([-40, 10, 60, 110])
export const inputs = Object.freeze([0, 25, 50, 75, 100, 125, 150])
export const actions = Object.freeze(['原图', '截断减项', '截断加项', '源头归零'])

export function clampThird(c, keep) {
  if (!settings.includes(c) || typeof keep !== 'boolean') throw new RangeError('CIR-A')
  // Decode (.5, 0, c) and optionally add back (11/25, -2/25).
  const x = 50 + 3*c/5 + (keep ? 44 : 0)
  const y = 4*c/5 - (keep ? 8 : 0)
  const encoded = [x, y, (3*x + 4*y)/5].map(t => Math.max(0, t-50)/100)
  return { written: [x/100, y/100], change: [(x-100)/100, y/100], encoded }
}

export function tracePaths(input, action) {
  if (!inputs.includes(input) || !Number.isInteger(action) || !actions[action]) throw new RangeError('CIR-B')
  const q = action === 3 ? 0 : input/100
  const a = 2*q
  const b = Math.max(0, a-1)
  const add = action === 2 ? 0 : b
  const sub = action === 1 ? 0 : q
  return { q, a, b, add, sub, y: add-sub, compensated: b-1 }
}
