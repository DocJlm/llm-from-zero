// Tensor accounting, not a peak-memory predictor. All intermediate values are bytes.
export const GiB = 2 ** 30

export const memoryDefaults = Object.freeze({
  mode: 'inference', parametersB: 7, weightBits: 16,
  adapterMillions: 16, adapterBits: 32, gradientBits: 32,
  masterCopy: true, optimizerBytes: 8, zeroStage: 0, ranks: 1,
  gatherGroups: 0, groupParameters: 16_777_216,
  layers: 32, kvHeads: 8, headDim: 128, sequences: 1,
  context: 4096, kvBits: 16, extraGiB: 0, deviceGiB: 24
})

function numberIn(value, name, min, max, integer = false) {
  if (value === '' || value === null || typeof value === 'boolean') throw new Error(`请填写${name}。`)
  const n = Number(value)
  if (!Number.isFinite(n) || n < min || n > max || (integer && !Number.isInteger(n))) {
    throw new Error(`${name}应为 ${min} 至 ${max} 的${integer ? '整数' : '数值'}。`)
  }
  return n
}

function option(value, choices, name) {
  if (!choices.includes(value)) throw new Error(`${name}选项无效。`)
  return value
}

export function estimateMemory(input = {}) {
  const c = { ...memoryDefaults, ...input }
  const mode = option(c.mode, ['inference', 'full', 'adapter'], '任务')
  const p = numberIn(c.parametersB, '基座参数量', 0.000001, 10000) * 1e9
  const wb = option(Number(c.weightBits), mode === 'full' ? [16, 32] : [4, 8, 16, 32], '权重位数') / 8
  const extra = numberIn(c.extraGiB, '额外预算', 0, 1000000) * GiB
  if ('deviceGB' in input && 'deviceGiB' in input) throw new Error('请只选用一种容量单位。')
  const capacity = 'deviceGB' in input
    ? numberIn(input.deviceGB, '单设备容量', 0.1, 1000000) * 1e9
    : numberIn(c.deviceGiB, '单设备容量', 0.1, 1000000) * GiB
  const groups = numberIn(c.gatherGroups, '同时保留的完整组数', 0, 2, true)
  if (groups && (mode !== 'full' || Number(c.zeroStage) !== 3 || Number(c.ranks) < 2)) {
    throw new Error('额外聚集完整参数组需要全参数训练、ZeRO-3 和至少两个进程。')
  }
  const rows = []
  const add = (key, label, bytes, explanation) => rows.push({ key, label, bytes, explanation })
  const caveats = []
  let trainable = 0

  if (mode === 'inference') {
    add('weights', '基座权重', p * wb, '总参数量 × 权重字节数；不按 MoE 激活参数量计算。')
    const l = numberIn(c.layers, '注意力层数', 1, 1000, true)
    const h = numberIn(c.kvHeads, 'KV 头数', 1, 1024, true)
    const d = numberIn(c.headDim, '头维度', 1, 4096, true)
    const b = numberIn(c.sequences, '同时保留的序列数', 1, 65536, true)
    const t = numberIn(c.context, '缓存长度', 1, 16777216, true)
    const kb = option(Number(c.kvBits), [8, 16, 32], 'KV 位数') / 8
    add('kv', 'K 和 V 缓存', 2 * l * h * d * b * t * kb, '2 × 层数 × KV 头数 × 头维度 × 序列数 × 缓存长度 × 每元素字节数。')
    caveats.push('KV 项只适用于每层相同、保存完整上下文的 MHA/MQA/GQA，且 K、V 维度相同；未计 MLA、滑动窗口、混合层或状态空间缓存。')
    caveats.push('按单设备完整驻留计算。未计激活、临时张量、预填充峰值、显存池、分页空隙和运行时。静态缓存请填写分配容量；动态缓存请填写要覆盖的最长长度。')
    if (kb === 1) caveats.push('8 位 KV 仅计算数据载荷；量化比例尺、残留高精度区与反量化缓冲需另计。')
  } else {
    const n = numberIn(c.ranks, '数据并行进程数', 1, 65536, true)
    const z = option(Number(c.zeroStage), [0, 1, 2, 3], 'ZeRO 阶段')
    if (mode === 'adapter' && z !== 0) throw new Error('本计算器的 LoRA 模式只提供单卡或普通数据并行账本；请将 ZeRO 设为不分片。')
    const gb = option(Number(c.gradientBits), [16, 32], '梯度位数') / 8
    const ob = option(Number(c.optimizerBytes), [0, 4, 8], '优化器状态')
    const weightDivisor = z === 3 ? n : 1
    const gradientDivisor = z >= 2 ? n : 1
    const optimizerDivisor = z >= 1 ? n : 1
    add('weights', '基座权重', p * wb / weightDivisor, z === 3 ? `理想均分到 ${n} 个进程的驻留分片；未计临时聚合。` : '每个进程都保留完整权重。')
    let trainableBytes = wb
    if (mode === 'adapter') {
      trainable = numberIn(c.adapterMillions, '新增可训练参数量', 0.000001, 1000000) * 1e6
      trainableBytes = option(Number(c.adapterBits), [16, 32], '适配器权重位数') / 8
      add('adapter', '新增适配器权重', trainable * trainableBytes, '这里输入新增参数量，不包含冻结的基座。')
    } else trainable = p
    add('gradients', '可训练参数的梯度', trainable * gb / gradientDivisor, z >= 2 ? `理想均分到 ${n} 个进程。` : '普通数据并行仍在每个进程保存梯度。')
    add('optimizer', '优化器状态', trainable * ob / optimizerDivisor, '按可训练参数计；Adam 两个 FP32 矩状态为每参数 8 字节，具体实现可能不同。')
    if (typeof c.masterCopy !== 'boolean') throw new Error('FP32 主副本选项必须为布尔值。')
    if (c.masterCopy && trainableBytes < 4) {
      add('master', '额外 FP32 主副本', trainable * 4 / optimizerDivisor, '仅在训练实现确实保存独立主副本时计入，随优化器状态分片。')
    }
    if (groups) {
      const count = numberIn(c.groupParameters, '每组参数个数', 1, 1e13, true)
      if (groups * count > p) throw new Error('完整组的参数总数超过模型大小，请减小每组参数个数或组数。')
      add('gather', '临时聚集的完整权重', groups * count * wb,
        `${groups} 组 × ${count} 个参数 × ${wb} 字节。本地分片仍保留，完整组单独占空间。`)
      caveats.push('按所选组与已列模型状态同时存在计算。组之间没有共享参数，聚集前后精度相同。若分片复用缓冲区，需按实际布局重算。')
    } else if (z === 3) caveats.push('只算各进程的分片，尚未加入临时聚集的完整权重。')
    caveats.push('这里只算列出的张量。激活、算子临时张量、通信桶、对齐填充和运行时仍需另计，实际峰值取决于它们何时同时存在。')
    caveats.push('ZeRO 的分片不等于张量并行；此处假设均分且不卸载到 CPU/NVMe。单卡预算不能用集群显存简单相加。')
    if (mode === 'adapter') caveats.push('冻结基座仍参与前向和部分反向传播。仅减少可训练参数的状态，不能据此推断训练算量或激活同比例减少。')
  }
  if (wb < 2) caveats.push('低位权重只计理想打包后的数据载荷。比例尺、零点、未量化层、填充与反量化工作区应放入额外预算。')
  const tensorBytes = rows.reduce((sum, row) => sum + row.bytes, 0)
  if (extra > 0) add('extra', '自行补充的额外预算', extra, '使用者提供的估计或测量值，不是计算器预测的激活峰值。')
  const accountedBytes = tensorBytes + extra
  return { mode, parameters: p, trainable, rows, caveats, tensorBytes, accountedBytes,
    capacityBytes: capacity, remainingBytes: capacity - accountedBytes }
}

export const toGiB = bytes => bytes / GiB

// Preserve the sign of the capacity comparison even below the display resolution.
export function memoryFigure(bytes, divisor = GiB) {
  const value = bytes / divisor
  if (value > 0 && value < 0.001) return '小于 0.001'
  return value.toLocaleString('zh-CN', { maximumFractionDigits: 3, minimumFractionDigits: 3 })
}
