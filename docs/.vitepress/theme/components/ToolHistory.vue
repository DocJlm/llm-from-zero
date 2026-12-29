<script setup>
import { ref, computed } from 'vue'
import runs from '../data/tool-history.json'
import { explainEvent } from '../utils/tool-history.mjs'

const selected = ref('T14-run-1')
const index = ref(1)
const active = computed(()=>runs.find(r=>r.id===selected.value))
const row = computed(()=>active.value.events[index.value])
const counts = ['已处理提议','启动适配层','进入工具体','工具正常返回','应用新收到结果','复用次数','逻辑时间（毫秒）']
const labels = {
  succeeded:'成功', failed:'失败', unknown:'结果未知', not_started:'未启动',
  allowed:'允许', rejected:'拒绝', not_checked:'未检查', needs_human_review:'待人工检查',
  awaiting_final:'还没有最终答案', execution_unknown:'执行结果未知', budget_exhausted:'预算耗尽',
  answer_rejected:'答案未通过'
}
</script>

<template>
  <section class="study tool-history" aria-label="逐条回看 Lab86 的原始提议和处理记录">
    <label>选择流程
      <select :value="selected" @change="index=0;selected=$event.target.value">
        <option v-for="item in runs" :key="item.id" :value="item.id">{{ item.id }} · {{ item.title }}</option>
      </select>
    </label>
    <div class="summary">{{ active.title }}</div>
    <div class="tools" role="group" aria-label="查看第几条原文">
      <button type="button" v-for="(_,i) in active.events" :key="i" :aria-pressed="i===index" @click="index=i">第 {{ i+1 }} 条</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="quiet">收到的原文</div>
      <pre tabindex="0">{{ row.raw }}</pre>
      <strong class="conclusion">{{ explainEvent(row) }}</strong>
      <div class="reason">{{ row.code }}</div>
      <div class="identity">
        <div class="kv">调用编号 <b>{{ row.call || '未记录' }}</b></div>
        <div class="kv">准入 <b>{{ labels[row.admission] }}</b></div>
        <div class="kv">执行状态 <b>{{ labels[row.execution] }}</b></div>
        <div class="kv">执行编号 <b>{{ row.identity || '未分配' }}</b></div>
      </div>
      <div class="result">
        <div class="kv caption"><span>累计数</span><span>前 → 后</span></div>
        <div v-for="(label,i) in counts" :key="i" class="kv" :class="{changed:row.before[i]!==row.after[i]}">
          {{ label }} <b>{{ row.before[i] }} → {{ row.after[i] }}</b>
        </div>
      </div>
      <div class="end">整个流程最终状态 · {{ labels[active.status] }}</div>
    </div>
    <div class="quiet">来自 Lab86 参考运行。提议由作者给定，工具在本地运行，时间与故障由实验设定。这里不再调用工具。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.study { overflow-wrap:anywhere; }
select { display:block; min-height:44px; width:100%; margin-top:.25em; text-overflow:ellipsis; }
.summary,.end { font-weight:600; margin-top:.65em; }
.tools { margin:.55em 0; gap:.35em; }
.tools button { flex:auto; min-height:44px; padding:.32em .55em; }
.tools button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
pre { font:.87em/1.6 var(--vp-font-family-mono); white-space:pre-wrap; overflow-wrap:anywhere; background:var(--tint); margin:.3em 0 .7em; padding:.55em; }
pre:focus-visible { outline:2px solid var(--mark); }
.reason { color:var(--vp-c-text-2); font-family:var(--vp-font-family-mono); font-size:.88em; }
.identity,.quiet { margin-top:.55em; }
.changed,.conclusion { color:var(--mark); }
.caption { font-size:.92em; color:var(--vp-c-text-2); }
</style>
