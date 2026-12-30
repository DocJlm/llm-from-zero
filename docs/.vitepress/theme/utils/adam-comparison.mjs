const before = [
  ['index_sha256','样本编号'], ['time_sha256','扩散时间'], ['noise_sha256','加到样本上的噪声'],
  ['loss','损失'], ['gradient_sha256','梯度'], ['pre_clip_norm','裁剪前的梯度范数']
]
const after = [['raw_sha256','原始权重'], ['ema_sha256','滑动平均权重'], ['adam_sha256','Adam 状态']]

export function compareUpdate(data, updated) {
  const rows = updated ? after : before
  return rows.map(([field,label])=>{
    const a = data.correct[field], b = data.reset_adam[field]
    const hash = field.endsWith('_sha256')
    const valid = x => hash ? typeof x==='string' && /^[a-f0-9]{64}$/.test(x) : Number.isFinite(x)
    if (!valid(a) || !valid(b)) throw new TypeError('invalid comparison field '+field)
    const show = value => hash ? value.slice(0,12) : value.toFixed(6)
    return { field,label,hash,equal:a===b,left:show(a),right:show(b) }
  })
}
