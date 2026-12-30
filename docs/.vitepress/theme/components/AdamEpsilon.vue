<script setup>
import { computed, ref } from 'vue'
import { compareAdam, gradients, times, betas, policies, rate } from '../utils/adam-epsilon.mjs'

const gradient = ref(gradients[0])
const step = ref(1)
const beta2 = ref(.99)
const policy = ref('same')
const names = { same:'直接用原值', first:'沿用首步换算值', each:'每步重新换算' }
const result = computed(() => compareAdam(gradient.value, step.value, beta2.value, policy.value))
const series = computed(() => [
  { id:'torch', label:'PyTorch', value:result.value.torch },
  { id:'handout', label:'讲义公式', value:result.value.other }
])
const note = computed(() => {
  if (policy.value === 'each') return '这一步两边的分母已经对齐。换个步数再看。'
  if (policy.value === 'first') return step.value === 1
    ? '第 1 步刚好对齐。切到第 10 步，看看旧换算值还合不合用。'
    : '首步换算值偏小，讲义公式这一步会多走一些。'
  if (gradient.value === 2) return '梯度远大于两边的小量。显示的位数有限，两行看起来可能相同。'
  return '两边填入同一个数，讲义公式换算到修正后的分母里，小量会变大。'
})
</script>

<template>
  <section class="adam-epsilon" aria-label="比较两种 AdamW 公式的单步减量">
    <strong>这一步从参数里减去多少？</strong>
    <p class="fixed">从零开始累计两个矩，每步给同一个正梯度。学习率 0.1，关闭衰减。</p>
    <div class="choice" role="group" aria-label="每步给定的梯度">
      <span>梯度</span>
      <button v-for="(g,i) in gradients" :key="g" type="button"
        :aria-pressed="gradient === g" @click="gradient = g">{{ ['10⁻⁸','10⁻⁶','2'][i] }}</button>
    </div>
    <div class="choice" role="group" aria-label="查看第几步">
      <span>步数</span>
      <button v-for="t in times" :key="t" type="button"
        :aria-pressed="step === t" @click="step = t">{{ t }}</button>
    </div>
    <div class="choice" role="group" aria-label="二阶矩系数">
      <span>β₂</span>
      <button v-for="b in betas" :key="b" type="button"
        :aria-pressed="beta2 === b" @click="beta2 = b">{{ b }}</button>
    </div>
    <p class="prompt">给讲义公式填入哪个小量？</p>
    <div class="policy" role="group" aria-label="给讲义公式填入哪个小量">
      <button v-for="p in policies" :key="p" type="button"
        :aria-pressed="policy === p" @click="policy = p">{{ names[p] }}</button>
    </div>
    <div aria-live="polite" aria-atomic="true">
      <div class="row" v-for="line in series" :key="line.id" :data-series="line.id">
        <div class="caption">
          <span>{{ line.label }}</span><b>{{ line.value.toFixed(9) }}</b>
        </div>
        <div class="scale" aria-hidden="true"><i :style="{width:(line.value/rate)*100+'%'}"></i></div>
      </div>
      <p class="readout">第 {{ step }} 步，给讲义公式填入 <b>{{ result.input.toExponential(4) }}</b>，换到修正后的分母里相当于 <b>{{ result.effective.toExponential(4) }}</b>。</p>
      <p class="conclusion">{{ note }}</p>
    </div>
  </section>
</template>

<style scoped>
.adam-epsilon { margin:1.4em 0; padding:clamp(12px,2.5vw,22px); border:1px solid var(--vp-c-divider); border-radius:12px; }
.fixed,.readout,.conclusion { font-size:.94em; line-height:1.65; margin:.45em 0 .85em; }
.fixed,.readout { color:var(--vp-c-text-2); }
.choice,.policy { display:flex; gap:6px; flex-wrap:wrap; align-items:center; margin:7px 0; }
.choice span { min-width:2.5em; font-weight:600; }
button { flex:1 1 3.6em; padding:5px 7px; min-height:44px; background:var(--vp-c-bg); color:var(--vp-c-text-1); border:1px solid var(--vp-c-divider); border-radius:7px; font-size:.94em; line-height:1.35; }
button:hover { border-color:var(--vp-c-brand-1); }
button:focus-visible { outline:2px solid var(--vp-c-brand-1); outline-offset:2px; }
button[aria-pressed=true] { font-weight:650; color:var(--vp-c-brand-1); border-color:currentColor; background:var(--vp-c-brand-soft); }
.prompt { font-size:.95em; font-weight:600; margin:14px 0 4px; }
.policy { margin:5px 0 18px; }
.policy button { flex-basis:8.5em; }
.caption { display:flex; justify-content:space-between; align-items:baseline; flex-wrap:wrap; gap:3px 8px; }
b { font-family:var(--vp-font-family-mono); font-size:.96em; color:var(--vp-c-text-1); white-space:nowrap; }
.scale { background:var(--vp-c-bg-soft); height:10px; border-radius:3px; overflow:hidden; margin:4px 0 12px; }
i { display:block; height:100%; background:var(--vp-c-brand-1); }
[data-series=handout] i { background:repeating-linear-gradient(110deg,#a46223 0 5px,#d8a66b 5px 8px); }
.conclusion { margin:8px 0 0; }
@media(max-width:460px) {
  .choice span { min-width:2.2em; }
  .choice button { flex-basis:2.8em; padding-inline:3px; }
}
</style>
