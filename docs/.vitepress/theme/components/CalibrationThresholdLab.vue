<script setup>
import { computed, ref } from 'vue'

import { answers as rows, accept } from '../utils/confidence-buckets.mjs'
const strict = ref(false)
const threshold = ref(6)
const accepted = computed(() => rows.filter(([p]) => accept(p,threshold.value,strict.value)))
const errors = computed(() => accepted.value.filter(([,y]) => y === 0).length)
</script>

<template>
  <section class="calibration-threshold" aria-label="按概率选择答卷">
    <label>接受阈值 <output>{{ (threshold / 10).toFixed(1) }}</output>
      <input v-model.number="threshold" type="range" min="0" max="10" step="1"
        :aria-valuetext="(threshold / 10).toFixed(1)" />
    </label>
    <div class="policy" role="group" aria-label="接受条件">
      <button type="button" :aria-pressed="!strict" @click="strict=false">至少达到</button>
      <button type="button" :aria-pressed="strict" @click="strict=true">严格高于</button>
    </div>
    <ul aria-label="八份手写答卷">
      <li v-for="([p,y],i) in rows" :key="i" :class="{ kept: accept(p,threshold,strict) }">
        <strong>CAL0{{ i+1 }}</strong>
        <span>概率 {{ p/10 }} · {{ y ? '答对' : '答错' }}</span>
        <span>{{ accept(p,threshold,strict) ? '接受' : '转交' }}</span>
      </li>
    </ul>
    <p aria-live="polite">覆盖率 {{ accepted.length }}/8，接受项中的错误比例{{ accepted.length ? '为 '+errors+'/'+accepted.length : '未定义（没有接受项）' }}。</p>
  </section>
</template>

<style scoped>
.calibration-threshold { padding: 1rem; margin: 1.25rem 0; border: 1px solid var(--vp-c-divider); border-radius: 8px; }
label { display: flex; align-items: center; flex-wrap: wrap; gap: .6rem; font-weight: 600; }
button { min-height:44px; padding:.25em; border:1px solid var(--vp-c-divider); border-radius:.35em; font:inherit; }
button[aria-pressed=true] { color:var(--vp-c-white); background:var(--vp-c-brand-3); }
:is(input,button):focus-visible { outline:2px solid var(--vp-c-brand-1); outline-offset:3px; }
.policy { display:grid; grid-template-columns:1fr 1fr; gap:.4em; margin:.6em 0; }
input { min-height:44px; width: min(14rem,100%); accent-color: var(--vp-c-brand-1); }
.calibration-threshold ul { display: grid; grid-template-columns: repeat(auto-fit,minmax(7.5rem,1fr)); gap: .5rem; list-style: none; padding: 0; }
.calibration-threshold li { display: grid; margin: 0; padding: .45rem; border: 1px solid var(--vp-c-divider); border-radius: 4px; font-size: .91em; }
.kept { background: var(--vp-c-brand-soft); }
.calibration-threshold p { margin: 0; }
</style>
