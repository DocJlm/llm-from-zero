<script setup>
import { computed, ref } from 'vue'

const tokens = Array.from('取件时请出示蓝舟两字')
const stride = ref(7)
const width = 7
const answerStart = 6
const answerStop = 8
const windows = computed(() => {
  const rows = []
  for (let start = 0; start < tokens.length; start += stride.value) {
    const stop = Math.min(start + width, tokens.length)
    rows.push({ start, stop, tokens: tokens.slice(start, stop), whole: start <= answerStart && answerStop <= stop })
  }
  return rows
})
const matches = computed(() => windows.value.filter(row => row.whole).length)
</script>

<template>
  <section class="answer-windows" aria-label="移动取件码的阅读窗口">
    <p>原文：取件时请出示<strong>蓝舟</strong>两字</p>
    <label>相邻窗口的起点间隔
      <input v-model.number="stride" type="range" min="1" max="7" step="1" />
      <output>{{ stride }} 格</output>
    </label>
    <ul>
      <li v-for="row in windows" :key="row.start">
        <code>[{{ row.start }}, {{ row.stop }})</code>
        <span class="strip"><span v-for="(token, i) in row.tokens" :key="i"
          :class="{ target: row.start+i >= answerStart && row.start+i < answerStop }">{{ token }}</span></span>
        <strong v-if="row.whole" class="whole">整段可见</strong>
      </li>
    </ul>
    <p aria-live="polite">共 {{ windows.length }} 扇窗，其中 {{ matches }} 扇同时看见“蓝”和“舟”。</p>
  </section>
</template>

<style scoped>
.answer-windows { margin: 1.25rem 0; padding: .85rem 1rem; border: 1px solid var(--vp-c-divider); border-radius: .6rem; }
.answer-windows p { margin: .35rem 0; }
label, li { display: flex; align-items: center; flex-wrap: wrap; gap: .45rem; }
label { margin: .85rem 0; }
input { width: 8rem; max-width: 100%; accent-color: var(--vp-c-brand-1); }
ul { padding: 0; margin: .7rem 0; list-style: none; }
li { margin: .35rem 0; }
.strip { display: inline-flex; flex-wrap: wrap; gap: .1em; }
.strip span { padding: .05em .16em; background: var(--vp-c-bg-soft); }
.strip .target { font-weight: 700; text-decoration: underline; color: var(--vp-c-brand-1); }
.whole { font-size: .85em; }
</style>
