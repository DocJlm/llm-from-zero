<script setup>
import { computed, ref } from 'vue'
import { traceStep, names } from '../utils/request-trace.mjs'

const mode = ref('base')
const step = ref(4)
const row = computed(() => traceStep(mode.value,step.value))
function change(key) {
  step.value = Math.min(step.value,traceStep(key,1).count)
  mode.value = key
}
const rounded = (x,n=4) => String(Number(x.toFixed(n)))
</script>

<template>
  <section class="study request-trace" aria-label="逐步回放 Lab23 的四条记录">
    <strong>已保存的记录</strong>
    <div class="modes" role="group" aria-label="选择记录">
      <button v-for="(name,key) in names" :key="key" type="button"
              :aria-pressed="mode===key" @click="change(key)">{{ name }}</button>
    </div>
    <div class="kv"><strong>第 {{ step }} 次选择</strong><span class="quiet">报告 step = {{ step-1 }}</span></div>
    <div class="positions" role="group" aria-label="选择第几步">
      <button v-for="n in row.count" :key="n" type="button" :aria-pressed="n===step"
              :aria-label="'第 '+n+' 次选择'" @click="step=n">{{ n }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="quiet">选择前的前缀</div>
      <div class="prefix"><span v-for="(token,i) in row.prefix" :key="i">{{ token }}</span></div>
      <div class="math">
        <div class="kv">选中 <b>{{ row.selected }} · {{ row.token }}</b></div>
        <div class="kv">原始概率 <b>{{ rounded(row.raw*100,2) }}%</b></div>
        <template v-if="row.interval">
          <div class="kv">抽签数 <b>{{ rounded(row.draw,6) }}</b></div>
          <div class="kv">选中项的区间 <b>[{{ rounded(row.interval[0]) }}, {{ rounded(row.interval[1]) }})</b></div>
        </template>
        <div v-else class="kv">选择依据 <b>原始分数最高</b></div>
      </div>
      <div class="result">
        <div class="kv">已新增 ID <b>{{ row.picked.join(' · ') }}</b></div>
        <div class="kv">显示的回答 <b>{{ row.visible }}</b></div>
        <div class="kv">接下来 <b>{{ row.status }}</b></div>
      </div>
    </div>
    <div class="quiet">概率、抽签数与区间端点按显示精度取近似值。区间含左端，不含右端。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.modes,.positions { display:grid; gap:.4em; margin:.4em 0 .85em; }
.modes { grid-template-columns:repeat(4,minmax(0,1fr)); }
.positions { grid-template-columns:repeat(12,minmax(0,1fr)); }
.study button { min-height:44px; padding:.3em .05em; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.prefix { display:flex; flex-wrap:wrap; gap:.3em; margin:.35em 0 .7em; }
.prefix span { padding:.05em .45em; background:var(--tint); border-radius:.2em; }
.math { border-left:3px solid var(--mark); padding-left:.7em; }
.math b,.result .kv:last-child b { color:var(--mark); }
.result { margin-bottom:.55em; }
.result b { overflow-wrap:anywhere; }
@container(max-width:35em) {
  .modes { grid-template-columns:repeat(2,minmax(0,1fr)); }
  .positions { grid-template-columns:repeat(6,minmax(0,1fr)); }
}
@container(max-width:17em) { .positions { grid-template-columns:repeat(4,minmax(0,1fr)); } }
</style>
