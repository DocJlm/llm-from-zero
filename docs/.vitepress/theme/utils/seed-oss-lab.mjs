export const structures = Object.freeze({
  official: Object.freeze({ label: 'Seed-OSS 36B公开配置', hidden: 5120, qHeads: 80, kvHeads: 8, headDim: 128, layers: 64, bytes: 2, contexts: [8192, 131072, 524288] }),
  teaching: Object.freeze({ label: 'Lab158原创小模型', hidden: 32, qHeads: 8, kvHeads: 2, headDim: 8, layers: 2, bytes: 4, contexts: [16, 128, 512] })
})
export function shapeLedger(key, context, batch = 1) {
  const s = structures[key]
  if (!s || !s.contexts.includes(context) || ![1, 2, 4].includes(batch)) throw new RangeError('fixed structure/context/batch required')
  const q = s.qHeads * s.headDim, kv = s.kvHeads * s.headDim
  return { ...s, q, kv, sharedQueries: s.qHeads / s.kvHeads, wrongHeadDim: s.hidden / s.qHeads,
    cacheBytes: 2 * s.layers * s.kvHeads * s.headDim * context * s.bytes * batch }
}
export function selectBudgetCase(cases, mode, budget, reflection) {
  const row = cases.find(x => x.mode === mode && x.budget === budget && x.reflection === reflection)
  if (!row) throw new RangeError('unregistered scripted teaching example')
  return row
}
