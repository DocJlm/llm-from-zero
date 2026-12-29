<script setup>
import { computed, ref } from 'vue'
import { compareOrder, choices, makePlan } from '../utils/judge-order.mjs'
import source from '../utils/judge-plan-source.json'
const indices = ref([0,0])
const row = computed(()=>compareOrder(...indices.value))
function downloadPlan() {
  const data = JSON.stringify(makePlan(source),null,2)+'\n'
  const url = URL.createObjectURL(new Blob([data],{type:'application/json;charset=utf-8'}))
  const link = document.createElement('a')
  link.href = url
  link.download = 'judge-plan-v1.json'
  link.click()
  setTimeout(()=>URL.revokeObjectURL(url),30000)
}
</script>

<template>
  <section class="study judge-order" aria-label="试判 J01 的顺序一致性">
    <strong>同一对答案，换个展示顺序</strong>
    <div class="quiet">O01 指出漏乘学习率并改正计算，O02 只答了“2.4。”</div>
    <div v-for="(label,i) in ['正序','反序']" :key="label" class="direction">
      <div>{{ label }} · {{ i===0?'A 是 O01，B 是 O02':'A 是 O02，B 是 O01' }}</div>
      <div class="choices" role="group" :aria-label="label+'判决'">
        <button v-for="(choice,j) in choices" :key="choice" type="button" :aria-pressed="indices[i]===j" @click="indices[i]=j">{{ choice }}</button>
      </div>
    </div>
    <div class="result" role="status" aria-atomic="true">
      <div class="kv">正序还原 <b>{{ row.first }}</b></div>
      <div class="kv">反序还原 <b>{{ row.second }}</b></div>
      <div class="kv">对照结果 <b>{{ row.label }}</b></div>
      <div class="kv">顺序一致率 <b>{{ row.ratio }}</b></div>
      <div class="quiet">{{ row.why }}</div>
    </div>
    <button type="button" class="download-plan" @click="downloadPlan">下载空白判卷表</button>
    <div class="quiet">JSON 文件含 16 个单答位置和 16 个成对位置。不会调用模型。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.quiet { margin-top:.42em; }
.direction { margin-top:.85em; }
.choices { display:grid; gap:.32em; grid-template-columns:.5fr .5fr .8fr 1.3fr 1.3fr; margin-top:.36em; }
.study button { min-height:44px; padding:.32em .1em; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.study .download-plan { margin-top:.8em; padding:.35em .7em; }
.result .kv:nth-child(4) { font-weight:600; color:var(--mark); }
@container(max-width:22em){
  .choices { grid-template-columns:repeat(6,minmax(0,1fr)); }
  .choices button { grid-column:span 2; }
  .choices button:nth-last-child(-n+2) { grid-column:span 3; }
}
</style>
