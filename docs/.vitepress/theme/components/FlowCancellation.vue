<script setup>
import { computed, ref } from 'vue'
import study from '../data/flow-cancellation.json'

const start = ref(1)
const steps = ref(5)
const point = computed(() => study.cases.find(p => p.start === start.value && p.steps === steps.value))
const terms = [
  ['field', '场带来的偏移'],
  ['solver', '求解误差'],
  ['total', '相对原目标的总误差']
]
const signed = value => (value < 0 ? '−' : '+') + Math.abs(value).toFixed(6)
const bar = value => ({
  width: Math.abs(value) / 1.6 * 100 + '%',
  left: (0.5 + Math.min(value, 0) / 1.6) * 100 + '%'
})
function reset () {
  start.value = 1
  steps.value = 5
}
</script>

<template>
  <section class="flow-cancel" aria-label="误差相加还是抵消">
    <header><strong>两项误差朝哪边？</strong><button type="button" @click="reset">复位</button></header>
    <div class="settings">
      <label>起点
        <select v-model.number="start">
          <option v-for="x of study.starts" :key="x" :value="x">{{ x }}</option>
        </select>
      </label>
      <label>Euler 步数
        <select v-model.number="steps">
          <option v-for="n of study.budgets" :key="n" :value="n">{{ n }}</option>
        </select>
      </label>
    </div>
    <p class="axis" aria-hidden="true"><span>−0.8</span><span>0</span><span>+0.8</span></p>
    <div aria-live="polite" aria-atomic="true">
      <div v-for="[key,title] in terms" :key="key" class="term" :class="key">
        <div class="caption"><span>{{ title }}</span><b>{{ signed(point[key]) }}</b></div>
        <div class="track" aria-hidden="true"><i :style="bar(point[key])" /></div>
      </div>
      <div class="reading">
        <strong>{{ point.field * point.solver < 0 ? '方向相反，部分抵消。' : '方向相同，偏差叠加。' }}</strong>
        <div>原目标 <b>{{ point.target.toFixed(6) }}</b></div>
        <div>加偏场准确终点 <b>{{ point.biased_target.toFixed(6) }}</b></div>
        <div>Euler 终点 <b>{{ point.numerical.toFixed(6) }}</b></div>
      </div>
    </div>
    <p class="hint">横条从零出发。向左为负，向右为正。先用原值相加，再显示六位小数。</p>
  </section>
</template>

<style scoped>
.flow-cancel {
  --ink:#155c88; --rust:#a84214; --sum:#18765b;
  padding:1.25rem; margin:1.5rem 0; border:1px solid var(--vp-c-divider);
  border-top:3px solid var(--ink); border-radius:6px; background:var(--vp-c-bg-soft);
  font-size:.9rem; line-height:1.55;
}
.dark .flow-cancel { --ink:#87c6f7; --rust:#ffb590; --sum:#73d6b9; }
header,.settings,.caption,.reading div,.flow-cancel .axis { display:flex; justify-content:space-between; align-items:center; gap:.75rem; }
header { font-size:1.06rem; }
select,button { min-height:44px; min-width:44px; cursor:pointer; }
button { color:var(--ink); font-size:.85rem; }
button:focus-visible,select:focus-visible { outline:2px solid var(--ink); outline-offset:2px; }
.settings { margin:.65rem 0 1rem; }
label { flex:1; }
select { display:block; width:100%; margin-top:.3rem; padding:.4rem .6rem; font:inherit; color:inherit;
  background:var(--vp-c-bg); border:1px solid var(--vp-c-divider); border-radius:4px; }
.flow-cancel .axis,.flow-cancel .hint { font-size:.82rem; color:var(--vp-c-text-2); margin:0; }
.axis span { flex:1; }
.axis span:nth-child(2) { text-align:center; }
.axis span:last-child { text-align:right; }
.term { --color:var(--ink); margin:.5rem 0 .8rem; }
.solver { --color:var(--rust); }
.total { --color:var(--sum); border-top:1px solid var(--vp-c-divider); padding-top:.65rem; }
.caption b { color:var(--color); }
b { font:600 .94rem/1.7 var(--vp-font-family-mono); }
.track { position:relative; height:14px; margin-top:3px; background:var(--vp-c-bg); }
.track::before { content:""; position:absolute; left:50%; top:-3px; bottom:-3px; border-left:1px solid var(--vp-c-text-2); }
.track i { position:absolute; top:2px; bottom:2px; background:var(--color); min-width:1px; }
.reading { margin:1.2rem 0 .6rem; }
.reading strong { display:block; margin-bottom:.45rem; }
@media(max-width:580px) {
  .flow-cancel { padding:.8rem; font-size:.84rem; }
  .flow-cancel .hint { margin-inline-end:3rem; }
  b { font-size:.84rem; }
}
</style>
