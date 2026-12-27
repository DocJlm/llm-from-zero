// One coordinate with constant velocity, for hand calculation only.
// Inputs are in twentieths. CFG 1.2*c - 0.2*u is (6*c20-u20)/100.
// In a 1/8 step the same numerator gives the displacement in 1/800 units.
export const trials = Object.freeze([
  Object.freeze({ label:'负速度', conditioned:-10, empty:-5 }),
  Object.freeze({ label:'正速度', conditioned:10, empty:5 }),
  Object.freeze({ label:'刚好抵消', conditioned:1, empty:6 })
])

export function solveCoordinate(trial, step) {
  if (!Number.isInteger(trial) || trial < 0 || trial >= trials.length ||
      !Number.isInteger(step) || step < 0 || step > 8) throw new RangeError('example outside its grid')
  const {conditioned, empty} = trials[trial]
  const numerator = 6 * conditioned - empty
  const x = n => (160 + n * numerator) / 800
  const points = Array.from({length:9}, (_,i) => ({t:i/8,x:x(i)}))
  return {
    step, points, t:step/8, current:x(step), from:step ? x(step-1) : null,
    c:conditioned/20, u:empty/20, v:numerator/100, dx:numerator/800
  }
}

export const showValue = n => String(Number(n.toFixed(5))).replace('-', '−')
