<script setup>
import { computed, ref } from 'vue'
import { cardPosition, cuts } from '../utils/card-position.mjs'
const position = ref(3)
const thinking = ref(false)
const cut = ref(224)
const data = computed(()=>cardPosition(position.value,thinking.value,cut.value))
const percent = x => 100*x/data.value.n+'%'
</script>

<template>
  <section class="study card-position" aria-label="在本地分词记录上查看卡片边界">
    <strong>把 C01 放在第几张？</strong>
    <div class="options positions" role="group" aria-label="卡片次序">
      <button v-for="i in 5" :key="i" type="button" :aria-pressed="position===i" @click="position=i">{{ i }}</button>
    </div>
    <div class="order">{{ data.order.join(' → ') }}</div>
    <strong>模板的思考模式</strong>
    <div class="options modes" role="group" aria-label="思考模式开关">
      <button v-for="t in [false,true]" :key="String(t)" type="button" :aria-pressed="thinking===t" @click="thinking=t">{{ t?'开启':'关闭' }}</button>
    </div>
    <strong>假设从开头保留多少个词元？</strong>
    <div class="options cuts" role="group" aria-label="保留长度">
      <button v-for="limit in cuts" :key="limit ?? 'all'" type="button" :aria-pressed="cut===limit" @click="cut=limit">{{ limit ?? '全部' }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="kv">完整输入 <b>{{ data.n }} 个</b></div>
      <div class="kv">卡片区间 <b>[{{ data.start }}, {{ data.end }})</b></div>
      <div class="track" aria-hidden="true">
        <span class="retained" :style="{width:percent(data.length)}"></span>
        <span class="card" :style="{left:percent(data.start),width:percent(data.end-data.start)}"></span>
        <span class="cut" :style="{left:percent(data.length)}"></span>
      </div>
      <div class="quiet">上条是保留的开头，下条是卡片，竖线是截断位置。</div>
      <div class="result">
        <div class="kv">卡片保留 <b>{{ data.kept }} / 49</b></div>
        <div class="kv">卡片状态 <b>{{ data.status }}</b></div>
        <div class="kv">末尾问题 <b>{{ data.question }}</b></div>
      </div>
    </div>
    <div class="quiet">用本地记录演示截断。没有运行模型。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.options { display:grid; gap:.28em; margin:.38em 0 .8em; }
.positions { grid-template-columns:repeat(5,minmax(0,1fr)); }
.modes { grid-template-columns:1fr 1fr; }
.cuts { grid-template-columns:repeat(4,minmax(0,1fr)); }
.order { margin:-.3em 0 .9em; font-size:.93em; }
.study button { min-height:44px; padding:.28em .05em; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.track { height:1.75em; margin:.75em .1em; background:var(--vp-c-bg-soft); position:relative; }
.track span { position:absolute; }
.retained { left:0; top:0; height:.7em; background:var(--mark); }
.card { bottom:0; height:.7em; background:var(--alt); }
.cut { inset-block:-.24em; width:0; border-left:2px dashed var(--vp-c-text-1); transform:translateX(-1px); }
.quiet { margin-top:.6em; }
@container(max-width:13em){ .cuts { grid-template-columns:repeat(2,1fr); } }
</style>
