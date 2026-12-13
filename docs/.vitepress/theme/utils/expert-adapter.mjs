// Hunyuan-A13B, same rank for Q/K/V/O and gate/up/down, no adapter on the router.
export function adapterPlan(rank, routed) {
  if (![4, 8, 16].includes(rank) || ![8, 16, 64].includes(routed)) {
    throw new RangeError('请选择例题中的秩和路由专家数')
  }
  const layers = 32
  const attention = layers * rank * (2 * (4096 + 4096) + 2 * (4096 + 1024))
  const branch = layers * rank * 3 * (4096 + 3072)
  const experts = (routed + 1) * branch
  const total = attention + experts
  const omitted = (64 - routed) * branch
  return { rank, routed, attention, branch, experts, total, omitted, installed: total + omitted }
}
