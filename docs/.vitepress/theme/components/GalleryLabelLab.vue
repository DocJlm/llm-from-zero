<script setup>
import { computed, ref } from 'vue'
import cards from '../../../../labs/174-gallery-labels/labels.json'

const question = ref('made')
const threshold = ref(0.5)
const equal = ref(false)
const descriptions = { tp: '命中', fp: '误报', fn: '漏报', tn: '正确排除' }
const rows = computed(() => cards.map(card => {
  const [yes, no] = card.logits[question.value]
  const score = 1 / (1 + Math.exp(no - yes))
  const predicted = equal.value ? score >= threshold.value : score > threshold.value
  const actual = card.labels[question.value]
  const outcome = (predicted === actual ? 't' : 'f') + (predicted ? 'p' : 'n')
  return { ...card, yes, no, score, actual, predicted, outcome }
}))
const counts = computed(() => {
  const totals = { tp: 0, fp: 0, fn: 0, tn: 0 }
  for (const row of rows.value) totals[row.outcome]++
  return totals
})
function fraction(a, b) {
  return b ? a + ' / ' + b + ' ≈ ' + (a / b).toFixed(3) : a + ' / 0（未定义）'
}
</script>

<template>
  <section class="gallery-lab" aria-label="展签判定实验">
    <div class="gallery-controls">
      <label>要核实什么
        <select v-model="question"><option value="made">制作年份</option><option value="room">现在的展厅</option></select>
      </label>
      <label>判为“是”的阈值
        <select v-model.number="threshold"><option v-for="x in [0.25, 0.5, 0.75, 0.95]" :key="x" :value="x">{{ x }}</option></select>
      </label>
      <label>得分等于阈值时
        <select v-model="equal"><option :value="false">判否</option><option :value="true">判是</option></select>
      </label>
    </div>
    <p class="gallery-question">{{ question === 'made' ? '这张卡明确给了制作年份吗？' : '这张卡明确给了现在的展厅吗？' }}</p>
    <ol class="gallery-cards">
      <li v-for="r in rows" :key="r.id">
        <strong>{{ r.id }} · {{ r.text }}</strong>
        <span>是 / 否原始分：{{ r.yes }} / {{ r.no }}，归一得分 {{ r.score.toFixed(3) }}</span>
        <span>人工标签{{ r.actual ? '是' : '否' }}，预测{{ r.predicted ? '是' : '否' }} · {{ descriptions[r.outcome] }}</span>
      </li>
    </ol>
    <div class="gallery-results" aria-live="polite">
      <p>命中 {{ counts.tp }}，误报 {{ counts.fp }}，漏报 {{ counts.fn }}，正确排除 {{ counts.tn }}。</p>
      <p>精确率 {{ fraction(counts.tp, counts.tp + counts.fp) }}</p>
      <p>召回率 {{ fraction(counts.tp, counts.tp + counts.fn) }}</p>
      <p>F1 {{ fraction(2 * counts.tp, 2 * counts.tp + counts.fp + counts.fn) }}</p>
    </div>
  </section>
</template>

<style scoped>
.gallery-lab { padding: 1rem; margin: 1rem 0; border: 1px solid var(--vp-c-divider); border-radius: .55rem; }
.gallery-controls { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%, 9rem),1fr)); gap: .75rem; }
.gallery-controls label { display: grid; align-content: start; gap: .25rem; }
.gallery-controls select { width: 100%; font: inherit; color: inherit; background: var(--vp-c-bg); border: 1px solid var(--vp-c-divider); border-radius: .3rem; padding: .2em .4em; }
.gallery-lab .gallery-cards { list-style: none; padding: 0; }
.gallery-cards li { padding: .6rem 0; border-top: 1px solid var(--vp-c-divider); }
.gallery-cards :is(strong, span) { display: block; overflow-wrap: anywhere; }
.gallery-results { border-inline-start: .2rem solid var(--vp-c-brand-1); padding-inline-start: .8rem; }
.gallery-results p { margin: .35rem 0; }
</style>
