<script setup>
import { ref } from 'vue'
import { inspectWeight, predict, trainStep } from '../utils/one-parameter.mjs'

const step = ref(0)
const limit = 4
const runs = [0.1, 0.2, 0.5].map(rate => {
  const states = [inspectWeight(0)]
  for (let i = 0; i < limit; i++) states.push(trainStep(states[i].weight, rate).after)
  return { rate, states }
})
const position = w => (w + 10) * 5 + '%'
</script>

<template>
  <section class="compare-rates" aria-label="三种学习率的四步实验">
    <div class="controls">
      <button type="button" :disabled="!step" @click="step--">上一步</button>
      <strong>第 {{ step }} / {{ limit }} 步</strong>
      <button type="button" :disabled="step === limit" @click="step++">下一步</button>
    </div>
    <input v-model.number="step" type="range" aria-label="已训练步数" min="0" :max="limit" step="1" />
    <div class="scale" aria-hidden="true">
      <span>−10</span><span class="zero">0</span><b>目标 2</b><span>10</span>
    </div>
    <div aria-live="polite" aria-atomic="true">
      <span class="visually-hidden">已训练 {{ step }} 步</span>
      <div v-for="{ rate, states } in runs" :key="rate" class="run">
        <div class="track" aria-hidden="true">
          <i :style="{ left: position(states[step].weight) }"></i>
        </div>
        <div class="values">
          <span>学习率<strong>{{ rate }}</strong></span>
          <span>参数 w<strong>{{ states[step].weight }}</strong></span>
          <span>损失<strong>{{ states[step].loss }}</strong></span>
          <span>3 盒的预测<strong>{{ predict(states[step].weight, 3) }}</strong></span>
        </div>
      </div>
    </div>
    <button type="button" class="reset" :disabled="!step" @click="step = 0">回到起点</button>
  </section>
</template>

<style scoped>
.compare-rates {
  container-type: inline-size;
  margin: 22px 0;
  padding: 18px clamp(12px, 4%, 26px) 8px;
  border: 1px solid var(--vp-c-divider);
  border-radius: 12px;
  font-variant-numeric: tabular-nums;
  line-height: 1.5;
}
.controls, .scale { display: flex; justify-content: space-between; align-items: center; }
.controls strong { font-size: 15px; }
button { min-height: 44px; padding: 0 14px; font-size: 15px; border-radius: 7px; }
.controls button { background: #0061bf; color: var(--vp-c-white); }
.controls button:enabled:hover { background: #004f9b; }
button:disabled { opacity: .5; cursor: default; }
.reset { display: block; margin: 0 auto; color: var(--vp-c-brand-1); }
.reset:enabled:hover { text-decoration: underline; }
input { margin: 6px 0 12px; width: 100%; height: 36px; cursor: pointer; accent-color: var(--vp-c-brand-1); }
:is(button, input):focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 3px; }
.scale, .track { position: relative; margin-inline: 7px; }
.scale { color: var(--vp-c-text-2); font-size: 13px; }
.zero, .scale b { position: absolute; }
.zero { left: 50%; transform: translateX(-50%); }
.scale b { left: 60%; color: var(--vp-c-brand-1); transform: translateX(-9px); }
.track { height: 34px; display: flex; align-items: center; }
.track::before { content: ''; width: 100%; border-top: 2px solid var(--vp-c-divider); }
.track::after { content: ''; position: absolute; left: 50%; width: 10%; height: 24px; border-left: 1px solid var(--vp-c-text-2); border-right: 2px dashed var(--vp-c-brand-1); }
.track i { position: absolute; z-index: 1; transform: translateX(-50%); width: 13px; height: 13px; background: var(--vp-c-brand-1); border-radius: 50%; }
.values { display: grid; grid-template-columns: 1fr 1fr 1.4fr 1.1fr; gap: 6px; padding-bottom: 10px; color: var(--vp-c-text-2); font-size: 14px; }
.values strong { display: block; font-size: 16px; color: var(--vp-c-text-1); }
@container (max-width: 430px) {
  .values { grid-template-columns: 1fr 1fr; }
  button { padding: 0 10px; }
}
</style>
