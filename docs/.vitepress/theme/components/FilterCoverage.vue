<script setup>
import { computed, ref } from 'vue'
import { filterCoverage } from '../utils/filter-coverage.mjs'
const n = ref(2)
const row = computed(() => filterCoverage(n.value))
const labels = [['只留正数','noZero'], ['排序去重','increasing']]
</script>

<template>
  <section class="study filter-coverage" aria-label="按列表长度看错误实现会漏过多少输入">
    <strong>只看长度为几的输入？</strong>
    <div class="lengths" role="group" aria-label="输入长度">
      <button type="button" v-for="size in 9" :key="size" :aria-pressed="n===size-1" @click="n=size-1">{{ size-1 }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="kv">合法输入总数 <b>{{ row.legal }}</b></div>
      <div v-for="[label,key] in labels" :key="label" class="result">
        <strong>{{ label }}</strong>
        <div class="track" aria-hidden="true"><span :style="{width:100*row[key]/row.legal+'%'}"></span></div>
        <div class="kv">结果碰巧正确 <b>{{ row[key] }}</b></div>
        <div class="kv">暴露错误 <b>{{ row.legal-row[key] }}</b></div>
      </div>
      <div class="quiet">色条表示碰巧正确的比例。{{ n===0?'空列表只有一种，两个错误实现都能通过。':n===1?'只有一个元素时，无法暴露排序或去重问题。':'只统计选定长度，未合并更短的输入。' }}</div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.lengths { display:grid; gap:.25em; grid-template-columns:repeat(9,minmax(0,1fr)); margin:.5em 0 .9em; }
.study button { padding:.3em 0; min-height:44px; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.track { margin:.45em 0; height:.65em; background:var(--vp-c-divider); }
.track span { display:block; height:100%; background:var(--mark); }
.result+.result .track span { background:var(--alt); }
.quiet { margin-top:.6em; }
@container(max-width:27em){.lengths { grid-template-columns:repeat(3,minmax(0,1fr)); }}
</style>
