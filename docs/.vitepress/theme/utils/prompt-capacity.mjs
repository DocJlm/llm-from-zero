// Full tokenization of each message list. Rows: V0/V1/V2, without & with history.
// Columns: content alone, first card token, end (exclusive), thinking off/on.
// The last pair toggles enable_thinking, never the application of the template.
const measured = [
  [[194,83,133,211,207], [214,113,163,241,237]],
  [[330,219,269,347,343], [350,249,299,377,373]],
  [[468,357,407,485,481], [488,387,437,515,511]]
]
export function inspectPrompt(version, history, thinking, output) {
  if (![0,1,2].includes(version) || typeof history!=='boolean' ||
      typeof thinking!=='boolean' || ![24,64,128].includes(output)) throw new RangeError('超出已测条件')
  const [bare,start,end,off,on] = measured[version][Number(history)]
  const tokens = thinking ? on : off
  const remaining = 512-tokens-output
  return { count:history ? 4 : 2, bare, start, end, tokens, output, remaining,
    capacity:Math.max(0,512-tokens), overInput:Math.max(0,tokens-512) }
}
