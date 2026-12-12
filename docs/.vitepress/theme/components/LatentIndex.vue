<script setup>
import { computed, ref } from 'vue'
import observation from '../../../../labs/199-latent-index/observed.json'

const rank = ref(2)
const threshold = ref(90)
const current = computed(() => observation.runs[rank.value - 1])
const scores = computed(() => observation.documents.map((name, index) => {
  const score = current.value.scores[index]
  return {
    name,
    score,
    accepted: score >= threshold.value / 100,
    overlap: observation.overlap[index]
  }
}))
const accepted = computed(() => scores.value.filter(row => row.accepted))
const relevant = computed(() => accepted.value.filter(row => row.name.startsWith('c')).length)

function displayScore(value) {
  return Math.abs(value) < 0.00005 ? '0.0000' : value.toFixed(4)
}
</script>

<template>
  <section aria-label="九份题名的检索结果" class="latent-index">
    <label>保留方向数
      <input type="range" v-model.number="rank" min="1" max="9" step="1" aria-label="保留方向数">
      <output>{{ rank }}</output>
    </label>
    <label>余弦门槛
      <input type="range" v-model.number="threshold" min="0" max="100" step="1"
        aria-label="余弦门槛" :aria-valuetext="(threshold / 100).toFixed(2)">
      <output>{{ (threshold / 100).toFixed(2) }}</output>
    </label>
    <p role="status">找回 {{ relevant }} / 5 篇人机交互文档，另收 {{ accepted.length - relevant }} 篇图论文档。重建误差 {{ current.error.toFixed(4) }}。</p>
    <div class="score-line headings"><span>文档</span><span>共同词</span><span>余弦</span><span>入选</span></div>
    <ul>
      <li v-for="row in scores" :key="row.name" class="score-line" :class="{ chosen:row.accepted }">
        <span>{{ row.name }}</span>
        <span>{{ row.overlap }}</span>
        <span>{{ displayScore(row.score) }}</span>
        <span>{{ row.accepted ? '是' : '否' }}</span>
      </li>
    </ul>
    <button type="button" @click="rank = 2; threshold = 90">回到图 1 的设置</button>
  </section>
</template>

<style scoped>
.latent-index {
  margin: 1.5rem 0;
  padding: clamp(.5rem, 3vw, 1.2rem);
  border-block: 1px solid var(--vp-c-divider);
  font-variant-numeric: tabular-nums;
}
label {
  display: grid;
  grid-template-columns: 5.5em minmax(0, 1fr) 3em;
  align-items: center;
  gap: .4rem;
}
output { text-align: right; }
input { width: 100%; min-width: 0; height: 2.5rem; accent-color: var(--vp-c-brand-1); }
.latent-index ul { list-style: none; padding: 0; margin: 0 0 .6rem; }
.latent-index .score-line {
  display: grid;
  grid-template-columns: 1fr 1.2fr 1.8fr 1fr;
  text-align: right;
  padding: .18em .35em;
  margin: 0;
  font-size: .92em;
}
.score-line > :first-child { text-align: left; }
.headings { color: var(--vp-c-text-2); border-bottom: 1px solid var(--vp-c-divider); }
.chosen { background: var(--vp-c-brand-soft); font-weight: 600; }
button { color: var(--vp-c-brand-1); padding: .55rem 0; text-decoration: underline; }
input:focus-visible, button:focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
</style>
