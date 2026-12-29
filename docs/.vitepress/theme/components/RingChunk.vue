<script setup>
import { computed, ref } from 'vue'
import { ringChunk } from '../utils/ring-chunk.mjs'
const chunk = ref(0)
const step = ref(0)
const now = computed(()=>ringChunk(chunk.value)[step.value])
const term = n => n < 0 ? '(' + n + ')' : String(n)
</script>

<template>
  <section class="study ring-chunk" aria-label="追踪一个片段的六轮传递">
    <strong>追踪哪个片段？</strong>
    <div class="chunks" role="group" aria-label="片段编号">
      <button v-for="n in 4" :key="n" type="button" :aria-pressed="chunk===n-1" @click="chunk=n-1">{{ n-1 }}</button>
    </div>
    <div class="rounds" role="group" aria-label="轮次">
      <button v-for="n in 6" :key="n" type="button" :aria-pressed="step===n-1"
              @click="step=n-1">{{ n<=3 ? '归约' : '转发' }} {{ n<=3 ? n : n-3 }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="result">
        <strong>rank {{ now.src }} → rank {{ now.dst }}</strong>
        <div class="sent">送出 {{ now.send }}，收方原有 {{ now.old }}</div>
        <b v-if="now.reduce">{{ now.send }} + {{ term(now.old) }} = {{ now.slots[now.dst].value }}</b>
        <b v-else>已加齐，直接换成 {{ now.send }}</b>
      </div>
      <p class="quiet">本轮结束后，各处片段 {{ chunk }} 的值和已计入的来源</p>
      <div v-for="(r,i) in now.slots" :key="i" class="slot" :class="{ received:i===now.dst }">
        <span>rank {{ i }}</span><b>{{ r.value }}</b><span>来自 {{ r.from.join('、') }}</span>
      </div>
    </div>
    <p class="quiet">只跟踪一份片段。每轮还有三条边在传别的片段。</p>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.chunks,.rounds { display:grid; gap:.45em; margin:.5em 0 1em; }
.chunks { grid-template-columns:repeat(4,minmax(0,1fr)); }
.rounds { grid-template-columns:repeat(6,minmax(0,1fr)); }
.study button { padding:.35em .15em; min-width:0; min-height:44px; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.slot { display:grid; grid-template-columns:4em 3em 1fr; gap:.25em; padding:.4em; border-left:3px solid transparent; }
.received { border-color:var(--mark); background:var(--tint); }
.received b { color:var(--mark); }
@container (max-width:32em) { .rounds { grid-template-columns:repeat(3,minmax(0,1fr)); } }
@container (max-width:18em) {
  .slot { grid-template-columns:4em 1fr; }
  .slot span:last-child { grid-column:1/-1; font-size:.9em; }
}
</style>
