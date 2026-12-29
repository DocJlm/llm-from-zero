<script setup>
import { computed, ref } from 'vue'
import { records, lengths, overlapWithQuestion } from '../utils/reference-overlap.mjs'
const width = ref(8)
const key = ref('r16')
const row = computed(() => overlapWithQuestion(width.value,key.value))
</script>

<template>
  <section class="study reference-overlap" aria-label="改变参照片段长度">
    <strong>连续比较几个码点？</strong>
    <div class="lengths" role="group" aria-label="片段长度">
      <button v-for="n in lengths" type="button" :key="n" :aria-pressed="width===n" @click="width=n">{{ n }}</button>
    </div>
    <strong>对照哪一条原文？</strong>
    <div class="samples" role="group" aria-label="候选记录">
      <button v-for="(_,id) in records" type="button" :key="id" :aria-pressed="key===id" @click="key=id">{{ id }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="original">{{ records[key] }}</div>
      <div class="result">
        <div class="kv">不同的共同片段 <b>{{ row.grams.length }} 个</b></div>
        <div class="examples">{{ row.grams.slice(0,3).join('、') || '没有相同片段' }}</div>
        <div v-if="row.grams.length>3" class="quiet">这里只列出前三个。</div>
        <div class="kv">人工标作同题 <b>{{ row.related?'是':'否' }}</b></div>
      </div>
      <div class="kv">17 份中命中 <b>{{ row.hits.length }} 份</b></div>
      <div class="hits">{{ row.hits.join('、') }}</div>
    </div>
    <div class="quiet">原报告用 8 个码点。其余长度是对照。这里列出在这四种长度下至少命中过一次的五份材料。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.lengths,.samples { display:grid; gap:.28em; margin:.4em 0 .8em; }
.lengths { grid-template-columns:repeat(4,minmax(0,1fr)); }
.samples { grid-template-columns:repeat(5,minmax(0,1fr)); }
.study button { padding:.3em .03em; min-height:44px; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.original,.hits,.examples { overflow-wrap:anywhere; }
.examples { color:var(--mark); margin:.3em 0; }
.quiet { margin-top:.5em; }
@container(max-width:15em){.samples { grid-template-columns:repeat(3,minmax(0,1fr)); }}
</style>
