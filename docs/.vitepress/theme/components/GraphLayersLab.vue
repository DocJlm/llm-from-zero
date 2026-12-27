<script setup>
import { computed, ref, useId } from 'vue'
import { nodes, questions, scoreLayers } from '../utils/graph-layers.mjs'

const uid = useId()
const examples = [
  { name: '甲卷', answers: [['D', 'E'], ['D']] },
  { name: '乙卷', answers: [['B', 'D'], ['C', 'E']] },
  { name: '清空', answers: [[], []] }
]
const answers = ref([])
function select(example) {
  answers.value = example.answers.map(row => [...row])
}
select(examples[0])
const score = computed(() => scoreLayers(answers.value))
const percent = n => Number((100 * n).toFixed(1)) + '%'
const list = items => items.join('、') || '无'
</script>

<template>
  <section class="branch-lab layers" data-graph-layers :aria-labelledby="uid">
    <header><span>两道引用题</span><small>按最短路径分层</small></header>
    <h3 :id="uid">两份卷子都是 50%，谁答对了一整题？</h3>
    <div class="branch-actions" role="group" aria-label="载入答案">
      <button v-for="example in examples" :key="example.name" type="button"
        @click="select(example)">{{ example.name }}</button>
    </div>
    <div class="sheets">
      <fieldset v-for="(q, i) in questions" :key="q.title">
        <legend>{{ q.title }}</legend>
        <small>标准答案 {{ list(q.gold) }}</small>
        <div class="choices">
          <label v-for="node in nodes" :key="node">
            <input v-model="answers[i]" type="checkbox" :value="node" />
            <span>{{ node }}</span>
          </label>
        </div>
        <div class="detail">
          <b>F1　{{ 2 * score.rows[i].hits }}/{{ score.rows[i].count }} ≈ {{ percent(score.rows[i].f1) }}</b>
          <small>漏选 {{ list(score.rows[i].missed) }}　多选 {{ list(score.rows[i].extra) }}</small>
        </div>
      </fieldset>
    </div>
    <div class="totals" role="status" aria-atomic="true">
      <div><span>逐题平均 F1</span><strong>{{ percent(score.mean) }}</strong></div>
      <div><span>整题答对</span><strong>{{ score.exact }} / 2</strong></div>
      <div><span>汇总计数 F1</span><strong>{{ percent(score.pooled) }}</strong></div>
    </div>
    <p class="branch-note">逐题平均时，每题占一半。汇总时，先把两行的分子相加，再除以分母之和，得到
      <b>{{ 2 * score.correct }}/{{ score.total }}</b>。同一节点若选了两次，要分题判分。</p>
  </section>
</template>

<style scoped>
.sheets { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,15rem),1fr)); gap:.85rem; }
fieldset { min-width:0; margin:0; border:0; border-top:2px solid var(--vp-c-divider); padding:.65rem 0 0; }
legend { font-weight:700; font-size:1rem; padding-right:.5rem; }
small { display:block; color:var(--vp-c-text-2); font-size:.825rem; line-height:1.65; }
.choices { display:grid; grid-template-columns:repeat(5,1fr); gap:.32rem; margin:.65rem 0; }
.choices label { display:grid; justify-items:center; gap:.2rem; cursor:pointer; padding:.35rem 0; border-radius:6px;
  border:1px solid var(--vp-c-divider); background:var(--vp-c-bg); font-weight:600; }
.choices input { appearance:auto; width:16px; height:16px; margin:0; accent-color:var(--vp-c-brand-1); cursor:pointer; }
.choices label:has(:checked) { background:var(--vp-c-brand-soft); border-color:var(--vp-c-brand-1); }
.choices label:has(:focus-visible) { outline:3px solid var(--vp-c-brand-1); outline-offset:1px; }
.detail, .totals { font-variant-numeric:tabular-nums; }
.detail { font-size:.9rem; }
.totals { display:grid; grid-template-columns:repeat(3,1fr); gap:.4rem; margin-top:1rem;
  padding-top:.85rem; border-top:1px solid var(--vp-c-divider); }
.totals span { color:var(--vp-c-text-2); font-size:.84rem; }
.totals strong { display:block; font-size:1.4rem; line-height:1.5; }
.totals div:first-child strong { color:var(--vp-c-brand-1); }
.layers .branch-note { margin-bottom:0; }
@media (max-width:540px) {
  .totals { grid-template-columns:1fr; }
  .totals div { display:flex; align-items:center; flex-wrap:wrap; justify-content:space-between; }
  .totals strong { font-size:1.15rem; }
}
</style>
