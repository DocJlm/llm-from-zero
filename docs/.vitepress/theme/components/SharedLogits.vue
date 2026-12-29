<script setup>
import { computed, ref } from 'vue'
import { sharedStep } from '../utils/shared-logits.mjs'

const start = ref(1)
const reward = ref(3)
const chosen = ref('A')
const step = computed(() => sharedStep(start.value, chosen.value, reward.value))
const selected = computed(() => step.value.rows.find(row => row.token === chosen.value))
const decimal = x => (x || 0).toFixed(4)
const percent = p => (100 * p).toFixed(2) + '%'
const trend = (before, after) => before === after ? '不变' : after > before ? '上升' : '下降'
</script>

<template>
  <section class="study shared-logits" aria-label="一个参数控制三个候选">
    <div class="tools">
      <label>起点 w
        <select v-model.number="start">
          <option :value="-1">−ln 2</option>
          <option :value="0">0</option>
          <option :value="1">ln 2</option>
        </select>
      </label>
      <label>奖励
        <select v-model.number="reward">
          <option v-for="r in [-3, 0, 3]" :key="r" :value="r">{{ r }}</option>
        </select>
      </label>
    </div>
    <div class="choices" role="group" aria-label="这次选中了哪个词">
      <button v-for="token in ['A','B','C']" :key="token" type="button"
              :aria-pressed="chosen === token" @click="chosen = token">选 {{ token }}</button>
    </div>
    <div class="quiet">每次从所选起点算一步，学习率为 0.1。箭头从更新前指向更新后。</div>
    <div class="candidates">
      <div v-for="row in step.rows" :key="row.token" class="candidate" :class="{ selected: row.token === chosen }">
        <strong>{{ row.token }} · {{ ['0','w','2w'][row.slope] }}</strong>
        <div class="kv">原始分数<span class="logits">{{ decimal(row.z) }} → {{ decimal(row.afterZ) }}</span></div>
        <div class="kv">概率<b class="probs">{{ percent(row.p) }} → {{ percent(row.afterP) }}</b></div>
        <div class="kv">对导数的贡献<span class="term">{{ decimal(row.term) }}</span></div>
      </div>
    </div>
    <div class="result" aria-live="polite" aria-atomic="true">
      <div class="kv">三项贡献相加<b class="score">{{ decimal(step.score) }}</b></div>
      <div class="kv">乘奖励后的方向<b class="direction">{{ decimal(step.direction) }}</b></div>
      <div class="kv">共享参数 w<span class="parameter">{{ decimal(step.w) }} → {{ decimal(step.next) }}</span></div>
      <div class="summary">{{ chosen }} 的原始分数{{ trend(selected.z, selected.afterZ) }}，概率{{ trend(selected.p, selected.afterP) }}。</div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.tools { justify-content:space-between; }
.tools select, .choices button { min-height:44px; }
.choices { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:.45em; margin:.75em 0; }
.choices button { padding:.35em .12em; }
.choices [aria-pressed=true] { color:var(--vp-c-white); background:var(--vp-c-brand-3); border-color:transparent; }
.candidates { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,19em),1fr)); gap:.5em; margin:.75em 0; }
.candidate { border:1px solid var(--vp-c-divider); border-radius:.58em; padding:.45em .65em; }
.candidate.selected { border-color:var(--mark); background:var(--vp-c-brand-soft); }
.probs, .summary { color:var(--mark); }
.summary { margin-top:.4em; border-top:1px solid var(--vp-c-divider); padding-top:.45em; font-weight:600; }
</style>
