<script setup>
import { computed, ref } from 'vue'
import pools from '../data/lab64-choices.json'

const poolId = ref('handout-tables')
const size = ref(6)
const sample = ref(0)
const rule = ref('plurality')
const methods = {
  plurality: '按答案计票',
  max_outcome: '选单条最高分',
  weighted_outcome_sum: '同答案的评分相加',
  step_product: '选步骤乘积最高的一条'
}
const units = { min: '分钟', table: '张桌子', card: '张卡片' }
const pool = computed(() => pools.find(item => item.id === poolId.value))
const subsets = computed(() => pool.value.rows.filter(item => item.ids.length === size.value))
const subset = computed(() => subsets.value[sample.value] ?? subsets.value[0])
const entries = computed(() => pool.value.candidates.filter(item => subset.value.ids.includes(item.id)))
const decision = computed(() => subset.value.choices[rule.value])
const winner = computed(() => entries.value.find(item => item.id === decision.value.id))

function quantity(value) {
  const [numerator, denominator] = value
  return (denominator === 1 ? numerator : numerator + '/' + denominator) + ' ' + units[pool.value.unit]
}
</script>

<template>
  <section class="lab64" aria-label="候选答案选择实验">
    <div class="lab64-controls">
      <label>题目
        <select v-model="poolId" @change="sample = 0">
          <option value="handout-tables">讲义需要几张桌子</option>
          <option value="study-time">两节自习有多长</option>
          <option value="practice-cards">四盒卡片有多少张</option>
        </select>
      </label>
      <label>候选数量
        <select v-model.number="size" @change="sample = 0">
          <option v-for="n in [1, 3, 5, 6]" :key="n" :value="n">{{ n }}</option>
        </select>
      </label>
      <label v-if="subsets.length > 1">使用哪一组
        <select v-model.number="sample">
          <option v-for="(row, i) in subsets" :key="row.ids.join()" :value="i">{{ row.ids.join('、') }}</option>
        </select>
      </label>
      <label>选择规则
        <select v-model="rule">
          <option v-for="(name, id) in methods" :key="id" :value="id">{{ name }}</option>
        </select>
      </label>
    </div>
    <p>{{ pool.prompt }}</p>
    <div class="lab64-answers">
      <details v-for="entry in entries" :key="entry.id">
        <summary>{{ entry.id }} · {{ entry.answer ? quantity(entry.answer.value) : '未写出答案' }}</summary>
        <p class="lab64-trace">{{ entry.text }}</p>
        <p v-if="entry.answer">结果评分 {{ entry.outcome_score }}，步骤评分 {{ entry.step_scores.join(' × ') }}。</p>
      </details>
    </div>
    <output aria-live="polite">
      <strong>{{ winner ? '交付 ' + quantity(winner.answer.value) + '（' + winner.id + '）' : '没有可交付的答案' }}</strong>
      <span>参考答案为 {{ quantity(pool.gold) }}。这组候选{{ subset.coverage ? '含有' : '没有' }}正确答案。按实验的计费约定，使用 {{ size }} 个生成槽，调用评分器 {{ decision.scoringCalls }} 次。</span>
    </output>
  </section>
</template>

<style scoped>
.lab64 { margin: 1.5rem 0; padding: clamp(.8rem, 2vw, 1.4rem); border: 1px solid var(--vp-c-divider); border-left: 4px solid var(--vp-c-brand-1); border-radius: 6px; min-width: 0; }
.lab64-controls { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 12rem), 1fr)); gap: .8rem; }
.lab64 label { display: grid; align-content: start; gap: .25rem; min-width: 0; }
.lab64 select { width: 100%; min-width: 0; padding: .35em .5em; color: var(--vp-c-text-1); background: var(--vp-c-bg); border: 1px solid var(--vp-c-text-2); border-radius: 4px; font: inherit; }
.lab64 :is(select,summary):focus-visible { outline: 3px solid var(--vp-c-brand-1); outline-offset: 2px; }
.lab64-answers details { padding: .35rem 0; border-top: 1px solid var(--vp-c-divider); }
.lab64-answers summary { cursor: pointer; }
.lab64-trace { white-space: pre-line; }
.lab64 output { display: grid; gap: .4rem; padding-top: 1rem; border-top: 1px solid var(--vp-c-divider); overflow-wrap: anywhere; }
</style>
