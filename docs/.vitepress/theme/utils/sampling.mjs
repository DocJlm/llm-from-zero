// Original classroom probabilities, shared by the visible controls and their checks.
export function filterProbabilities(probabilities, temperature = 1, topK = 0, topP = 1) {
  if (!Array.isArray(probabilities) || !probabilities.length || probabilities.some(p => !Number.isFinite(p) || p < 0) || !probabilities.some(p => p > 0)) throw new RangeError('需要非负且不全为零的概率。')
  if (!Number.isFinite(temperature) || temperature <= 0 || !Number.isInteger(topK) || topK < 0 || !Number.isFinite(topP) || topP <= 0 || topP > 1) throw new RangeError('请检查温度与过滤参数。')
  const normalize = values => { const sum = values.reduce((a, b) => a + b, 0); return values.map(p => p / sum) }
  const raw = normalize(probabilities)
  const peak = Math.max(...raw)
  const scaled = normalize(raw.map(p => p === 0 ? 0 : Math.exp((Math.log(p) - Math.log(peak)) / temperature)))
  const threshold = topK && topK < scaled.length ? [...scaled].sort((a, b) => b - a)[topK - 1] : 0
  const afterK = normalize(scaled.map(p => p >= threshold ? p : 0))
  let final = afterK
  if (topP < 1) {
    const order = afterK.map((p, id) => ({ p, id })).sort((a, b) => b.p - a.p || a.id - b.id)
    const kept = new Set()
    let mass = 0
    for (const candidate of order) { kept.add(candidate.id); mass += candidate.p; if (mass >= topP) break }
    final = normalize(afterK.map((p, id) => kept.has(id) ? p : 0))
  }
  return { raw, scaled, afterK, final }
}

export function selectInterval(probabilities, draw) {
  if (!Number.isFinite(draw) || draw < 0 || draw >= 1) throw new RangeError('抽签值必须在0到1之间，不含1。')
  const p = filterProbabilities(probabilities).raw
  let cumulative = 0
  for (let i = 0; i < p.length; i++) { cumulative += p[i]; if (draw < cumulative) return i }
  return p.findLastIndex(value => value > 0) // Floating-point sum may be just below one.
}
