<script setup>
import { computed, ref } from 'vue'
import { allocate, clubs, schedules } from '../utils/edge-budget.mjs'

const mode = ref('source')
const budget = ref(4)
const result = computed(() => allocate(mode.value, budget.value))
function reset() {
  mode.value = 'source'
  budget.value = 4
}
</script>

<template>
  <section class="study edges" aria-label="三个社团的推荐名额">
    <div class="tools">
      <strong>最多留几条</strong>
      <div class="limit" role="group" aria-label="箭头上限">
        <button type="button" :disabled="budget === 1" aria-label="减少一条" @click="budget--">−</button>
        <b>{{ budget }}</b>
        <button type="button" :disabled="budget === 6" aria-label="增加一条" @click="budget++">+</button>
      </div>
      <button type="button" class="reset" @click="reset">还原</button>
    </div>
    <div class="options" role="group" aria-label="分配方式">
      <button type="button" v-for="(plan, key) in schedules" :key="key"
        :aria-pressed="mode === key" @click="mode = key">{{ plan.name }}</button>
    </div>
    <div class="explain">
      <template v-if="mode === 'source'">先列完 A 发出的箭头，再列 B，最后列 C。</template>
      <template v-else-if="mode === 'rounds'">按 A、B、C 的顺序轮流发一条，再来一轮。</template>
      <template v-else>两个方向一起留。只剩一个名额就空着。</template>
    </div>
    <div class="strip" role="list" aria-label="从左到右按序取箭头">
      <div v-for="({ edge, active }, index) in result.slots" :key="edge" role="listitem"
        :class="{ active }" :aria-label="(index + 1) + '，' + edge[0] + ' 到 ' + edge[1] + (active ? '，留下' : '，舍去')">
        <small aria-hidden="true">{{ index + 1 }}</small>
        <span aria-hidden="true">{{ edge[0] }} → {{ edge[1] }}</span>
        <b aria-hidden="true">{{ active ? '✓' : '×' }}</b>
      </div>
    </div>
    <div class="quiet">✓ 留下　× 舍去</div>
    <div class="answers">
      <div v-for="(row, index) in result.destinations" :key="clubs[index]" :class="{ empty: !row.length }">
        <span>从 {{ clubs[index] }} 出发</span>
        <strong>{{ row.length ? row.join('、') : '查不到' }}</strong>
      </div>
    </div>
    <div class="result" role="status" aria-atomic="true">
      用了 <b>{{ result.used }}</b> 条，<b>{{ result.covered }}</b> 个社团能查到推荐。
      其中有 <b>{{ result.twoWay }}</b> 对能往返，另有 <b>{{ result.oneWay }}</b> 条单向箭头。
      <span v-if="result.used !== budget">还空着 1 个名额。</span>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.edges { --ink:#106454; --wash:#e1f2ec; --slot:var(--vp-c-bg-soft); }
.dark .edges { --ink:#98ebce; --wash:#183c36; }
.edges button { min-height:44px; }
.limit, .options { display:flex; align-items:center; gap:.38em; }
.limit { font-variant-numeric:tabular-nums; }
.limit b { min-width:1.1em; text-align:center; font-size:1.1em; }
.limit button { min-width:44px; padding:.25em; font-size:1.15em; }
.limit button:disabled { opacity:.42; cursor:default; }
.edges .reset { margin-left:auto; color:var(--ink); }
.options { margin-top:.8em; flex-wrap:wrap; }
.options button { flex:auto; }
.options button[aria-pressed=true] { background:var(--ink); border-color:var(--ink); color:var(--vp-c-bg); }
.explain { margin:.8em 0 .55em; }
.strip, .answers { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:.42em; }
.strip > div { display:flex; align-items:center; justify-content:space-between; gap:.2em;
  padding:.43em .6em; border:1px dashed var(--vp-c-divider); border-radius:.4em;
  background:var(--slot); color:var(--vp-c-text-2); font-variant-numeric:tabular-nums; }
.strip span { white-space:nowrap; font-weight:600; }
.strip .active { border:1px solid var(--ink); background:var(--wash); color:var(--ink); }
.quiet { margin:.32em 0 .75em; }
.answers > div { display:flex; align-items:center; flex-wrap:wrap; gap:.28em;
  justify-content:space-between; padding:.5em .15em; border-block-start:2px solid var(--vp-c-divider); }
.answers strong, .result b { color:var(--ink); }
.answers .empty { border-color:var(--alt); }
.empty strong, .result span { color:var(--alt); }
@container (max-width:28em) {
  .strip { grid-template-columns:repeat(2,minmax(0,1fr)); }
  .answers { grid-template-columns:1fr; gap:0; }
  .strip > div { padding-inline:.42em; }
}
@container (max-width:15em) {
  .tools strong { flex-basis:100%; }
  .options button { flex-basis:100%; }
  .strip { font-size:.87em; }
  .strip > div { gap:.08em; padding-inline:.26em; }
}
</style>
