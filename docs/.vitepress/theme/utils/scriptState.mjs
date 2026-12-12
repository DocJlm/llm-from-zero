// Original teaching examples, restricted to the three sentences below.
export const sentences = {
  exhibit: ['VISITORS LIKE MY EXHIBIT IF IT OPENS EARLY', '如果我的展览开门早，参观者就喜欢它。'],
  badge: ['IF MY BADGE BREAKS', '要是我的胸牌坏了……'],
  drawing: ['THIS EXHIBIT IS LIKE MY DRAWING', '这件展品像我的画。']
}

const prompts = {
  MY: ['你说的“{}”在哪儿？', '“{}”有什么特别的？', '你什么时候会提到“{}”？'],
  IF: ['如果“{}”发生了，你会怎么做？', '你怎么知道“{}”有可能发生？'],
  LIKE: ['它和“{}”哪里像？', '它和“{}”哪里不同？'],
  NONE: ['可以换个说法吗？']
}

export function chooseKey(keys, matches, my = 2, sortAll = false) {
  const ranks = { MY: my, IF: 3, LIKE: 10 }
  const order = [], steps = []
  for (const key of keys) {
    const at = sortAll ? order.findIndex(k => ranks[k] < ranks[key])
      : ranks[key] > ranks[order[0]] ? 0 : -1
    order.splice(at < 0 ? order.length : at, 0, key)
    steps.push([...order])
  }
  const rejected = order[0] === 'LIKE' && !matches ? ['LIKE'] : []
  return { ranks, steps, rejected, winner: order[rejected.length] ?? 'NONE' }
}

export function replay(scene, my, sortAll, turn) {
  const [line, translation] = sentences[scene]
  const words = line.split(' ')
  const keys = words.filter(w => ['MY', 'IF', 'LIKE'].includes(w))
  const matches = words.includes('LIKE') &&
    words.slice(0, words.indexOf('LIKE')).some(w => ['IS', 'WAS', 'AM', 'ARE'].includes(w))
  const result = chooseKey(keys, matches, my, sortAll)
  const tail = words.slice(words.indexOf(result.winner) + 1).map(w => w === 'MY' ? 'YOUR' : w).join(' ')
  const replies = prompts[result.winner]
  const slot = turn % replies.length + 1
  return { ...result, translation, words, keys, matches, tail, slot, count: replies.length,
    text: replies[slot - 1].replace('{}', tail) }
}
