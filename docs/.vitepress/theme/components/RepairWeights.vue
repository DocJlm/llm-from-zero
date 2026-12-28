<script setup>
import { computed, ref } from 'vue'
import rows from '../data/repair-weights.json'
import { repairRates } from '../utils/evaluation-units.mjs'

const omit = ref('')
const result = computed(() => repairRates(rows, omit.value))
const all = repairRates(rows)
const sizes = all.repositories
const removed = computed(() => sizes.find(r => r.repo === omit.value))
const percent = x => (100 * x).toFixed(3) + '%'
const views = [{ key:'issue', title:'每道题等权' }, { key:'repo', title:'每个仓库等权' }]
const labels = { big:'大版', small:'小版' }
function lead(key) {
  const delta = (result.value.big[key] - result.value.small[key]) * 100
  return delta === 0 ? '两版相同' : (delta > 0 ? '大版' : '小版') + '领先 ' + Math.abs(delta).toFixed(3) + ' 个百分点'
}
</script>

<template>
  <section class="repair-weights" aria-label="十二月两份提交的抽题方法">
    <label>暂时去掉哪个仓库
      <select v-model="omit">
        <option value="">都保留</option>
        <option v-for="r in sizes" :key="r.repo" :value="r.repo">{{ r.repo }} · {{ r.n }} 题</option>
      </select>
    </label>
    <div class="shortcuts">
      <button type="button" @click="omit='mwaskom/seaborn'">去掉 seaborn</button>
      <button type="button" @click="omit=''">恢复全部</button>
    </div>
    <p v-if="removed" class="omitted">暂不计入 {{ removed.repo }} 的 {{ removed.n }} 题，其中大版修好 {{ removed.big }} 题，小版修好 {{ removed.small }} 题。</p>
    <div aria-live="polite" aria-atomic="true">
      <p class="totals">本次统计 {{ result.repositories.length }} 个仓库、{{ result.n }} 道题。大版修好 {{ result.big.solved }} 题，小版修好 {{ result.small.solved }} 题。</p>
      <div class="pair">
        <div v-for="view in views" :key="view.key" class="metric">
          <strong>{{ view.title }}</strong>
          <dl><div v-for="(name,m) in labels" :key="m">
            <dt>{{ name }}</dt><dd>{{ percent(result[m][view.key]) }}</dd>
          </div></dl>
          <span>{{ lead(view.key) }}</span>
        </div>
      </div>
    </div>
    <details>
      <summary>逐个仓库核对修好的题数</summary>
      <ul>
        <li v-for="r in result.repositories" :key="r.repo">
          <strong>{{ r.repo }}</strong>
          <span>大版 {{ r.big }} / {{ r.n }}</span>
          <span>小版 {{ r.small }} / {{ r.n }}</span>
        </li>
      </ul>
    </details>
  </section>
</template>

<style scoped>
.repair-weights { margin:1.2em 0; padding:clamp(.7rem,2vw,1.1rem); border:1px solid var(--vp-c-divider); border-radius:.65rem; font-variant-numeric:tabular-nums; overflow-wrap:anywhere; }
.repair-weights label { display:grid; gap:.35rem; font-weight:600; }
.repair-weights :is(select,button) { min-height:44px; border:1px solid var(--vp-c-divider); color:var(--vp-c-text-1); background:var(--vp-c-bg); padding:.28em .58em; border-radius:.42rem; font:inherit; }
.repair-weights select { min-width:0; width:100%; appearance:auto; text-overflow:ellipsis; }
.repair-weights :focus-visible { outline:2px solid var(--vp-c-brand-1); outline-offset:2px; }
.shortcuts { display:flex; flex-wrap:wrap; gap:.5rem; margin:.65rem 0; }
.shortcuts button:hover { background:var(--vp-c-brand-soft); }
.pair { display:grid; gap:.7rem; grid-template-columns:repeat(auto-fit,minmax(min(100%,13rem),1fr)); }
.metric { background:var(--vp-c-bg-soft); border-radius:.45rem; padding:.7rem; }
.metric dl { margin:.55rem 0; }
.metric dl div { display:flex; flex-wrap:wrap; justify-content:space-between; align-items:baseline; column-gap:.3rem; }
.metric dd { margin:0; font-weight:600; }
.metric span { display:block; color:var(--vp-c-brand-1); text-wrap:balance; word-break:keep-all; }
.repair-weights details { margin-top:.85rem; }
.repair-weights summary { min-height:44px; align-content:center; cursor:pointer; }
.repair-weights ul { padding:0; list-style:none; }
.repair-weights li { display:flex; gap:0 .9rem; flex-wrap:wrap; border-top:1px solid var(--vp-c-divider); padding:.45rem 0; }
.repair-weights li strong { flex:1 1 13rem; min-width:0; }
.repair-weights li span { white-space:nowrap; }
</style>
