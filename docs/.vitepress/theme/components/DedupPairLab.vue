<script setup>
import { computed, ref, useId } from 'vue'
import details from '../../../../labs/34-data-pipeline/outputs/formal-20260920/details.json'
import intent from '../../../../labs/34-data-pipeline/data/oracle.json'
import config from '../../../../labs/34-data-pipeline/config.json'

const uid = useId()
const pairs = [
  { ids: ['r07', 'r08'], title: '学习率不同' },
  { ids: ['r01', 'r09'], title: '末尾多一句提醒' },
  { ids: ['r05', 'r06'], title: '同一意思换一种说法' }
]
const selected = ref(0)
const threshold = ref(100 * config.near_numerator / config.near_denominator)
const documents = new Map(details.cleaned.map(doc => [doc.id, doc.text]))
const ids = computed(() => pairs[selected.value].ids)

function shingles(text) {
  const chars = Array.from(text).filter(c => c.trim() !== '')
  return new Set(chars.slice(2).map((_, i) => chars.slice(i, i + 3).join('')))
}
const counts = computed(() => {
  const [a,b] = ids.value.map(id => shingles(documents.get(id)))
  const both = [...a].filter(piece => b.has(piece))
  return { intersection: both.length, union: new Set([...a, ...b]).size,
    leftOnly: [...a].filter(piece => !b.has(piece)), rightOnly: [...b].filter(piece => !a.has(piece)) }
})
const hit = computed(() => counts.value.union > 0 && counts.value.intersection * 100 >= counts.value.union * threshold.value)
const duplicate = computed(() => intent.duplicate_families.some(family => ids.value.every(id => family.includes(id))))
const verdict = computed(() => hit.value
  ? (duplicate.value ? '检出这对重复记录' : '误把不同记录判为重复')
  : (duplicate.value ? '漏掉这对重复记录' : '保留了两条不同的记录'))
</script>

<template>
  <section class="dedup-pair" :aria-labelledby="uid">
    <h3 :id="uid">这两条记录应该合并吗？</h3>
    <label>对照样本
      <select v-model.number="selected" aria-label="对照样本">
        <option v-for="(pair,i) in pairs" :key="pair.ids[0]" :value="i">{{ pair.title }}</option>
      </select>
    </label>
    <div class="texts">
      <p v-for="id in ids" :key="id"><strong>{{ id }}</strong>{{ documents.get(id) }}</p>
    </div>
    <label :for="uid+'-cut'">近重复阈值 <output>{{ threshold }}%</output></label>
    <input :id="uid+'-cut'" v-model.number="threshold" type="range" min="1" max="100" step="1" aria-label="近重复阈值">
    <p class="score">共有 {{ counts.intersection }} 种三字符片段，合并两边的集合共 {{ counts.union }} 种。相似度为 {{ (100 * counts.intersection / counts.union).toFixed(2) }}%。</p>
    <p class="result" role="status" aria-live="polite">规则{{ hit ? '连边' : '不连边' }}。对照写作时的人工标注：{{ verdict }}。</p>
    <details>
      <summary>查看各自独有的片段</summary>
      <p v-for="(pieces,i) in [counts.leftOnly, counts.rightOnly]" :key="ids[i]">
        <strong>{{ ids[i] }}</strong><code v-if="pieces.length">{{ pieces.join(' · ') }}</code><span v-else>无</span>
      </p>
    </details>
  </section>
</template>

<style scoped>
.dedup-pair { margin: 1.5rem 0; padding: 1rem 1.2rem; border: 1px solid var(--vp-c-divider); border-radius: 12px; background: var(--vp-c-bg-soft); }
.dedup-pair h3 { margin: 0 0 .9rem; }
.dedup-pair label { display: flex; gap: .6rem; flex-wrap: wrap; align-items: center; font-weight: 600; }
.dedup-pair select { padding: .35rem .55rem; max-width: 100%; border: 1px solid var(--vp-c-divider); border-radius: 5px; color: var(--vp-c-text-1); background: var(--vp-c-bg); }
.texts { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%,13rem),1fr)); gap: .7rem; margin: 1rem 0; }
.texts p { margin: 0; padding: .6rem .8rem; background: var(--vp-c-bg); border-left: 2px solid var(--vp-c-brand-1); }
.dedup-pair strong { display: block; font-size: .85rem; color: var(--vp-c-text-2); }
.dedup-pair input { display: block; width: 100%; margin: .55rem 0; accent-color: var(--vp-c-brand-1); }
.dedup-pair .score { margin: .6rem 0; }
.dedup-pair .result { margin: .6rem 0; font-weight: 600; }
.dedup-pair details { margin: .75rem 0 0; }
.dedup-pair summary { cursor: pointer; }
.dedup-pair code { white-space: normal; overflow-wrap: anywhere; }
</style>
