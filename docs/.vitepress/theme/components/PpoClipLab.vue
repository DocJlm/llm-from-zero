<script setup>
import { computed, ref, useId } from 'vue'

const titleId = useId()
const hundredths = ref(150)
const advantage = ref(2)
const ratio = computed(() => hundredths.value / 100)
const raw = computed(() => ratio.value * advantage.value)
const bounded = computed(() => Math.min(1.2, Math.max(.8, ratio.value)) * advantage.value)
const objective = computed(() => Math.min(raw.value, bounded.value))
const edge = computed(() => advantage.value > 0 ? 120 : 80)
const leftSlope = computed(() => (advantage.value > 0 ? hundredths.value <= edge.value : hundredths.value > edge.value) ? advantage.value : 0)
const rightSlope = computed(() => (advantage.value > 0 ? hundredths.value < edge.value : hundredths.value >= edge.value) ? advantage.value : 0)
const x = r => 38 + (r - .5) * 250
const y = v => 14 + (3 - v) * 25
const points = computed(() => [.5, .8, 1, 1.2, 1.5].map(r => {
  const a = advantage.value
  return [x(r), y(Math.min(r * a, Math.max(.8, Math.min(1.2, r)) * a))].join(',')
}).join(' '))
</script>

<template>
  <section class="ppo-lab" :aria-labelledby="titleId">
    <h3 :id="titleId">同一个概率比，换个优势会怎样？</h3>
    <label>这次行动的优势
      <select v-model.number="advantage"><option :value="2">+2</option><option :value="-2">−2</option></select>
    </label>
    <label :for="titleId+'-ratio'">当前概率 ÷ 采样时的概率 <output>{{ ratio.toFixed(2) }}</output></label>
    <input :id="titleId+'-ratio'" v-model.number="hundredths" type="range" min="50" max="150" step="1">
    <svg viewBox="0 0 320 198" role="img" :aria-label="'单个样本的 PPO 目标。概率比 '+ratio.toFixed(2)+'，目标 '+objective.toFixed(2)">
      <rect :x="x(.8)" y="12" :width="x(1.2)-x(.8)" height="154" fill="var(--vp-c-bg-alt)" />
      <g stroke="var(--vp-c-text-2)" fill="none"><path d="M38 12V166H288"/><path d="M38 89H288" stroke-dasharray="3 4"/></g>
      <g fill="var(--vp-c-text-2)" font-size="11"><text x="32" y="18" text-anchor="end">3</text><text x="32" y="93" text-anchor="end">0</text><text x="32" y="168" text-anchor="end">−3</text>
        <text v-for="r in [.5,.8,1,1.2,1.5]" :key="r" :x="x(r)" y="183" text-anchor="middle">{{ r }}</text>
      </g>
      <polyline :points="points" fill="none" stroke="var(--vp-c-brand-1)" stroke-width="3"/>
      <circle :cx="x(ratio)" :cy="y(objective)" r="5" fill="var(--vp-c-brand-1)" stroke="var(--vp-c-bg)" stroke-width="1.5"/>
    </svg>
    <p class="caption">横轴是概率比，纵轴是该样本的目标。阴影表示 0.8 到 1.2。</p>
    <dl><div><dt>原始项</dt><dd>{{ raw.toFixed(2) }}</dd></div><div><dt>裁剪项</dt><dd>{{ bounded.toFixed(2) }}</dd></div><div><dt>取较小值</dt><dd>{{ objective.toFixed(2) }}</dd></div></dl>
    <p class="slope" role="status">左侧斜率 {{ leftSlope }}，右侧斜率 {{ rightSlope }}。{{ leftSlope !== rightSlope ? '这里是折点。' : (leftSlope === 0 ? '这个样本的目标处于平台。' : '概率比再变一点，目标也会变。') }}</p>
  </section>
</template>

<style scoped>
.ppo-lab { padding: 1rem 1.15rem; margin: 1.3rem 0; border: 1px solid var(--vp-c-divider); border-radius: .7rem; background: var(--vp-c-bg-soft); }
.ppo-lab h3 { margin: 0 0 .8rem; }
.ppo-lab label { display: flex; flex-wrap: wrap; align-items: center; gap: .5rem; margin: .55rem 0; font-weight: 600; }
.ppo-lab select { padding: .2rem .5rem; color: var(--vp-c-text-1); background: var(--vp-c-bg); border: 1px solid var(--vp-c-divider); border-radius: .3rem; }
.ppo-lab input { width: 100%; accent-color: var(--vp-c-brand-1); }
.ppo-lab svg { display: block; width: min(100%,28rem); margin: .5rem auto; background: var(--vp-c-bg); }
.ppo-lab .caption { font-size: .88rem; color: var(--vp-c-text-2); margin: .4rem 0; }
.ppo-lab dl { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,6em),1fr)); gap: .4rem; }
.ppo-lab dl div { padding: .45rem; background: var(--vp-c-bg); }
.ppo-lab dd { margin: .2rem 0 0; font-variant-numeric: tabular-nums; font-weight: 650; }
.ppo-lab .slope { margin: .65rem 0 0; }
.ppo-lab select, .ppo-lab input { min-height:44px; }
@media (max-width:420px) {
  .ppo-lab { padding:.8rem; }
  .ppo-lab dl { grid-template-columns:1fr; }
  .ppo-lab dl div { display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; }
  .ppo-lab dd { margin:0; }
}
</style>
