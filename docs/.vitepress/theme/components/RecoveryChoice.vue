<script setup>
import { ref,computed } from 'vue'
import { actions,phases,boundaries,choose,explain } from '../utils/recovery-choice.mjs'
import cases from '../data/recovery-choice.json'
const id=ref('C05')
const picked=ref('')
const row=computed(()=>cases[id.value])
const answer=computed(()=>choose(row.value))
const counters=['提议','派发','恢复','查询','接纳','终态']
</script>

<template>
  <section class="study recovery-choice" aria-label="根据应用记录选择恢复动作">
    <label class="kv">退出场景
      <select :value="id" @change="picked=''; id=$event.target.value">
        <option v-for="key in Object.keys(cases)" :key="key">{{ key }}</option>
      </select>
    </label>
    <div class="result start" role="status">
      <strong>应用已提交到第 {{ row.seq }} 条</strong>
      <div>{{ phases[row.phase] }}</div>
      <div class="quiet">{{ row.profile==='opaque'?'工具不提供持久回执':'工具支持按操作号查询' }} · 已预留派发 {{ row.before[1] }} / {{ row.limit }} 次</div>
    </div>
    <div class="question">完成恢复前的例行核对后，接下来做什么？</div>
    <div class="choices" role="group" aria-label="选择下一步">
      <button v-for="(action,key) in actions" :key="key" type="button" :aria-pressed="picked===key"
        @click="picked=key">{{ action }}</button>
    </div>
    <div v-if="picked" class="feedback" role="status">
      <strong class="verdict">{{ picked===answer ? '判断相符' : '再看已提交的阶段' }} · {{ actions[answer] }}</strong>
      <div>当时的退出点是“{{ boundaries[row.boundary] }}”。{{ explain(row) }}</div>
      <div class="counts">
        <div v-for="(label,i) in counters" :key="label">
          <span>{{ label }}</span><b>{{ row.before[i] }} → {{ row.after[i] }}</b>
        </div>
      </div>
      <div class="quiet">退出时 → 恢复结束时，六个数都来自应用账本。</div>
      <div class="diagnostic">事后再查工具。共进入工具体 {{ row.entries }} 次，最终存有 {{ row.cards }} 张卡、{{ row.receipts }} 份持久回执。</div>
      <div class="quiet">恢复进程结果 · {{ row.outcome }}</div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.study { overflow-wrap:anywhere; }
select,.choices button { min-height:44px; }
select { min-width:6em; }
.question,.feedback,.diagnostic { margin:.7em 0 .45em; }
.choices,.counts { display:grid; gap:.35em; grid-template-columns:repeat(2,minmax(0,1fr)); }
.choices button { padding:.4em .25em; }
.choices button[aria-pressed=true] { color:white; background:#1757ad; }
.verdict { display:block; margin-bottom:.35em; color:var(--mark); }
.counts { margin:.65em 0 .3em; grid-template-columns:repeat(3,minmax(0,1fr)); }
.counts>div { text-align:center; background:var(--tint); padding:.28em; }
.counts b { display:block; }
@container (max-width:20em) {
  .choices { grid-template-columns:1fr; }
  .counts { grid-template-columns:repeat(2,minmax(0,1fr)); }
}
</style>
