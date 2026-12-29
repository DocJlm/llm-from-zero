<script setup>
import { computed, ref } from 'vue'
import { claims, evidenceCoverage } from '../utils/evidence-coverage.mjs'
const checked = ref([true,true,true,true,true,false])
const row = computed(()=>evidenceCoverage(checked.value))
</script>

<template>
  <section class="study evidence-coverage" aria-label="六条手写主张的核查进度">
    <strong>勾出已经核完的主张</strong>
    <div class="quiet">内容判断沿用 C01 和题目规定的计算规则。</div>
    <div class="checklist">
      <label v-for="([claim,state],i) in claims" :key="claim">
        <input type="checkbox" v-model="checked[i]">
        <span>C{{ i+1 }} · {{ claim }}</span>
        <b>{{ checked[i]?state:'待核' }}</b>
      </label>
    </div>
    <div class="options">
      <button type="button" @click="checked=claims.map(()=>false)">清空勾选</button>
      <button type="button" @click="checked=claims.map(()=>true)">全部核完</button>
    </div>
    <div class="result" role="status" aria-atomic="true">
      <div class="kv">待核 <b>{{ row.pending }} 条</b></div>
      <div class="kv">已核但依据不足 <b>{{ row.insufficient }} 条</b></div>
      <div class="kv">已判子集支持比例 <b>{{ row.support }}</b></div>
      <div class="kv">检查覆盖率 <b>{{ row.coverage }}</b></div>
      <div class="kv">{{ row.pending?'最终比例的范围':'最终支持比例' }} <b>{{ row.range }}</b></div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.quiet { margin:.3em 0 .8em; }
label { display:grid; grid-template-columns:1.3em 1fr auto; align-items:center; gap:.2em; min-height:46px; border-bottom:1px solid var(--vp-c-divider); cursor:pointer; }
label b { font-size:.92em; color:var(--vp-c-text-2); }
input { cursor:pointer; accent-color:var(--mark); width:1.1em; height:1.1em; }
input:checked~b,.result .kv:last-child { color:var(--mark); }
input:focus-visible { outline:2px solid var(--mark); outline-offset:3px; }
.options { display:grid; grid-template-columns:1fr 1fr; gap:.35em; margin:.7em 0; }
.study button { min-height:44px; padding:.25em .06em; }
@container(max-width:23em){
  label { grid-template-columns:1.3em 1fr; gap:0 .18em; padding:.33em 0; }
  label b { grid-column:2; }
}
</style>
