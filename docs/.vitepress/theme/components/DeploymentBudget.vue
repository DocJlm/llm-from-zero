<script setup>
import { computed, ref } from 'vue'
import { phases, deploymentBudget } from '../utils/deployment-budget.mjs'
const cap = ref(2048)
const phase = ref(1)
const row = computed(()=>deploymentBudget(cap.value,phase.value))
</script>

<template>
  <section class="study deployment-budget" aria-label="从 CPU 日志计算紧凑 KV 载荷">
    <strong>一条序列的上下文容量</strong>
    <div class="caps" role="group" aria-label="选择容量">
      <button v-for="n in [2048,4096]" type="button" :key="n" :aria-pressed="cap===n" @click="cap=n">{{ n }}</button>
    </div>
    <strong>按多少个已处理位置算？</strong>
    <div class="phases" role="group" aria-label="选择计数条件">
      <button v-for="(s,i) in phases" type="button" :key="s" :aria-pressed="phase===i" @click="phase=i">{{ s }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <p class="formula">{{ ['52 枚提示','52 + 186 − 1 = 237', '假定已处理 '+cap+' 枚'][phase] }}</p>
      <div class="kv">每个位置 <b>{{ row.perToken }} B</b></div>
      <div class="kv">计入的位置 <b>{{ row.positions }} / {{ cap }}</b></div>
      <div class="track" aria-hidden="true"><div :style="{width:100*row.positions/cap+'%'}"></div></div>
      <div class="result">
        <div class="kv">按选定位置数 <b>{{ row.bytes }} B</b></div>
        <div class="kv">换成 MiB <b>{{ row.mib }} MiB</b></div>
        <div class="kv">按容量填满 <b>{{ row.maximum }} MiB</b></div>
      </div>
      <div class="quiet">{{ cap===4096?'4096 是假设对照，原日志的容量是 2048。':'' }}按 K 和 V 每个数各 2 字节估算。条形表示位置比例，未测进程内存。</div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.caps,.phases { display:grid; gap:.4em; margin:.45em 0 .85em; }
.caps { grid-template-columns:repeat(2,minmax(0,1fr)); }
.phases { grid-template-columns:1fr .9fr 1fr; }
.study button { min-height:44px; padding:.26em .06em; }
.study button[aria-pressed=true],.track>div { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.formula { color:var(--mark); font-weight:600; }
.track { background:var(--vp-c-divider); margin-top:.55em; }
.track>div { height:.6em; }
.quiet { margin-top:.7em; }
@container(max-width:16em){.phases { grid-template-columns:1fr; }}
</style>
