<script setup>
import { computed, ref } from 'vue'
import units from '../data/answer-units.json'

const names = ['甲', '乙', '丙', '丁']
const concentrated = ['1111', '1111', '0000', '0000']
const spread = ['1100', '0110', '0011', '1001']

function makeRows(pattern) {
  return pattern.map(row => Array.from(row, bit => bit === '1'))
}

const rows = ref(makeRows(concentrated))
const counts = computed(() => rows.value.map(row => row.filter(Boolean).length))
const ballots = computed(() => counts.value.reduce((a, b) => a + b, 0))
const any = computed(() => counts.value.filter(n => n > 0).length)
const every = computed(() => counts.value.filter(n => n === 4).length)
const options = computed(() => units.votes.masks[ballots.value])
const matching = computed(() => options.value.joint.find(([a,b]) => a===any.value && b===every.value)[2])
const total = computed(() => options.value.joint.reduce((sum,row) => sum+row[2],0))
const interval = ([low,high]) => low===high ? String(low) : low+' 到 '+high
</script>

<template>
  <section class="attempt-sheet" aria-label="四题四答计分">
    <div class="attempt-controls">
      <button type="button" @click="rows = makeRows(concentrated)">正确集中在两题</button>
      <button type="button" @click="rows = makeRows(spread)">每题各对两次</button>
    </div>
    <p>勾选表示答对。换一种分布，或点一个格子改判，再看下面的分数。</p>
    <table aria-label="四道题的十六份答卷">
      <thead><tr><th scope="col">题目</th><th v-for="n in 4" :key="n" scope="col">第 {{ n }} 次</th></tr></thead>
      <tbody>
        <tr v-for="(row, i) in rows" :key="names[i]">
          <th scope="row">{{ names[i] }}</th>
          <td v-for="(_, j) in row" :key="j">
            <label><input v-model="rows[i][j]" type="checkbox" :aria-label="names[i] + '题第' + (j + 1) + '次答对'"></label>
          </td>
        </tr>
      </tbody>
    </table>
    <dl aria-live="polite" aria-atomic="true">
      <div><dt>答对的答卷</dt><dd>{{ ballots }} / 16</dd></div>
      <div><dt>至少一次答对的题</dt><dd>{{ any }} / 4</dd></div>
      <div><dt>四次全对的题</dt><dd>{{ every }} / 4</dd></div>
    </dl>
    <div class="bounds" aria-live="polite" aria-atomic="true">
      <b>只保留答对 {{ballots}} 次这个条件</b>
      <div>至少对过一次的可以有 {{interval(options.covered)}} 题，四次全对的可以有 {{interval(options.perfect)}} 题。</div>
      <div>共有 <strong>{{ total }}</strong> 种填法，其中 <strong>{{ matching }}</strong> 种与眼前这张表的两项题数都相同。</div>
    </div>
  </section>
</template>

<style scoped>
.attempt-sheet { margin: 1.5rem 0; padding: 1rem; border: 1px solid var(--vp-c-divider); border-radius: .5rem; }
.attempt-controls { display: flex; flex-wrap: wrap; gap: .5rem; }
.attempt-controls button { border: 1px solid var(--vp-c-divider); border-radius: .3rem; padding: .35em .7em; color: var(--vp-c-brand-1); background: var(--vp-c-bg-soft); }
.attempt-sheet p { margin: .8rem 0; }
.attempt-sheet table { display: table; width: 100%; margin: .5rem 0; table-layout: fixed; }
.attempt-sheet :is(td, th) { min-width: 0; padding: .2rem; text-align: center; font-size: .9em; }
.attempt-sheet label { display: grid; min-height: 2.4rem; place-items: center; cursor: pointer; }
.attempt-sheet input { appearance: auto; width: 1.05rem; height: 1.05rem; accent-color: var(--vp-c-brand-1); }
.attempt-sheet :is(button, input):focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
.attempt-sheet dl { display: flex; flex-wrap: wrap; gap: .6rem 1.6rem; margin: .9rem 0 0; }
.attempt-sheet dt { color: var(--vp-c-text-2); font-size: .9em; }
.attempt-sheet dd { margin: 0; font-weight: 650; font-variant-numeric: tabular-nums; }
.bounds { margin-top:1em; border-top:1px solid var(--vp-c-divider); padding-top:.8em; font-variant-numeric:tabular-nums; }
.bounds strong { color:var(--vp-c-brand-1); }
.bounds div { margin-top:.3em; }
</style>
