// Only these three recorded trailing schedules have constant integer strides.
const stride = { ddpm1000: 1, ddim100: 10, ddim50: 20 }

export function locateFrame(route, time, view, final) {
  const step = stride[route]
  if (!step) throw new RangeError('Unknown saved route')
  if (final) return { key: 'final', from: step - 1, to: -1, source: 'update' }
  if (!Number.isInteger(time) || time < 0 || time > 999 || (999 - time) % step) {
    throw new RangeError('Time outside saved schedule')
  }
  if (view === 'clean') return { key: 'clean_' + time, from: time, source: 'estimate' }
  if (view !== 'state') throw new RangeError('Unknown snapshot view')
  const key = 'state_' + time
  if (time === 999) return { key, source: 'initial' }
  return { key, from: time + step, to: time, source: 'update' }
}

export function differenceFromPNG(sum) {
  return sum / (32 * 32 * 3 * 255)
}
