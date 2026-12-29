<script setup>
import { computed, ref } from 'vue'
import { benchmarkGroup, groups } from '../utils/benchmark-rounds.mjs'
const index = ref(4)
const field = ref('first')
const row = computed(() => benchmarkGroup(index.value,field.value))
</script>

<template>
  <section class="study benchmark-rounds" aria-label="从六题的记录重算分位数和有效吞吐">
    <strong>看哪几轮？</strong>
    <div class="groups" role="group" aria-label="选单轮或同一条件下的两轮">
      <button v-for="(item,i) in groups" :key="item" type="button" :aria-pressed="i===index" @click="index=i">{{ item }}</button>
    </div>
    <strong>客户端等到哪一步？</strong>
    <div class="fields" role="group" aria-label="计时终点">
      <button type="button" :aria-pressed="field==='first'" @click="field='first'">首段内容</button>
      <button type="button" :aria-pressed="field==='elapsed'" @click="field='elapsed'">请求结束</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="kv">计时样本 <b>{{ row.n }} 条</b></div>
      <div class="kv">中位数 <b>{{ row.p50.toFixed(3) }} 秒</b></div>
      <div class="result">
        <div>p95 排在第 {{ row.position.toFixed(2) }} 位</div>
        <div class="bounds">第 {{ row.n-1 }} 位 {{ row.left.toFixed(3) }} 秒</div>
        <div class="bounds">第 {{ row.n }} 位 {{ row.right.toFixed(3) }} 秒</div>
        <div class="kv">插值结果 <b>{{ row.p95.toFixed(3) }} 秒</b></div>
      </div>
      <div class="kv">合计轮时长 <b>{{ row.seconds.toFixed(3) }} 秒</b></div>
      <div class="kv">有效答案 <b>{{ row.passed }} / {{ row.n }}</b></div>
      <div class="kv">每秒有效答案 <b>{{ row.rate.toFixed(3) }} 个</b></div>
    </div>
    <div class="quiet">A 取第 1、4 轮，B 取第 2、3 轮。切换计时终点时，整轮用时和原评分不变。按原数计算，秒数显示三位小数。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.groups,.fields { display:grid; gap:.36em; margin:.4em 0 .8em; }
.groups { grid-template-columns:repeat(4,minmax(0,1fr)); }
.groups button:nth-last-child(-n+2) { grid-column:span 2; }
.fields { grid-template-columns:1fr 1fr; }
.study button { min-height:44px; padding:.3em .08em; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.result b { color:var(--mark); }
.bounds { font-size:.93em; color:var(--vp-c-text-2); }
.quiet { margin-top:.65em; }
@container(max-width:15em){
  .groups { grid-template-columns:1fr 1fr; }
  .groups button:nth-last-child(-n+2) { grid-column:auto; }
}
@container(max-width:12em){.fields { grid-template-columns:1fr; }}
</style>
