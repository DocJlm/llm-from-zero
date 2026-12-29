<script setup>
import { computed, ref } from 'vue'
import { frame, labels, meaning } from '../utils/control-ledger.mjs'
import rows from '../data/control-ledger.json'

const choices = {S12:'重试',S13:'先重放',S67:'回包丢失',S48:'错引计划',S01:'正常读取',S07:'重复读取',S20:'决策用尽',S22:'工具用尽',S23:'开始前到期',S24:'决策到期',S25:'调用到期',W02:'固定流程'}
const name=ref('S13')
const index=ref(0)
const row=computed(()=>rows[name.value])
const view=computed(()=>frame(row.value,index.value))
const step=computed(()=>view.value.current)
</script>

<template>
  <section class="study control-ledger" aria-label="逐条核对工具调用和接纳观察">
    <label class="kv">Lab93 轨迹
      <select :value="name" @change="index=0; name=$event.target.value">
        <option v-for="(label,key) in choices" :key="key" :value="key">{{ key }} · {{ label }}</option>
      </select>
    </label>
    <div class="quiet">{{ name==='W02' ? '代码按预定规则选动作' : '作者预写提议' }} · 没有调用模型</div>
    <div class="tools" role="group" aria-label="逐条查看原始事件">
      <button type="button" :disabled="index===0" @click="index--">上一条</button>
      <strong>{{ index+1 }} / {{ row.steps.length }}</strong>
      <button type="button" :disabled="index===row.steps.length-1" @click="index++">下一条</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="result">
        <div class="quiet">提议 · {{ step.tool }} {{ step.call }}</div>
        <div v-if="step.retry" class="quiet">重试对象 · {{ step.retry }}</div>
        <strong class="event">{{ step.code }}</strong>
        <div>{{ meaning(step) }}</div>
      </div>
      <div class="numbers">
        <div class="cell" v-for="(label,i) in labels" :key="label">
          <div>{{ label }}</div>
          <b>{{ view.counts[i] }}</b>
          <span class="delta" v-if="view.differences[i]">{{ view.differences[i]>0?'+':'' }}{{ view.differences[i] }}</span>
        </div>
      </div>
      <div v-if="view.end" class="outcome">
        <div>停止原因 · {{ row.stop }}</div>
        <div>答案检查 · {{ row.final }}</div>
        <div v-if="row.task!==null" class="review">
          <strong>{{ row.task ? '作者接受' : '作者未接受' }}</strong> · {{ row.reason }}
        </div>
        <div class="quiet" v-else>没有适用的作者答案评阅。</div>
      </div>
      <div class="quiet" v-else>还可以处理下一条提议。</div>
    </div>
    <div class="quiet foot">大字是当前值，旁边是相对上一条的变化。连续无进展可以清零。逻辑时间由场景指定。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.study { overflow-wrap:anywhere; }
.tools { margin-top:.8em; justify-content:space-between; gap:.25em; }
.tools button,select { min-height:44px; }
.tools button:disabled { color:var(--vp-c-text-2); cursor:default; text-decoration:none; }
.quiet { margin-top:.25em; }
.event,b,.review strong { color:var(--mark); }
.numbers { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:.35em; margin:.6em 0; }
.cell { border:1px solid var(--vp-c-divider); padding:.35em; text-align:center; font-size:.92em; }
.cell b { font-size:1.25em; }
.delta { margin-left:.35em; color:var(--alt); }
.foot { margin-top:.65em; }
@container (max-width:22em) {
  .numbers { grid-template-columns:repeat(2,minmax(0,1fr)); }
  .tools button,select { padding-inline:.24em; }
}
@container (max-width:13em) {
  .tools strong { order:-1; flex-basis:100%; text-align:center; }
  .tools button { flex:1; }
  .delta { display:block; margin-left:0; }
}
</style>
