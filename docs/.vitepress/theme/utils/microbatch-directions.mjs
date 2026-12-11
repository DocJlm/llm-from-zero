// Fixed two-stage network in Lab193. No training library is needed in the browser.
function contribution(x, target, w) {
  const hidden = [0, 1, 2].map(j => Math.tanh(x[0] * w[j] + x[1] * w[3+j]))
  const difference = hidden.map((_, j) => w[7+2*j-target] - w[6+2*j+target])
  const margin = hidden.reduce((s, h, j) => s + h * difference[j], 0)
  const d = 1 / (1 + Math.exp(-margin))
  const grad = Array(12).fill(0)
  hidden.forEach((h, j) => {
    const local = d * difference[j] * (1-h*h)
    grad[j] = x[0] * local
    grad[3+j] = x[1] * local
    grad[6+2*j+target] = -h*d
    grad[7+2*j-target] = h*d
  })
  return { loss: Math.log1p(Math.exp(margin)), grad }
}

export function compareSteps(net, bits, rate) {
  if (!/^[01]{8}$/.test(bits) || typeof bits !== 'string' || !(rate > 0) || !Number.isFinite(rate))
    throw new RangeError('Expected eight binary digits and a positive finite step')
  const counts = [0,1,2,3].map(i => Number(bits[2*i]) + Number(bits[2*i+1]))
  const active = counts.filter(Boolean).length
  const total = counts.reduce((s, n) => s + n, 0)
  const divisors = Array.from(bits, (bit, i) => bit === '0' ? null : [total, active*counts[Math.floor(i/2)]])
  if (total === 0) return { total, active, counts, divisors }
  const params = [...net.first_weight.flat(), ...net.second_weight.flat()]
  const inputs = net.inputs.flat()
  const labels = net.labels.flat()
  function at(w) {
    const losses = [0,0]
    const gradients = [Array(12).fill(0), Array(12).fill(0)]
    for (const [i, divisorsAtI] of divisors.entries()) {
      if (!divisorsAtI) continue
      const { loss, grad } = contribution(inputs[i], labels[i], w)
      divisorsAtI.forEach((denominator,k) => {
        losses[k] += loss / denominator
        grad.forEach((v,j) => { gradients[k][j] += v / denominator })
      })
    }
    return { losses, gradients }
  }
  const { losses: before, gradients } = at(params)
  const [a,b] = gradients
  const flip = a.flatMap((x,j) => x*b[j]<0 && Math.min(Math.abs(x),Math.abs(b[j]))>1e-9 ? [j] : [])
  const dot = a.reduce((s,x,j) => s+x*b[j],0)
  const cosine = Math.max(-1,Math.min(1,dot/(Math.hypot(...a)*Math.hypot(...b))))
  const updated = gradients.map(g => params.map((x,j) => x-rate*g[j]))
  return { counts, total, active, divisors, gradients, flip, dot, cosine,
    before, updated, after: updated.map(w => at(w).losses) }
}
