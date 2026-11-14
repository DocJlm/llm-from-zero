<script setup>
import { computed, ref } from 'vue'
import cards from '../../../../labs/182-catalog-neighbors/cards.json'

const { training, evaluation } = cards
const thresholds = ['0','1/14','1/7','13/84','1/6','11/60','1/5','4/15','1/3','7/15','3/5','27/40','3/4','7/8','1']
const threshold = ref('3/5')
const selected = ref('E04')

function comparisons(card) {
  return training.map(item => {
    const left = new Set(card.words), right = new Set(item.words)
    const common = [...left].filter(word => right.has(word))
    return {item, common, hits:common.length, total:new Set([...left,...right]).size}
  }).sort((a,b) => b.hits*a.total - a.hits*b.total || a.item.id.localeCompare(b.item.id))
}
const ordered = evaluation.map(comparisons)
const state = computed(() => {
  const [n, d=1] = threshold.value.split('/').map(Number)
  const neighbors = ordered.map(list => list.filter(v => v.hits*d >= n*v.total))
  const removed = new Set(neighbors.flat().map(v => v.item.id))
  const rows = evaluation.map((card,i) => ({
    card, neighbors:neighbors[i], list:ordered[i], before:ordered[i][0],
    after:ordered[i].find(v => !removed.has(v.item.id))
  }))
  return {removed, rows}
})
const current = computed(() => state.value.rows.find(r => r.card.id===selected.value))
const groups = computed(() => {
  const rows=state.value.rows
  return [['原库有近邻',rows.filter(r=>r.neighbors.length)], ['原库无近邻',rows.filter(r=>!r.neighbors.length)], ['全部考核卡',rows]]
    .map(([name,items])=>({name,total:items.length,before:correct(items,'before'),after:correct(items,'after')}))
})
function correct(rows, field) {
  return rows.filter(r=>r[field]?.item.shelf===r.card.shelf).length
}
const phases = [{key:'before',name:'用完整练习库'}, {key:'after',name:'用删减练习库'}]
const removedIds = computed(()=>training.filter(t=>state.value.removed.has(t.id)).map(t=>t.id))
</script>

<template>
  <section class="neighbors-lab" aria-label="书架近邻实验">
    <div class="neighbor-picks">
      <label>相似度阈值<select v-model="threshold"><option v-for="q in thresholds" :key="q">{{ q }}</option></select></label>
      <label>查看考核卡<select v-model="selected"><option v-for="e in evaluation" :key="e.id" :value="e.id">{{ e.id }} · {{ e.words.slice(0,2).join(' / ') }}</option></select></label>
    </div>
    <p class="neighbor-removed">全库移除 {{ removedIds.length }} 张练习卡：{{ removedIds.join('、') || '无' }}。</p>
    <div class="neighbor-card">
      <strong>{{ current.card.id }} 的词</strong>
      <span v-for="word in current.card.words" :key="word">{{ word }}</span>
    </div>
    <p class="neighbor-near">完整练习库中达到阈值的卡：{{ current.neighbors.map(v=>v.item.id).sort().join('、') || '无' }}。</p>
    <div class="neighbor-answers" aria-live="polite">
      <div v-for="phase in phases" :key="phase.key" class="neighbor-answer">
        <strong>{{ phase.name }}</strong>
        <template v-if="current[phase.key]">
          <p>{{ current[phase.key].item.id }} → {{ current[phase.key].item.shelf }}</p>
          <small>共同词 {{ current[phase.key].hits }} 个，合并去重 {{ current[phase.key].total }} 个。</small>
        </template>
        <p v-else>练习库为空，交空答案。</p>
      </div>
    </div>
    <p class="neighbor-gold">揭开架名：{{ current.card.shelf }}。删减后{{ current.after?.item.shelf===current.card.shelf ? '答对' : '答错' }}。</p>
    <table class="neighbor-scores"><caption>答对数 / 本组题数</caption>
      <thead><tr><th scope="col">考核卡分组</th><th scope="col">完整库</th><th scope="col">删减库</th></tr></thead>
      <tbody><tr v-for="g in groups" :key="g.name"><th scope="row">{{ g.name }}</th><td>{{ g.total ? g.before+'/'+g.total : '无题' }}</td><td>{{ g.total ? g.after+'/'+g.total : '无题' }}</td></tr></tbody>
    </table>
    <details><summary>逐张核对练习库中的词</summary>
      <ol class="neighbor-list">
        <li v-for="v in current.list" :key="v.item.id">
          <strong>{{ v.item.id }} · {{ v.item.shelf }}</strong>
          <span>{{ v.item.words.join('、') }}</span>
          <small>交集：{{ v.common.join('、') || '无' }}。相似度 {{ v.hits }}/{{ v.total }}，{{ state.removed.has(v.item.id) ? '移除' : '保留' }}。</small>
        </li>
      </ol>
    </details>
  </section>
</template>

<style scoped>
.neighbors-lab { padding:clamp(.7rem,2.4vw,1.35rem); border:1px solid var(--vp-c-divider); border-radius:.5rem; }
.neighbor-picks,.neighbor-answers { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,11rem),1fr)); gap:.75rem; }
.neighbor-picks label { display:grid; gap:.2em; font-weight:600; }
.neighbor-picks select { appearance:auto; width:100%; padding:.25em; border:1px solid var(--vp-c-divider); border-radius:.25rem; background:var(--vp-c-bg); font:inherit; }
.neighbor-card { display:flex; align-items:baseline; flex-wrap:wrap; gap:.4em; padding:.6rem 0; border-block:1px solid var(--vp-c-divider); }
.neighbor-card span { padding:.05em .35em; border-radius:.2em; background:var(--vp-c-brand-soft); }
.neighbor-answer { padding:.6rem; border-left:3px solid var(--vp-c-brand-1); background:var(--vp-c-bg-soft); }
.neighbor-answer p { margin:.3em 0; }
.neighbors-lab small { color:var(--vp-c-text-2); }
.neighbors-lab .neighbor-scores { display:table; width:100%; font-size:.91em; }
.neighbor-scores caption,.neighbor-scores th { text-align:start; }
.neighbors-lab .neighbor-scores :is(th,td) { min-width:0; padding:.3em; }
.neighbor-scores td { font-variant-numeric:tabular-nums; white-space:nowrap; }
.neighbor-list { padding-inline-start:1.4em; }
.neighbor-list :is(span,small) { display:block; }
.neighbor-list li { padding:.25em 0; }
</style>
