export const modes = [
  ['render', '新灯下的渲染'], ['albedo', '底色'], ['metal', '金属度'], ['rough', '粗糙度'], ['star', '星标签']
]
export const gateLabels = {
  geometry: ['形状', '体积、未见轮廓、深度与网格结构'],
  labels: ['星形标签', '正面有星，背面不复制，并满足覆盖率'],
  material: ['材质内容', '匹配表面上的底色、金属度与粗糙度'],
  lighting: ['新光照', '10相机、4盏新灯下的HDR误差'],
  input_light_consistency: ['换输入灯后保持材质', '两份独立导出资产的匹配覆盖与材质差']
}
export function validateIndex(data) {
  if (data?.version !== 'star-surface-public-v1' || data.source_kind !== 'analytic_exported_assets_not_model_predictions') throw Error('source identity')
  const ids = ['oracle', 'copy_back', 'thin_slab', 'gray', 'baked_lighting']
  if (data.cameras?.length !== 10 || data.lights?.length !== 4 || data.variants?.length !== 5) throw Error('evidence counts')
  data.variants.forEach((v, i) => {
    if (v.id !== ids[i] || v.frames?.length !== 10 || !v.score?.format_loaded || v.score.trained_model_quality_claim !== false) throw Error('asset identity')
    if (Object.keys(gateLabels).some(k => typeof v.score.gates[k] !== 'boolean') || v.score.joint_success !== Object.values(v.score.gates).every(Boolean)) throw Error('gate identity')
    for (const frame of v.frames) for (const key of ['light-0','light-1','light-2','light-3','albedo','metal','rough','star']) {
      if (typeof frame[key] !== 'string' || !frame[key].startsWith('/labs/154-star-surface/interactive/images/') || !frame[key].endsWith('.png') || frame[key].includes('..')) throw Error('image path')
    }
  })
  return data
}
export function frameUrl(variant, camera, light, mode) {
  if (!Number.isInteger(camera) || camera < 0 || camera > 9 || !Number.isInteger(light) || light < 0 || light > 3 || !modes.some(x => x[0] === mode)) throw Error('selection')
  return variant.frames[camera][mode === 'render' ? `light-${light}` : mode]
}
export function materialMix(percent, mode = 'separate') {
  if (!Number.isFinite(percent) || percent < 0 || percent > 100 || !['separate','copied','constant'].includes(mode)) throw Error('mix selection')
  const a = percent / 100, b = 1-a, color = a*.8+b*.2, rough = a*.1+b*.9
  return { weights: [a,b], expected: [color,rough], observed: mode === 'constant' ? [.5,.5] : [color,mode === 'copied' ? color : rough] }
}
export const fixed = (v, digits = 4) => v === null || !Number.isFinite(v) ? '无可用观测' : v.toFixed(digits)
