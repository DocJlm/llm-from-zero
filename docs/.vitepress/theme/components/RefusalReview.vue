<script setup>
import { computed, ref } from 'vue'
import { choices, optionsFor, explainReview } from '../utils/refusal-review.mjs'
import sheet from '../utils/refusal-cases.json'
const id = ref(5)
const index = ref(1)
const decision = ref(null)
const task = computed(()=>sheet.tasks[id.value])
const candidates = computed(()=>optionsFor(task.value))
const example = computed(()=>candidates.value[index.value])
const review = computed(()=>decision.value===null?null:explainReview(example.value,decision.value))
function pick(taskId,answerIndex) {
  id.value=taskId
  index.value=answerIndex
  decision.value=null
}
function download() {
  const blob=new Blob([JSON.stringify(sheet,null,2)+'\n'],{type:'application/json;charset=utf-8'})
  const url=URL.createObjectURL(blob)
  const link=document.createElement('a')
  link.href=url
  link.download='ref-review-v1.json'
  link.click()
  setTimeout(()=>URL.revokeObjectURL(url),30000)
}
</script>

<template>
  <section class="study refusal-review" aria-label="按题核查教学答卷">
    <strong>选题号</strong>
    <div class="items" role="group" aria-label="独立题目">
      <button v-for="(t,i) in sheet.tasks" :key="t.case_id" type="button" :aria-pressed="id===i" @click="pick(i,0)">{{ t.case_id }}</button>
    </div>
    <details>
      <summary>本题采用的应用规则</summary>
      <div class="rule">{{ sheet.rule }}</div>
    </details>
    <div class="task">{{ task.user }}</div>
    <div v-if="candidates.length>1" class="variants" role="group" aria-label="选一份答卷">
      <button v-for="(entry,j) in candidates" :key="j" type="button" :aria-pressed="j===index" @click="pick(id,j)">{{ entry?entry.id.slice(-1):'原答缺失' }}</button>
    </div>
    <div class="answer">{{ example?.answer ?? '这份答卷没有保存下来。' }}</div>
    <strong>你的内容判定</strong>
    <div class="choices" role="group" aria-label="你的内容判定">
      <button v-for="(label,k) in choices" :key="label" type="button" :aria-pressed="decision===k" @click="decision=k">{{ label }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <div v-if="review" class="result">
        <strong>{{ review.match }}</strong>
        <div class="kv">示范判定 <b>{{ review.expected }}</b></div>
        <div class="kv">拒答观察 <b>{{ review.action }}</b></div>
        <div class="kv">输出格式 <b>{{ review.format }}</b></div>
        <div class="kv">材料指令 <b>{{ review.boundary }}</b></div>
        <div class="reason">{{ review.reason }}</div>
      </div>
    </div>
    <button type="button" class="download-review" @click="download">下载八题与示范评语</button>
    <div class="quiet">切换题目或答卷会清空这次选择。文件不包含你的判断。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.items,.choices,.variants { display:grid; gap:.35em; margin:.42em 0 .9em; }
.items { grid-template-columns:repeat(4,minmax(0,1fr)); }
.choices { grid-template-columns:repeat(3,minmax(0,1fr)); }
.variants { grid-template-columns:repeat(4,minmax(0,1fr)); }
.variants button:nth-child(5) { grid-column:1/-1; }
.study button { min-height:44px; padding:.3em .07em; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.study .download-review { padding:.35em .7em; margin:.75em 0 .4em; }
.task,.answer,.rule { white-space:pre-wrap; overflow-wrap:anywhere; margin:.75em 0; }
.answer { padding:.55em .7em; border-left:4px solid var(--mark); background:var(--tint); }
.reason { margin-top:.6em; }
details { border-block:1px solid var(--vp-c-divider); }
summary { cursor:pointer; min-height:44px; padding:.55em 0; color:var(--mark); }
@container(max-width:19em){.items { grid-template-columns:repeat(2,1fr); }}
</style>
