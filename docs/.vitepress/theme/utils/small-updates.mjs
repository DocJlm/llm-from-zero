// Values are signed offsets from 1 in units of 2^-13. All examples stay in [1/2,2).
export function smallUpdates(format, direction, units) {
  if (!['FP16','BF16'].includes(format) || ![-1,1].includes(direction) || ![1,4].includes(units))
    throw new RangeError('请选择给定的格式、方向和步长')
  const gap = (format === 'FP16' ? 4 : 32) * (direction > 0 ? 2 : 1)
  function rounded(magnitude) {
    const lower = Math.floor(magnitude / gap)
    const half = (magnitude % gap) * 2
    return gap * (lower + Number(half > gap || (half === gap && lower % 2 === 1)))
  }
  const signed = n => n === 0 ? 0 : direction * n
  let direct = 0
  const rows = Array.from({length:9}, (_,step) => {
    const master = step * units
    if (step) direct = rounded(direct + units)
    const copy = rounded(master)
    return { step, direct:signed(direct), master:signed(master), copy:signed(copy), tie:(master % gap) * 2 === gap }
  })
  return { gap, rows }
}
