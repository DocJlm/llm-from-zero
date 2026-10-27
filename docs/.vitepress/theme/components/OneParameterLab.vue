<script setup>
import { computed, ref, useId } from 'vue'
import { inspectWeight, predict, trainStep } from '../utils/one-parameter.mjs'

const id = useId()
const start = ref(0)
const rate = ref(0.1)
const weight = ref(0)
const input = ref(3)
const history = ref([inspectWeight(0)])
const lastStep = ref(null)
const state = computed(() => inspectWeight(weight.value))
const stepCount = computed(() => history.value.length - 1)
const stopped = computed(() => stepCount.value >= 20 || Math.abs(weight.value) > 1e6)
const inference = computed(() => {
  try {
    if (input.value === '') throw new Error('请输入一个数字。')
    if (input.value < 0) throw new Error('这个盒数例子只使用非负输入。')
    return { value: predict(weight.value, input.value), error: '' }
  } catch (error) { return { value: null, error: error.message } }
})
const format = value => Math.abs(value) >= 10000 || (value !== 0 && Math.abs(value) < 0.0001)
  ? value.toExponential(3)
  : value.toLocaleString('zh-CN', { maximumFractionDigits: 8 })
const px = w => 42 + (w + 2) * 46
const py = loss => 192 - loss * 4
const curve = Array.from({ length: 161 }, (_, i) => {
  const w = -2 + i / 20
  return `${px(w)},${py(inspectWeight(w).loss)}`
}).join(' ')
const visibleHistory = computed(() => history.value.filter(item => item.weight >= -2 && item.weight <= 6))
const outside = computed(() => weight.value < -2 || weight.value > 6)

function reset() {
  weight.value = start.value
  history.value = [inspectWeight(weight.value)]
  lastStep.value = null
}
function advance(count = 1) {
  for (let i = 0; i < count && !stopped.value; i++) {
    const transition = trainStep(weight.value, rate.value)
    lastStep.value = transition
    weight.value = transition.after.weight
    history.value.push(transition.after)
  }
}
</script>

<template>
  <section class="parameter-lab" :aria-labelledby="`${id}-title`">
    <div class="lab-heading">
      <div><p class="eyebrow">每一步都能手算</p><h3 :id="`${id}-title`">训练时，究竟改变了什么？</h3></div>
      <button type="button" class="secondary" @click="reset">重新开始</button>
    </div>
    <p class="intro">固定使用两行练习数据：1 盒 → 2 支，2 盒 → 4 支。模型只做一件事：<strong>预测支数 = 参数 w × 盒数</strong>。下面的数值由这两行数据直接计算。</p>
    <div class="controls">
      <label>参数起点<select v-model.number="start" @change="reset"><option :value="0">0</option><option :value="1">1</option><option :value="2">2（恰好正确）</option><option :value="4">4</option></select></label>
      <label>学习率（换值会重开）<select v-model.number="rate" @change="reset"><option :value="0.05">0.05 · 小步</option><option :value="0.1">0.1 · 默认</option><option :value="0.2">0.2 · 本例一步到位</option><option :value="0.39">0.39 · 来回靠近</option><option :value="0.4">0.4 · 等幅来回</option><option :value="0.5">0.5 · 越走越远</option></select></label>
    </div>
    <div class="actions">
      <button type="button" :disabled="stopped" @click="advance()">训练一步</button>
      <button type="button" class="secondary" :disabled="stopped" @click="advance(5)">连续训练五步</button>
    </div>
    <div class="metrics" role="status" aria-live="polite" aria-atomic="true">
      <span>已训练（步）<strong>{{ stepCount }}</strong></span>
      <span>当前参数 w <strong>{{ format(weight) }}</strong></span>
      <span>平均平方误差 <strong>{{ format(state.loss) }}</strong></span>
    </div>
    <div class="plot-grid">
      <div class="loss-plot">
        <svg viewBox="0 0 450 235" role="img" :aria-labelledby="`${id}-plot-title ${id}-plot-description`">
          <title :id="`${id}-plot-title`">不同参数对应的训练损失</title>
          <desc :id="`${id}-plot-description`">横轴是参数 w，范围负二到六；纵轴是损失，范围零到四十。曲线最低点为 w 等于二、损失为零。圆点表示落在图内的训练步骤。当前参数 {{ format(weight) }}，损失 {{ format(state.loss) }}。</desc>
          <path d="M42 27 V192 H417" class="axis" />
          <g v-for="tick in [0, 10, 20, 30, 40]" :key="tick">
            <line x1="42" x2="410" :y1="py(tick)" :y2="py(tick)" class="grid-line" />
            <text x="34" :y="py(tick) + 4" text-anchor="end">{{ tick }}</text>
          </g>
          <g v-for="tick in [-2, 0, 2, 4, 6]" :key="tick"><text :x="px(tick)" y="210" text-anchor="middle">{{ tick }}</text></g>
          <text x="42" y="17">损失</text><text x="416" y="228" text-anchor="end">参数 w</text>
          <polyline :points="curve" class="loss-line" />
          <circle v-for="(point, index) in visibleHistory" :key="index" :cx="px(point.weight)" :cy="py(point.loss)" r="3" class="past-point" />
          <circle v-if="!outside" :cx="px(weight)" :cy="py(state.loss)" r="6" class="current-point" />
        </svg>
        <p>实线是逐点计算出的损失函数，圆点是训练轨迹。它不是大模型的训练曲线。</p>
        <p v-if="outside" class="notice">当前参数超出图中的 −2 到 6 范围，圆点暂不显示；上方仍保留实际计算值。</p>
      </div>
      <div class="training-results">
        <p class="panel-title">把当前参数放回训练数据</p>
        <div class="table-wrap" tabindex="0" role="region" aria-label="训练样本的预测和误差，宽表可横向滚动"><table><thead><tr><th>盒数</th><th>答案</th><th>预测</th><th>误差平方</th></tr></thead><tbody><tr v-for="row in state.rows" :key="row.x"><td>{{ row.x }}</td><td>{{ row.y }}</td><td>{{ format(row.predicted) }}</td><td>{{ format(row.squaredError) }}</td></tr></tbody></table></div>
        <p class="table-help">数字较长时，可以横向滚动表格。</p>
        <p v-if="lastStep" class="equation">刚才这一步：{{ format(lastStep.before.weight) }} − {{ rate }} × ({{ format(lastStep.before.gradient) }}) = {{ format(weight) }}。括号里的数叫梯度，正文会解释。</p>
        <p v-else class="equation">先点“训练一步”，比较预测和答案。</p>
      </div>
    </div>
    <div class="inference-panel">
      <div><h4>现在只做推理</h4><p>改变输入，观察输出。上面的参数和训练步数保持不变。</p></div>
      <label>输入盒数<input v-model.number="input" type="number" min="0" step="1" inputmode="decimal" /></label>
      <output v-if="!inference.error">{{ format(weight) }} × {{ format(input) }} = <strong>{{ format(inference.value) }}</strong> 支</output>
      <p v-else role="alert">{{ inference.error }}</p>
    </div>
    <p v-if="stopped" class="notice">本轮演示已暂停：最多训练 20 步，参数绝对值超过一百万也会暂停。可重新开始。</p>
    <p class="boundary">界面数值作了舍入；很小或很大的值采用科学计数法，例如 1e−6 表示百万分之一。损失只衡量这两行数据，它下降不代表所有新输入都正确。</p>
  </section>
</template>

<style scoped>
.parameter-lab { margin: 2rem 0; padding: 22px; border: 1px solid var(--vp-c-divider); border-radius: 14px; background: var(--vp-c-bg-soft); }
.lab-heading { display: flex; justify-content: space-between; gap: 16px; align-items: center; }
.parameter-lab .eyebrow { color: var(--vp-c-text-2); margin: 0 0 6px; font-size: 13px; }
.parameter-lab h3 { margin: 0; padding: 0; border: 0; font-size: 21px; }
.parameter-lab h4 { margin: 0; }
.intro, .boundary { font-size: 15px; line-height: 1.8; }
.controls { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin: 20px 0 14px; }
.parameter-lab label { display: flex; flex-direction: column; gap: 6px; font-size: 14px; }
.parameter-lab select, .parameter-lab input { width: 100%; min-width: 0; border: 1px solid var(--vp-c-divider); border-radius: 6px; padding: 9px 10px; color: var(--vp-c-text-1); background: var(--vp-c-bg); font: inherit; }
.parameter-lab select { appearance: auto; }
.parameter-lab button { border: 1px solid var(--vp-c-brand-1); border-radius: 7px; background: var(--vp-c-brand-1); color: var(--vp-c-white); padding: 9px 13px; font-size: 14px; font-weight: 600; cursor: pointer; line-height: 1.5; }
.parameter-lab button.secondary { color: var(--vp-c-text-1); border-color: var(--vp-c-divider); background: var(--vp-c-bg); }
.parameter-lab button:disabled { opacity: .5; cursor: default; }
.parameter-lab :is(button, select, input, .table-wrap):focus-visible { outline: 3px solid var(--vp-c-brand-1); outline-offset: 3px; }
.actions { display: flex; flex-wrap: wrap; gap: 10px; }
.metrics { display: grid; grid-template-columns: .8fr 1fr 1.2fr; gap: 12px; padding: 18px 0; font-size: 13px; }
.metrics strong { display: block; font-size: 24px; font-weight: 600; overflow-wrap: anywhere; line-height: 1.5; }
.plot-grid { display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); gap: 18px; }
.plot-grid > * { min-width: 0; }
.loss-plot svg { width: 100%; display: block; background: var(--vp-c-bg); border-radius: 8px; }
.loss-plot text { font-size: 18px; fill: var(--vp-c-text-2); }
.axis { fill: none; stroke: var(--vp-c-text-2); }
.grid-line { stroke: var(--vp-c-divider); stroke-dasharray: 2 3; }
.loss-line { fill: none; stroke: var(--vp-c-brand-1); stroke-width: 2.5; }
.past-point { fill: var(--vp-c-text-2); }
.current-point { fill: var(--vp-c-brand-1); stroke: var(--vp-c-bg); stroke-width: 2; }
.loss-plot p, .equation, .boundary { color: var(--vp-c-text-2); }
.loss-plot p, .equation, .table-help { font-size: 13px; line-height: 1.7; margin: 10px 0; }
.table-help { color: var(--vp-c-text-2); }
.parameter-lab .panel-title { margin: 0 0 9px; font-size: 14px; font-weight: 600; }
.table-wrap { overflow-x: auto; }
.parameter-lab table { display: table; width: 100%; margin: 0; font-size: calc(var(--ev-table-unit) * 12); white-space: nowrap; }
.parameter-lab :is(th, td) { padding: 5px 7px; min-width: 0; font-size: calc(var(--ev-table-unit) * 13); }
.inference-panel { display: grid; grid-template-columns: 1fr 115px; gap: 12px; margin-top: 18px; padding-top: 18px; border-top: 1px solid var(--vp-c-divider); }
.inference-panel p { font-size: 14px; margin: 5px 0; }
.inference-panel output { grid-column: 1 / -1; font-size: 18px; overflow-wrap: anywhere; }
.parameter-lab .notice { color: var(--vp-c-text-1); padding: 10px; border-left: 3px solid var(--vp-c-brand-1); background: var(--vp-c-bg); font-size: 14px; }
@media (max-width: 700px) { .plot-grid { grid-template-columns: 1fr; } }
@media (max-width: 450px) { .parameter-lab { padding: 16px; } .controls, .inference-panel { grid-template-columns: 1fr; } .metrics { grid-template-columns: 1fr 1fr; } .metrics span:last-child { grid-column: 1 / -1; } .lab-heading { align-items: flex-start; flex-wrap: wrap; } .lab-heading button { flex-shrink: 0; } .parameter-lab h3 { font-size: 19px; } }
</style>
