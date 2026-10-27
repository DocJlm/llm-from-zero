// Original finite analogy and symbolic ledger. No model or performance claim.
export function latentProbability(prior, redDecoder, blueDecoder, proposal, exactPosterior = false) {
  for (const x of [prior, proposal]) if (!Number.isFinite(x) || x <= 0 || x >= 1) throw new RangeError('先验和手动q须在0与1之间')
  for (const x of [redDecoder, blueDecoder]) if (!Number.isFinite(x) || x <= 0 || x > 1) throw new RangeError('解码概率须大于0且不超过1')
  if (typeof exactPosterior !== 'boolean') throw new TypeError('后验模式须为布尔值')
  const joint = [prior * redDecoder, (1 - prior) * blueDecoder]
  const marginal = joint[0] + joint[1], posterior = joint.map(x => x / marginal)
  const q = exactPosterior ? posterior : [proposal, 1 - proposal]
  const weights = joint.map((x, i) => x / q[i])
  const elbo = q.reduce((s, x, i) => s + x * Math.log(weights[i]), 0)
  const gap = q.reduce((s, x, i) => s + x * Math.log(x / posterior[i]), 0)
  return { prior: [prior, 1 - prior], decoder: [redDecoder, blueDecoder], joint, marginal, posterior, q,
    weights, logProbability: Math.log(marginal), elbo, gap: Math.max(0, gap),
    truePerplexity: 1 / marginal, elboPerplexity: Math.exp(-elbo) }
}

export function blockLedger({ prefix = 3, budget = 5, block = 4, patch = 1, steps = 3, eos = -1 } = {}) {
  for (const [name, value, low, high] of [['前缀', prefix, 0, 128], ['预算', budget, 0, 128],
    ['块长', block, 1, 16], ['patch', patch, 1, 4], ['步数', steps, 1, 32], ['EOS位置', eos, -1, 255]]) {
    if (!Number.isInteger(value) || value < low || value > high) throw new RangeError(`${name}须为${low}至${high}的整数`)
  }
  if (prefix % patch !== 0) throw new RangeError(`前缀${prefix}个token切在patch中间；每个patch有${patch}个token，请调整到完整patch边界。`)
  const width = block * patch, events = [], blocks = [], returned = []
  let cache = Math.floor(prefix / width) * block, offset = prefix % width, fresh = 0
  if (budget > 0) {
    if (prefix) events.push({ kind: 'encode', tokens: prefix })
    if (cache) events.push({ kind: 'prefill', latent_positions: cache })
    while (returned.length < budget) {
      const i = blocks.length
      for (let step = 0; step < steps; step++) for (const branch of ['conditioned', 'unconditioned']) {
        events.push({ kind: 'denoise', block_index: i, step, branch, cache_positions: cache })
      }
      events.push({ kind: 'commit', block_index: i, cache_before: cache, cache_after: cache + block })
      cache += block
      events.push({ kind: 'decode', block_index: i, token_capacity: width })
      const known = Array.from({ length: offset }, (_, j) => `prefix-${prefix - offset + j}`)
      const generated = Array.from({ length: width - offset }, (_, j) => fresh + j === eos ? 'EOS' : `token-${fresh + j}`)
      const accepted = []
      for (const token of generated) {
        if (returned.length === budget) break
        accepted.push(token); returned.push(token)
        if (token === 'EOS') break
      }
      blocks.push({ block_index: i, prefix_positions: offset, raw_decoded: [...known, ...generated], accepted, cache_after: cache })
      if (returned.at(-1) === 'EOS') break
      fresh += generated.length; offset = 0
    }
  }
  const counts = Object.fromEntries(['encode', 'prefill', 'denoise', 'commit', 'decode'].map(k => [k, events.filter(e => e.kind === k).length]))
  return { width, events, blocks, returned, counts, reason: returned.at(-1) === 'EOS' ? 'eos' : 'budget' }
}

export const percent = x => `${(100 * x).toFixed(2)}%`
export const number = x => x.toFixed(6).replace(/\.?0+$/, '') || '0'
export const eventLabel = e => {
  if (!e) return '尚未推进；下面的总数是这组参数所需的完整账本。'
  if (e.kind === 'encode') return `把${e.tokens}个已知token编码成latent。`
  if (e.kind === 'prefill') return `一次预填${e.latent_positions}个完整历史latent位置。`
  if (e.kind === 'denoise') return `块${e.block_index + 1}，第${e.step + 1}步，${e.branch === 'conditioned' ? '条件' : '无条件'}分支；保留${e.cache_positions}个历史latent位置。`
  if (e.kind === 'commit') return `提交块${e.block_index + 1}的干净latent，缓存由${e.cache_before}增至${e.cache_after}个位置。`
  return `解码块${e.block_index + 1}的${e.token_capacity}个token位置，再按预算和EOS裁切返回内容。`
}
