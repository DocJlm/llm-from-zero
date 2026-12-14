// Each column is one documented procedure. A step number alone is ambiguous.
export const lanes = ['自助柜', '服务台']
export const steps = [['预约', '出示证件'], ['收取柜码', '签字'], ['开柜取机', '当面领机']]

export function routes(selected, sameLane) {
  const adjacent = lanes.flatMap((_, from) => lanes.flatMap((_, to) =>
    sameLane && from !== to ? [] : [{from, to}]))
  let paths = lanes.map((_, i) => [i])
  const changes = []
  for (let i = 1; i < steps.length; ++i) {
    paths = paths.flatMap(path => adjacent.filter(e => e.from === path.at(-1))
      .map(e => [...path, e.to]))
    if (selected[i] !== selected[i - 1]) changes.push(i)
  }
  return { adjacent, paths, changes,
    accepted: paths.some(path => path.every((v, i) => selected[i] === v)) }
}
