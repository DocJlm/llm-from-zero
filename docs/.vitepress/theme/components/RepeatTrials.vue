<script setup>
import { computed, ref } from 'vue'
import { distribution, lastMove } from '../utils/repeat-trials.mjs'

const step = ref(0)
const state = computed(() => distribution(step.value))
const presets = [[0, '从头开始'], [55, '移动 55 次'], [lastMove, '最集中']]
</script>

<template>
  <section class="trial-lab" aria-label="移动正确结果，比较两种标准误">
    <div class="head">
      <div><b>每道题答对几次？</b><span>构造练习 · 70 题，每题 10 次</span></div>
      <div class="score">{{ state.total }} / 700<span>正确率 {{ state.percent }}%</span></div>
    </div>

    <div class="caption">柱顶是题数</div>
    <div class="histogram" role="img" :aria-label="state.description">
      <div v-for="(amount, k) in state.bins" :key="k" class="bin">
        <div class="bar" :style="{ height: (100 * amount / 70) + '%' }">
          <b v-if="amount">{{ amount }}</b>
        </div>
        <span>{{ k }}</span>
      </div>
    </div>
    <div class="axis">每题答对次数</div>
    <div class="summary">{{ state.description }}。</div>

    <div class="control">
      <label>
        <span>移动正确结果 <b>{{ step }} 次</b></span>
        <input v-model.number="step" type="range" min="0" :max="lastMove" step="1"
          aria-label="移动正确结果的次数" :aria-valuetext="step + ' 次，共 110 次'" />
      </label>
      <div class="actions">
        <button v-for="[n, name] in presets" :key="n" type="button"
          :aria-pressed="step === n" @click="step = n">{{ name }}</button>
      </div>
    </div>

    <div class="results" role="status" aria-atomic="true">
      <span class="sr-only">已移动 {{ step }} 次。{{ state.description }}。</span>
      <div><span>按题估计</span><strong>{{ state.task }}</strong></div>
      <div><span>按次独立估计</span><strong>{{ state.attempt }}</strong></div>
      <small>标准误，单位为百分点</small>
    </div>
  </section>
</template>

<style scoped>
.trial-lab {
  --ink: var(--vp-c-brand-1);
  --stroke: var(--vp-c-divider);
  margin: 1.3rem 0;
  padding: clamp(12px, 3vw, 24px);
  border: 1px solid var(--stroke);
  border-radius: 1rem;
  line-height: 1.5;
  font-variant-numeric: tabular-nums;
  background: var(--vp-c-bg);
  container-type: inline-size;
}
.head,.actions,.control label span { display: flex; gap: .6rem; align-items: center; flex-wrap: wrap; }
.head,.control label span { justify-content: space-between; }
.head b { font-size: 1.1em; }
.head span { display: block; font-size: .84em; font-weight: 400; color: var(--vp-c-text-2); }
.score { text-align: right; font-weight: 700; color: var(--ink); }
.caption,.axis { font-size: .82em; color: var(--vp-c-text-2); }
.caption { margin-top: 1.1rem; }
.axis { text-align: center; margin-top: 1.7rem; }
.histogram {
  display:grid;
  grid-template-columns:repeat(11,minmax(0,1fr));
  height: 148px;
  margin-top: 18px;
  background: repeating-linear-gradient(to top, transparent 0 36px, var(--stroke) 36px 37px);
  border-bottom: 1px solid var(--vp-c-text-2);
}
.bin { position: relative; min-width: 0; text-align: center; font-size: clamp(13px,3cqi,16px); }
.bin span { position: absolute; left: 0; top: calc(100% + 3px); width: 100%; }
.bar {
  position: absolute;
  bottom: 0;
  width: 72%;
  max-width: 32px;
  left: 50%;
  transform: translateX(-50%);
  background: var(--vp-c-brand-1);
  border-radius: 4px 4px 0 0;
}
.bar b {
  position: absolute;
  bottom: calc(100% + 2px);
  left: 50%;
  transform: translateX(-50%);
  color: var(--ink);
  white-space: nowrap;
}
.summary { margin: 1rem 0; min-height: 3em; font-size: .94em; }
.control { border-top: 1px solid var(--stroke); padding-top: .8rem; }
.control input { display: block; width: 100%; margin: .25rem 0 .55rem; height: 32px; accent-color: var(--ink); }
.control label b { color: var(--ink); white-space: nowrap; }
.actions { gap: .4rem; }
.actions button {
  color: var(--vp-c-text-1);
  font: inherit;
  font-size: .87em;
  min-height: 40px;
  padding: .28em .7em;
  border-radius: .5rem;
  border: 1px solid var(--stroke);
}
.actions button:hover,.actions button[aria-pressed="true"] {
  color: var(--ink); border-color: currentColor; background: var(--vp-c-brand-soft);
}
.trial-lab :focus-visible { outline: 3px solid var(--ink); outline-offset: 3px; }
.results {
  display: grid;
  grid-template-columns: repeat(auto-fit,minmax(min(100%,7.2em),1fr));
  gap: .45rem .7rem;
  padding: .85rem;
  margin-top: 1rem;
  border-radius: .72rem;
  background: var(--vp-c-bg-soft);
}
.results > div { display:grid; justify-items:start; }
.results div span { font-size: .87em; }
.results strong { color: var(--ink); font-size: 1.35em; white-space: nowrap; }
.results div+div strong { color: var(--vp-c-text-1); }
.results small { grid-column: 1/-1; color: var(--vp-c-text-2); font-size: .82em; }
.sr-only { position:absolute; width:1px; height:1px; padding:0; overflow:hidden; clip-path:inset(50%); }
@container (max-width: 22rem) {
  .score { text-align:left; }
  .summary { min-height: 4.5em; }
}
@media (prefers-reduced-motion: no-preference) {
  .bar { transition: height 130ms ease-out; }
}
</style>
