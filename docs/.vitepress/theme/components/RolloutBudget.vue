<script setup>
import { computed, ref } from 'vue'
import { rolloutBudget } from '../utils/rollout-budget.mjs'
const step = ref(9)
const budget = computed(() => rolloutBudget(step.value))
</script>

<template>
  <section class="study rollout-budget" aria-label="算一算恢复训练还要采多少份回答">
    <label>已完成 <b>{{ step }}</b> / 24 次奖励更新
      <input v-model.number="step" type="range" min="0" max="24" step="1"
             :aria-valuetext="step + ' 次更新'" />
    </label>
    <div class="tools">
      <button v-for="n in [8,9,10,23]" :key="n" type="button" :aria-pressed="step === n" @click="step = n">第 {{ n }} 步</button>
    </div>
    <p class="quiet">每批两格。实心表示更新完成，空心表示尚未更新。</p>
    <div class="batches" aria-hidden="true">
      <div v-for="(used,i) in budget.batches" :key="i" :class="{partial:used === 1}">
        <span>批 {{ i+1 }}</span>
        <i v-for="k in 2" :key="k" :class="{done:k <= used}" />
      </div>
    </div>
    <div role="status" aria-atomic="true">
      <p class="next">
        <strong>{{ step === 9 ? '实际恢复点' : '按规则推算' }}</strong>
        <span v-if="budget.pending">下一步沿用第 {{ budget.pending }} 批的 16 份回答。</span>
        <span v-else-if="budget.left">下一步新采第 {{ budget.finished + 1 }} 批。</span>
        <span v-else>12 批都完成了。</span>
      </p>
      <div class="numbers">
        <div>完整用完<b>{{ budget.finished }} 批</b></div>
        <div>取题游标<b>{{ budget.cursor }}</b></div>
        <div>剩余更新<b>{{ budget.left }} 次</b></div>
        <div>还要新采<b>{{ budget.newAnswers }} 份</b></div>
      </div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
input { display:block; margin:0; width:100%; min-height:44px; accent-color:var(--mark); }
input:focus-visible { outline:2px solid var(--mark); }
.tools button { min-height:44px; }
.tools button[aria-pressed=true] { background:var(--vp-c-brand-3); color:white; }
.batches,.numbers { display:grid; grid-template-columns:repeat(6,minmax(0,1fr)); gap:.6em; }
.batches div { display:grid; grid-template-columns:1fr 1fr; gap:.18em; color:var(--mark); }
.batches span { grid-column:1/-1; font-size:.9em; text-align:center; }
.batches i { border:1px solid currentColor; border-radius:.15em; height:.8em; }
.batches .done { background:currentColor; }
.batches .partial { color:var(--alt); font-weight:700; }
.numbers { grid-template-columns:repeat(4,minmax(0,1fr)); }
.numbers div { background:var(--tint); padding:.4em; }
.numbers b { display:block; color:var(--mark); }
.next strong { margin-right:.5em; }
@container (max-width:30em) {
  .batches { grid-template-columns:repeat(4,minmax(0,1fr)); }
  .numbers { grid-template-columns:repeat(2,minmax(0,1fr)); }
}
@container (max-width:16em) {
  .batches { grid-template-columns:repeat(3,minmax(0,1fr)); }
  .numbers { font-size:.9em; }
}
</style>
