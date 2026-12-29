<script setup>
import { computed, ref } from 'vue'
import { starts, endings, replayDelivery } from '../utils/delivery-clock.mjs'
const start = ref(0)
const ending = ref(0)
const step = ref(0)
const rows = computed(()=>replayDelivery(start.value,ending.value))
const current = computed(()=>rows.value[step.value])
function choose(first,last) {
  start.value=first
  ending.value=last
  step.value=rows.value.length-1
}
</script>

<template>
  <section class="study delivery-clock" aria-label="沿任务时间线检查交付决定">
    <strong>第一次尝试留下什么证据？</strong>
    <div class="choices first" role="group" aria-label="第一次尝试">
      <button v-for="(label,i) in starts" :key="i" type="button" :aria-pressed="start===i" @click="choose(i,0)">{{ label }}</button>
    </div>
    <template v-if="start===0">
      <strong>第二次尝试遇到了什么？</strong>
      <div class="choices last" role="group" aria-label="第二次尝试">
        <button v-for="(label,i) in endings" :key="i" type="button" :aria-pressed="ending===i" @click="choose(0,i)">{{ label }}</button>
      </div>
    </template>
    <div class="timeline" role="group" aria-label="选择要查看的时刻，单位为秒">
      <button v-for="(row,i) in rows" :key="row.t" type="button" :aria-label="row.t+' 秒'" :aria-pressed="step===i" @click="step=i">{{ row.t }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="time"><b>第 {{ current.t }} 秒</b><span>剩 {{ current.left }} 秒</span></div>
      <div class="meter" aria-hidden="true"><div :style="{width:current.left/12*100+'%'}"></div></div>
      <div class="event">{{ current.event }}</div>
      <div class="result">
        <div class="kv">当前尝试 <b>{{ current.attempt ? 'a'+current.attempt : '未发起' }}</b></div>
        <div class="kv">协议观察 <b>{{ current.protocol }}</b></div>
        <div class="kv">内容检查 <b>{{ current.content }}</b></div>
        <div class="kv choice">应用决定 <b>{{ current.state }}</b></div>
        <div class="kv">决定时刻 <b>{{ current.decided===null ? '待定' : current.decided+' 秒' }}</b></div>
      </div>
    </div>
    <div class="choices move">
      <button type="button" :disabled="step===0" @click="step--">上一步</button>
      <button type="button" :disabled="step===rows.length-1" @click="step++">下一步</button>
      <button type="button" @click="step=0">从头看</button>
    </div>
    <div class="quiet">选择条件后先看结局，点时刻可回看。每条时间线都用题目给定的秒数，不发请求。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.choices,.timeline { display:flex; flex-wrap:wrap; gap:.35em; margin:.5em 0 .8em; }
.study button { padding:.3em .55em; flex:auto; min-height:44px; }
.study button[aria-pressed=true] { color:var(--vp-c-white); background:var(--vp-c-brand-3); }
.study button:disabled { cursor:default; color:var(--vp-c-text-3); text-decoration:none; }
.timeline { padding-top:.8em; border-top:1px solid var(--vp-c-divider); }
.timeline button { padding:.25em; min-width:2.4em; }
.time { display:flex; flex-wrap:wrap; justify-content:space-between; }
.meter { height:7px; background:var(--vp-c-divider); margin:.4em 0 .65em; }
.meter div { height:100%; background:var(--vp-c-brand-3); }
.choice { border-top:1px solid var(--vp-c-divider); margin-top:.3em; padding-top:.3em; color:var(--mark); }
</style>
