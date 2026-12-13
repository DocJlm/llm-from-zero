// The first three rows were encoded from a literal string. The fourth is always
// the role-aware reference. All four exclude the shared conversation prefix.
export function compareRole(example, route) {
  if (![0,1,2].includes(route)) throw new RangeError('请选择一种文字编码方式')
  const { command, marker, routes, decoded } = example
  const tag = marker[route]
  const ids = routes[route]
  const reference = routes[3]
  if (!tag.length || !tag.every((id,i) => ids[i] === id) || reference[0] !== command) {
    throw new Error('标记与消息开头不一致')
  }
  const firstDifference = Array.from({ length: Math.max(ids.length, reference.length) },
    (_, i) => i).find(i => ids[i] !== reference[i])
  const single = tag.length === 1 && tag[0] === command
  const line = (index, end, recognized) => ({
    tokens: routes[index].map((id,i) => ({
      id, kind: i < end ? (recognized ? 'role' : 'text') : 'tail'
    })),
    visible: decoded[index].replaceAll(' ', '␣').replaceAll('\n', '↵')
  })
  return {
    single,
    firstDifference: firstDifference === undefined ? null : firstDifference + 1,
    lines: [line(route,tag.length,single), line(3,1,true)]
  }
}
