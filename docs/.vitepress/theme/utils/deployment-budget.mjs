// The observed CLI counters belong to a single example. Only the byte calculation changes.
export const phases = Object.freeze(['读完提示','释放前','假设填满'])
export function deploymentBudget(capacity,phase) {
  if (![2048,4096].includes(capacity) || ![0,1,2].includes(phase)) throw new RangeError('未知的容量或观察位置')
  const positions = [52,52+186-1,capacity][phase]
  const perToken = 2 * 28 * 8 * 128 * 2
  return {
    positions, perToken, bytes:positions*perToken,
    mib:positions*perToken/(2**20), maximum:capacity*perToken/(2**20)
  }
}
