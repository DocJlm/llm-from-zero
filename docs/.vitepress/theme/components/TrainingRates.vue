<script setup>
import { computed, ref } from 'vue'
import samples from '../data/training-rates.json'
import { summarizeRates } from '../utils/training-rates.mjs'

const selected = ref('reference')
const sessions = { reference: '首次计时', replay: '读者包复跑' }
const rates = computed(() => summarizeRates(samples[selected.value]))
const metrics = [
  { key: 'updatesRate', title: '每秒更新次数', unit: '次', limit: 800 },
  { key: 'targetsRate', title: '每秒有效目标数', unit: '个', limit: 12000 }
]
</script>

<template>
  <section class="training-rates" aria-label="Lab67 两次 CPU 运行的普通计时">
    <div class="choose" role="group" aria-label="选择一份计时记录">
      <label v-for="(name, key) in sessions" :key="key" :class="{ chosen: selected === key }">
        <input v-model="selected" type="radio" name="training-rates" :value="key" />
        {{ name }}
      </label>
    </div>
    <div class="run-times">
      <div v-for="row in rates.rows" :key="row.label" class="reading" :class="row.label">
        <b>{{ row.label }}</b>
        <span>10 次更新 · {{ row.targets }} 个目标</span>
        <strong>{{ row.totalMs.toFixed(4) }} ms</strong>
      </div>
    </div>
    <div v-for="metric in metrics" :key="metric.key" class="plot" :data-metric="metric.key">
      <div class="axis">
        <strong>{{ metric.title }}</strong>
        <span>0 至 {{ metric.limit }} {{ metric.unit }}</span>
      </div>
      <div v-for="row in rates.rows" :key="row.label" class="measure" :class="row.label">
        <b>{{ row.label }}</b>
        <div class="track" aria-hidden="true">
          <div class="fill" :style="{ width: (100 * row[metric.key] / metric.limit) + '%' }"></div>
        </div>
        <span>{{ row[metric.key].toFixed(2) }}</span>
      </div>
    </div>
    <div class="verdict" role="status" aria-atomic="true">
      {{ sessions[selected] }}中，T8 每秒更新次数是 T4 的
      <b>{{ rates.updatesRatio.toFixed(3) }}</b> 倍，每秒有效目标数是
      <b>{{ rates.targetsRatio.toFixed(3) }}</b> 倍。
    </div>
    <details>
      <summary>逐次用时（毫秒，按运行顺序）</summary>
      <div v-for="row in rates.rows" :key="row.label" class="samples" :class="row.label">
        <b>{{ row.label }}</b>
        <div><span v-for="(n, i) in row.ns" :key="i">{{ (n / 1e6).toFixed(4) }}</span></div>
      </div>
    </details>
  </section>
</template>

<style scoped>
.training-rates {
  --short: #245aa6;
  --long: #086957;
  --wash: #e8f6f0;
  container-type: inline-size;
  padding: 1em;
  margin: 1.5em 0;
  border-block: 2px solid var(--vp-c-text-1);
  background: var(--vp-c-bg);
  color: var(--vp-c-text-1);
  font-variant-numeric: tabular-nums;
  line-height: 1.5;
}
.dark .training-rates { --short: #9dc6ff; --long: #80debf; --wash: #143831; }
.T4 { --series: var(--short); }
.T8 { --series: var(--long); }
.choose, .run-times { display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap: .5em; }
.choose label {
  display: flex; flex-wrap: wrap; gap: .35em; justify-content: center; align-items: center;
  min-height: 44px; padding: .25em; border: 1px solid var(--vp-c-divider);
  border-radius: .35em; cursor: pointer; font-size: .9em;
}
.choose .chosen { color: var(--long); background: var(--wash); border-color: currentColor; font-weight: 650; }
.choose input { appearance: auto; margin: 0; width: 1em; height: 1em; accent-color: var(--long); cursor: pointer; }
.choose label:focus-within, summary:focus-visible { outline: 3px solid var(--vp-c-brand-1); outline-offset: 2px; }
.run-times { margin-top: 1.2em; }
.reading { display: grid; grid-template-columns: auto 1fr; align-items: baseline; column-gap: .6em; }
.reading b, .measure b, .samples b { color: var(--series); font-family: var(--vp-font-family-mono); }
.reading span, .axis span { color: var(--vp-c-text-2); font-size: .82em; }
.reading strong { grid-column: 1/-1; font-size: 1.24em; }
.plot { margin-top: 1em; padding-top: .72em; border-top: 1px solid var(--vp-c-divider); }
.axis { display: flex; justify-content: space-between; flex-wrap: wrap; gap: .2em; align-items: baseline; }
.measure { display: grid; grid-template-columns: 2em 1fr 5.8em; align-items: center; margin-top: .3em; }
.measure span { text-align: right; font-family: var(--vp-font-family-mono); font-size: .93em; }
.track { height: .82em; background: var(--vp-c-bg-soft); position: relative; }
.fill { height: 100%; background: var(--series); }
.track::after {
  content: ''; position: absolute; inset: 0;
  background: linear-gradient(to right,transparent calc(100% - 1px),var(--vp-c-bg) 0) 0 0 / 25% 100%;
}
.verdict { margin: 1em 0 .6em; border-left: 3px solid var(--long); padding: .65em .85em; background: var(--wash); }
.verdict b { color: var(--long); }
.training-rates details { padding: .2em 0; border: 0; margin: 0; font-size: .9em; }
.training-rates summary { font-weight: 550; padding-block: .55em; min-height: 44px; cursor: pointer; }
.samples { margin: .45em 0; }
.samples div { display: grid; grid-template-columns: repeat(5,1fr); gap: .25em; font-family: var(--vp-font-family-mono); }
@container (max-width: 25em) {
  .samples div { grid-template-columns: repeat(2,1fr); }
  .run-times { grid-template-columns: 1fr; }
  .reading strong { grid-column: 2; font-size: 1.08em; }
}
@container (max-width: 14em) {
  .choose { grid-template-columns: 1fr; }
  .axis span { flex-basis: 100%; }
  .measure { grid-template-columns: 1.7em 1fr 5em; }
  .measure span { font-size: .84em; }
  .verdict { padding: .55em; }
}
</style>
