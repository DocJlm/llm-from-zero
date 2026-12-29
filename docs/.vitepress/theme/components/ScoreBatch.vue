<script setup>
import { ref, computed } from 'vue'
import { scoreBatch } from '../utils/score-batch.mjs'

const actions = ref('BBBB')
const result = computed(() => scoreBatch(actions.value))
function flip(i) {
  const raw = actions.value
  actions.value = raw.slice(0, i) + (raw[i] === 'B' ? 'A' : 'B') + raw.slice(i + 1)
}
</script>

<template>
  <section class="study score-batch" aria-label="四次选择，合在一起只更新一次">
    <strong>把其中一次 B 换成 A</strong>
    <div class="quiet">点任意一次可以来回切换。四次选 A 的概率都固定在 25%。</div>
    <div class="draws" role="group" aria-label="每一列显示一次选择和对应的方向">
      <button v-for="(row, i) in result.rows" :key="i" type="button"
              :aria-label="`第 ${i + 1} 次，选 A`" :aria-pressed="row.action === 'A'" @click="flip(i)">
        <small>第 {{ i + 1 }} 次</small>
        <b>{{ row.action }}</b>
        <span>{{ row.direction > 0 ? '+' : '' }}{{ row.direction.toFixed(2) }}</span>
      </button>
    </div>
    <div class="summary" aria-live="polite" aria-atomic="true">
      <div class="kv">按这个顺序抽到的概率 <b class="probability">{{ result.numerator }}/256</b></div>
      <div class="kv">四个方向的平均值 <b class="mean">{{ result.mean.toFixed(3) }}</b></div>
      <div class="kv">更新后选 A 的概率 <b class="next">{{ (result.updated * 100).toFixed(2) }}%</b></div>
      <div class="decision">学习率取 0.1。更新一次以后，选 A 的概率比原来<strong>{{ result.mean > 0 ? '高' : '低' }}</strong>。</div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.draws { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:.45em; margin:.7em 0; }
.draws button { display:grid; justify-items:center; gap:.2em; padding:.55em .1em; min-height:44px; }
.draws button[aria-pressed=true] { border-color:var(--mark); background:var(--vp-c-brand-soft); }
.draws b, .next, .decision strong { color:var(--mark); }
.draws b { font-size:1.18em; }
.summary { padding:.75em; background:var(--tint); border-radius:.6em; }
.decision { border-top:1px solid var(--vp-c-divider); margin-top:.5em; padding-top:.5em; }
@container (max-width: 19em) { .draws { grid-template-columns:repeat(2,minmax(0,1fr)); } }
</style>
