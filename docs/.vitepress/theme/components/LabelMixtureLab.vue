<script setup>
import { computed, ref } from 'vue'
import counts from '../../../../labs/177-label-mixture/counts.json'

const { domains, labels } = counts
const sides = ['正面', '背面']
const metric = ref('macro')
const selected = ref('1/1/2')
const metrics = { macro: '三个来源等权', worst: '只看损失差最大的来源', micro: '每个验证印章等权' }

function fit(quarters) {
  return sides.map(side => {
    const tallies = labels.map((_, j) => domains.reduce((n, d, i) => n + quarters[i] * d.train[side][j] / 4, 1))
    const total = tallies.reduce((a, b) => a + b)
    return tallies.map(n => n / total)
  })
}
const sizes = domains.map(d => sides.reduce((n, side) => n + d.validation[side].reduce((a, b) => a + b), 0))

function loss(probabilities, i) {
  const sum = sides.reduce((n, side, s) => n - domains[i].validation[side].reduce(
    (subtotal, count, j) => subtotal + count * Math.log(probabilities[s][j]), 0), 0)
  return sum / sizes[i]
}
const references = domains.map((_, i) => loss(fit(domains.map((d, j) => i === j ? 4 : 0)), i))
const choices = []
for (let a = 0; a <= 4; a++) {
  for (let b = 0; b <= 4 - a; b++) {
    const quarters = [a, b, 4 - a - b]
    const probabilities = fit(quarters)
    const losses = domains.map((_, i) => loss(probabilities, i))
    const gaps = losses.map((value, i) => value - references[i])
    const macro = gaps.reduce((x, y) => x + y) / gaps.length
    const micro = gaps.reduce((sum, x, i) => sum + sizes[i] * x, 0) / sizes.reduce((x, y) => x + y)
    choices.push({ key: quarters.join('/'), probabilities, losses, gaps, macro, micro, worst: Math.max(...gaps) })
  }
}
const ranked = computed(() => [...choices].sort((a, b) => a[metric.value] - b[metric.value]))
const current = computed(() => choices.find(r => r.key === selected.value))
</script>

<template>
  <section class="mixture-lab" aria-label="印章配比实验">
    <div class="mixture-controls">
      <label>怎样评分
        <select v-model="metric"><option v-for="(name, key) in metrics" :key="key" :value="key">{{ name }}</option></select>
      </label>
      <label>训练份数（票根／借书卡／展签）
        <select v-model="selected"><option v-for="r in choices" :key="r.key">{{ r.key }}</option></select>
      </label>
    </div>
    <p class="mixture-rank" aria-live="polite">当前配比得分 {{ current[metric].toFixed(6) }}，排第 {{ ranked.indexOf(current) + 1 }} / 15。最低分配比为 {{ ranked[0].key }}。</p>
    <table class="mixture-loss"><caption>每个来源的平均损失（自然对数）</caption>
      <thead><tr><th scope="col">来源</th><th scope="col">候选</th><th scope="col">参照</th><th scope="col">相减</th></tr></thead>
      <tbody><tr v-for="(d, i) in domains" :key="d.name"><th scope="row">{{ d.name }}</th>
        <td data-label="候选">{{ current.losses[i].toFixed(6) }}</td><td data-label="参照">{{ references[i].toFixed(6) }}</td><td data-label="相减">{{ current.gaps[i].toFixed(6) }}</td></tr></tbody>
    </table>
    <details class="mixture-probs"><summary>查看预测圆、方、三角的概率</summary>
      <p v-for="(side, i) in sides" :key="side">{{ side }}：{{ current.probabilities[i].map(v => v.toFixed(6)).join('，') }}</p>
    </details>
    <details class="mixture-input"><summary>查看原始印章计数</summary>
      <p v-for="(d, i) in domains" :key="d.name"><strong>{{ d.name }} · {{ sizes[i] }} 个验证印章</strong><br>
        <span v-for="side in sides" :key="side">{{ side }}（圆／方／三角）：训练 {{ d.train[side].join('/') }}，验证 {{ d.validation[side].join('/') }}。<br></span>
      </p>
    </details>
  </section>
</template>

<style scoped>
.mixture-lab { padding: 1rem; border: 1px solid var(--vp-c-divider); border-radius: .55rem; }
.mixture-controls { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%, 12rem),1fr)); gap: .7rem; }
.mixture-controls label { display: grid; align-content: start; gap: .25rem; }
.mixture-controls select { width: 100%; font: inherit; color: inherit; background: var(--vp-c-bg); border: 1px solid var(--vp-c-divider); border-radius: .3rem; padding: .2em; }
.mixture-rank { font-weight: 600; }
.mixture-loss { display: table; table-layout: fixed; width: 100%; font-variant-numeric: tabular-nums; }
.mixture-loss caption { text-align: left; }
.mixture-lab :is(td, th) { padding: .2em; overflow-wrap: anywhere; }
.mixture-lab details { overflow-wrap: anywhere; }
@media (max-width: 540px) {
  .mixture-loss, .mixture-loss tbody, .mixture-loss tbody tr, .mixture-loss caption { display: block; }
  .mixture-loss thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
  .mixture-loss tbody th { display: block; text-align: start; }
  .mixture-loss td { display: flex; justify-content: space-between; gap: .35em; white-space: nowrap; }
  .mixture-loss td::before { content: attr(data-label); }
}
</style>
