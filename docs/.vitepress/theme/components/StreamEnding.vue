<script setup>
import { computed, ref } from 'vue'
import { streamEnding } from '../utils/stream-ending.mjs'
const blank = ref(true)
const zero = ref(true)
const row = computed(() => streamEnding(blank.value, zero.value))
</script>

<template>
  <section class="study stream-ending" aria-label="对照流式响应的两处结尾">
    <strong>SSE 最后的空行</strong>
    <div class="choices" role="group" aria-label="事件结尾">
      <button v-for="v in [true,false]" :key="String(v)" type="button" :aria-pressed="blank===v" @click="blank=v">{{ v?'保留空行':'少了空行' }}</button>
    </div>
    <strong>HTTP 最后的零长度块</strong>
    <div class="choices" role="group" aria-label="分块传输结尾">
      <button v-for="v in [true,false]" :key="String(v)" type="button" :aria-pressed="zero===v" @click="zero=v">{{ v?'保留末块':'少了末块' }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="kv">正文长度 <b>{{ row.bytes }} B</b></div>
      <div class="kv">完整事件 <b>{{ row.events }} 个</b></div>
      <div class="kv">读到 [DONE] <b>{{ blank?'是':'否' }}</b></div>
      <div class="kv">停止原因 <b>length</b></div>
      <div class="result">
        <strong>{{ row.status }}</strong>
        <div>{{ row.why }}</div>
      </div>
    </div>
    <div class="quiet">四次都收到了 126 段文字。零长度块属于 HTTP 包装，不计入正文长度。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.choices { display:grid; grid-template-columns:1fr 1fr; gap:.45em; margin:.4em 0 .8em; }
.study button { min-height:44px; padding:.3em .1em; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.result strong { color:var(--mark); overflow-wrap:anywhere; }
.quiet { margin-top:.7em; }
@container(max-width:12em){.choices { grid-template-columns:1fr; }}
</style>
