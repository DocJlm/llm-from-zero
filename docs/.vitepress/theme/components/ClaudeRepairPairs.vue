<script setup>
import { computed, ref } from 'vue'
import data from '../../../../labs/165-repair-submissions/verified-counts.json'

const names = ['3.5 更新版', '3.7 Sonnet', 'Opus 4', 'Sonnet 4']
const short = ['3.5', '3.7', 'Opus 4', 'Sonnet 4']
const pairs = [[2, 3], [1, 3], [0, 1], [0, 2], [0, 3], [1, 2]]
const options = [
  ['all', '全部 500 题'],
  ['omit', '去掉 11 题'],
  ['fail', '11 题都算失败'],
  ['long', '只看 45 道长题']
]
const chosen = ref(0)
const scope = ref('all')
const result = computed(() => {
  const [a, b] = pairs[chosen.value]
  const bins = { '11': 0, '10': 0, '01': 0, '00': 0 }
  for (const [group, counts] of Object.entries(data.groups)) {
    if (scope.value === 'long' && group !== 'long') continue
    if (scope.value === 'omit' && group === 'excluded') continue
    for (const [bits, n] of Object.entries(counts)) {
      const forceZero = scope.value === 'fail' && group === 'excluded'
      bins[forceZero ? '00' : bits[a] + bits[b]] += n
    }
  }
  const both = bins['11'], left = bins['10'], right = bins['01'], neither = bins['00']
  const n = both + left + right + neither
  return {
    a: names[a], b: names[b], n, left, right,
    totals: [both + left, both + right],
    buckets: [
      ['双方解决', both], ['仅甲解决', left], ['仅乙解决', right], ['双方未解决', neither]
    ]
  }
})
</script>

<template>
  <section class="repair-pairs" aria-label="配对核算 Claude 的公开提交">
    <div class="picker">
      <label>甲与乙
        <select v-model.number="chosen">
          <option v-for="([a,b], i) in pairs" :key="i" :value="i">{{ short[a] }} 与 {{ short[b] }}</option>
        </select>
      </label>
      <label>题目范围
        <select v-model="scope">
          <option v-for="[key, text] in options" :key="key" :value="key">{{ text }}</option>
        </select>
      </label>
    </div>
    <div aria-live="polite" aria-atomic="true">
      <div class="scores">
        <div v-for="(name, i) in [result.a, result.b]" :key="i" class="score">
          <strong>{{ i ? '乙' : '甲' }} · {{ name }}</strong>
          <span>{{ result.totals[i] }} / {{ result.n }}</span>
          <b>{{ (100 * result.totals[i] / result.n).toFixed(1) }}%</b>
        </div>
      </div>
      <div class="strip" aria-hidden="true">
        <span v-for="([key, count], i) in result.buckets" :key="key" :class="'ink-' + i"
          :style="{ width: (100 * count / result.n) + '%' }"></span>
      </div>
      <div class="legend">
        <div v-for="([label, count], i) in result.buckets" :key="label">
          <i aria-hidden="true" :class="'ink-' + i"></i>
          <span>{{ label }}</span>
          <b>{{ count }}</b>
        </div>
      </div>
      <div class="compare">
        <div>甲减乙相差几题？<strong>{{ result.left }} − {{ result.right }} = {{ result.left - result.right }}</strong></div>
        <div>两边有几题不同？<strong>{{ result.left }} + {{ result.right }} = {{ result.left + result.right }}</strong></div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.repair-pairs {
  container-type: inline-size;
  font-size: var(--ev-doc-font-size, 16px);
  font-variant-numeric: tabular-nums;
  line-height: 1.55;
  margin: 1.4em 0;
  padding: 1em 0;
  border-block: 1px solid var(--vp-c-divider);
}
.picker, .scores, .legend, .compare { display: grid; gap: .75em 1.25em; grid-template-columns: 1fr 1fr; }
.picker { grid-template-columns: 1.35fr 1fr; }
label { display: grid; min-width: 0; gap: .2em; color: var(--vp-c-text-2); }
select {
  font: inherit; appearance: auto; color: var(--vp-c-text-1); background: var(--vp-c-bg);
  width: 100%; min-width: 0; border-radius: .35em; border: 1px solid var(--vp-c-divider);
  padding: .32em .45em;
}
select:focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: .12em; }
.scores { margin: 1.1em 0 .65em; }
.score { display: grid; grid-template-columns: 1fr auto; align-items: baseline; column-gap: .4em; }
.score strong { grid-column: 1/-1; }
.score b { font-size: 1.2em; }
.strip { display: flex; border-radius: .2em; overflow: hidden; height: 1.1em; }
.ink-0 { background: var(--vp-c-brand-1); }
.ink-1 { background: #d4822a; }
.ink-2 { background: repeating-linear-gradient(120deg, #8661c1 0 4px, #c5a8ee 4px 6px); }
.ink-3 { background: var(--vp-c-default-2); }
.legend { margin: .85em 0 1em; gap: .3em 1.25em; }
.legend div { display: grid; align-items: center; grid-template-columns: .8em 1fr auto; gap: .45em; }
.legend i { height: .8em; border-radius: .1em; }
.compare { background: var(--vp-c-bg-soft); padding: .65em .8em; }
.compare strong { display: block; }
@container (max-width: 31em) {
  .picker, .compare { grid-template-columns: 1fr; }
  .score { grid-template-columns: 1fr; }
  .compare div { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0 .5em; }
}
@container (max-width: 23em) {
  .legend { grid-template-columns: 1fr; }
  .scores { column-gap: .55em; }
  .score strong { font-size: .9em; }
  select { font-size: .92em; }
}
</style>
