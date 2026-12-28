<script setup>
import { computed, ref } from 'vue'
import { aggregate, bands, presets } from '../utils/ruler-averages.mjs'

const weights = ref([...presets[0].weights])
const score = computed(()=>aggregate(weights.value))
const isActive = p=>p.weights.every((w,i)=>w===weights.value[i])
const tenth = n=>(n/10).toFixed(1)
</script>

<template>
  <section class="ruler-averages" aria-label="用四档长度的分数复算平均值">
    <div class="ruler-presets" role="group" aria-label="三种教学假设">
      <button v-for="p in presets" :key="p.label" type="button"
        :aria-pressed="isActive(p)" @click="weights = [...p.weights]">{{ p.label }}</button>
    </div>
    <p class="hint">选一种假设，或拖动滑块改变各档的份数。四个模型共用同一组权重。</p>
    <div class="bands">
      <label v-for="(label,i) in bands" :key="label">
        <span>{{ label }} <b>{{ weights[i] }} 份</b></span>
        <input type="range" min="0" max="24" step="1" v-model.number="weights[i]"
          :aria-label="label + ' 的份数'" :aria-valuetext="weights[i]+' 份'">
      </label>
    </div>
    <div class="status" role="status" aria-atomic="true">
      <template v-if="score.total">共 {{ score.total }} 份，{{ score.matches }} / 4 行与表中均分相符。</template>
      <template v-else>四档都是零，无法计算平均值。请给任一档加一份。</template>
    </div>
    <ul v-if="score.total" class="comparisons">
      <li v-for="r in score.results" :key="r.name">
        <div class="model"><strong>{{ r.name }}</strong><span :class="{ match:r.match }">{{ r.match ? '相符' : '有差异' }}</span></div>
        <div class="numbers">
          <span>复算 {{ tenth(r.sum) }} ÷ {{ score.total }}</span>
          <span>取一位 <b>{{ tenth(r.tenth) }}</b></span>
          <span>原表 {{ tenth(r.printed) }}</span>
        </div>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.ruler-averages { border:1px solid var(--vp-c-divider); background:var(--vp-c-bg); border-radius:12px; margin:1.5em 0; padding:clamp(.75rem,2vw,1.2rem); font-variant-numeric:tabular-nums; }
.ruler-presets,.model,.numbers { display:flex; gap:.35rem .8rem; flex-wrap:wrap; align-items:baseline; }
.ruler-presets { gap:.5rem; }
.ruler-presets button { font:inherit; line-height:1.45; min-height:44px; padding:.3em .68em; border:1px solid var(--vp-c-divider); border-radius:.5rem; color:var(--vp-c-text-1); }
.ruler-presets button[aria-pressed="true"] { color:var(--vp-c-brand-1); background:var(--vp-c-brand-soft); border-color:currentColor; }
.ruler-presets button:hover { border-color:var(--vp-c-brand-1); }
.ruler-averages :is(button,input):focus-visible { outline:2px solid var(--vp-c-brand-1); outline-offset:3px; }
.ruler-averages .hint { margin:.8rem 0; font-size:.93em; color:var(--vp-c-text-2); text-wrap:pretty; }
.bands { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr)); gap:.25rem 1.25rem; }
.bands label { display:grid; min-width:0; }
.bands label span,.model { display:flex; justify-content:space-between; flex-wrap:wrap; }
.bands input { min-width:0; width:100%; min-height:44px; margin:0; accent-color:var(--vp-c-brand-1); cursor:pointer; }
.status { padding:.65em; border-radius:.45rem; background:var(--vp-c-bg-soft); text-wrap:balance; font-weight:600; }
.ruler-averages .comparisons { list-style:none; margin:0; padding:0; }
.ruler-averages .comparisons li { margin:0; padding:.75rem 0; border-bottom:1px solid var(--vp-c-divider); }
.ruler-averages .comparisons li:last-child { border:0; padding-bottom:0; }
.numbers { margin-top:.22em; color:var(--vp-c-text-2); font-size:.92em; }
.model span,.numbers span { white-space:nowrap; }
.model .match { color:var(--vp-c-brand-1); }
.numbers b { color:var(--vp-c-text-1); }
</style>
