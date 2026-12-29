<script setup>
import { computed, ref } from 'vue'
import { q06Choices, e12Choices, reviewSheet } from '../utils/paper-review.mjs'
const q = ref(0)
const e = ref(0)
const sheet = computed(() => reviewSheet(q.value,e.value))
</script>

<template>
  <section class="study paper-review" aria-label="按两种交付状态练习改判">
    <strong>Q06 · 正常结束</strong>
    <div class="options complete" role="group" aria-label="Q06 的质量判断">
      <button v-for="(label,i) in q06Choices" :key="i" type="button" :aria-pressed="q===i" @click="q=i">{{ label }}</button>
    </div>
    <strong>E12 · 限长中断</strong>
    <div class="options partial" role="group" aria-label="E12 的质量判断">
      <button v-for="(label,i) in e12Choices" :key="i" type="button" :aria-pressed="e===i" @click="e=i">{{ label }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="kv">完整交付 <b>11 / 12</b></div>
      <div class="kv">待判题号 <b>{{ sheet.open.join('、') || '无' }}</b></div>
      <div class="kv">已评中的通过数 <b>{{ sheet.low }} / {{ sheet.graded }}</b></div>
      <div class="kv">已确认有效 <b>{{ sheet.accepted.join('、') }}</b></div>
      <div class="result">
        <div class="kv">有效交付率 <b>{{ sheet.delivery }}</b></div>
        <div>{{ sheet.why }}</div>
      </div>
    </div>
    <div class="quiet">切换选项只在本页试算。题目和原始答卷不变。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.options { display:grid; gap:.45em; margin:.35em 0 .8em; }
.complete { grid-template-columns:1fr 1fr .9fr; }
.partial { grid-template-columns:1fr 1fr; }
.study button { padding:.35em .12em; min-height:44px; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.kv b { overflow-wrap:anywhere; }
.result .kv { color:var(--mark); margin-bottom:.32em; }
.quiet { margin-top:.64em; }
@container(max-width:15em){.complete { grid-template-columns:1fr; }}
@container(max-width:11em){.partial { grid-template-columns:1fr; }}
</style>
