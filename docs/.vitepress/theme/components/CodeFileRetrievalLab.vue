<script setup>
import { computed, ref } from 'vue'
import corpus from '../../../../labs/173-code-file-retrieval/fixtures.json'

const queryId = ref('count')
const width = ref(8)
const format = ref('binary')
const cutoff = ref(2)
const query = computed(() => corpus.queries.find(item => item.id === queryId.value))
const compactTitle = { amount: '计算总价', count: '统计件数', 'billing-and-display': '改总价和显示' }

function similarity(a, b) {
  const x = a.slice(0, width.value)
  const y = b.slice(0, width.value)
  if (format.value === 'binary') {
    return -x.filter((v, i) => (v > 0) !== (y[i] > 0)).length
  }
  const dot = x.reduce((sum, v, i) => sum + v * y[i], 0)
  return dot / (Math.hypot(...x) * Math.hypot(...y))
}

const chunks = computed(() => corpus.chunks.map(chunk => ({
  ...chunk, score: similarity(query.value.vector, chunk.vector)
})).sort((a, b) => b.score - a.score || a.id.localeCompare(b.id)))
const files = computed(() => [...new Set(chunks.value.map(chunk => chunk.file))])
const returned = computed(() => files.value.slice(0, cutoff.value))
const hits = computed(() => returned.value.filter(file => query.value.relevant.includes(file)).length)
const discount = rank => 1 / Math.log2(rank + 1)
const ndcg = computed(() => {
  const gain = returned.value.reduce((sum, file, i) =>
    sum + (query.value.relevant.includes(file) ? discount(i + 1) : 0), 0)
  const ideal = query.value.relevant.slice(0, cutoff.value).reduce((sum, _, i) => sum + discount(i + 1), 0)
  return gain / ideal
})
const bytes = computed(() => format.value === 'binary' ? width.value / 8 : width.value * 4)
</script>

<template>
  <section class="receipt-files" aria-label="小票文件检索实验">
    <div class="file-controls">
      <label>要改什么
        <select v-model="queryId"><option v-for="q in corpus.queries" :key="q.id" :value="q.id">{{ compactTitle[q.id] }}</option></select>
      </label>
      <label>保留的坐标数
        <select v-model.number="width"><option :value="8">前 8 维</option><option :value="16">全部 16 维</option></select>
      </label>
      <label>存储方式
        <select v-model="format"><option value="binary">只存正负号</option><option value="float32">存浮点坐标</option></select>
      </label>
      <label>看前几个文件
        <select v-model.number="cutoff"><option v-for="n in 3" :key="n" :value="n">{{ n }} 个文件</option></select>
      </label>
    </div>
    <p class="query-text">{{ query.text }}</p>
    <p class="ground-truth">人工标出的相关文件：{{ query.relevant.join('、') }}</p>
    <table>
      <caption>六个片段，按{{ format === 'binary' ? '负汉明距离' : '余弦相似度' }}从高到低排</caption>
      <thead><tr><th scope="col">片段</th><th scope="col">所属文件</th><th scope="col">得分</th></tr></thead>
      <tbody><tr v-for="chunk in chunks" :key="chunk.id">
        <th scope="row">{{ chunk.id }}</th><td>{{ chunk.file }}</td><td>{{ Number(chunk.score.toFixed(4)) }}</td>
      </tr></tbody>
    </table>
    <div class="file-result" aria-live="polite">
      <p>合并同名文件后，送回这 {{ cutoff }} 份：</p>
      <ol><li v-for="file in returned" :key="file">{{ file }} · {{ query.relevant.includes(file) ? '命中' : '无关' }}</li></ol>
      <p>找回 {{ hits }} / {{ query.relevant.length }} 份相关文件，NDCG@{{ cutoff }} 为 {{ ndcg.toFixed(3) }}。每个片段的向量占 {{ bytes }} 字节。</p>
    </div>
    <details><summary>查看六段代码和手写坐标</summary>
      <p>查询坐标：{{ query.vector.join(' ') }}</p>
      <p v-for="c in corpus.chunks" :key="c.id"><strong>{{ c.id }} · {{ c.file }}</strong><br><code>{{ c.text }}</code><br>{{ c.vector.join(' ') }}</p>
    </details>
  </section>
</template>

<style scoped>
.receipt-files { padding: 1rem; border: 1px solid var(--vp-c-divider); border-radius: .55rem; }
.file-controls { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 10rem), 1fr)); gap: .65rem 1rem; }
.file-controls label { display: grid; gap: .25rem; }
.file-controls select { max-width: 100%; font: inherit; color: inherit; background: var(--vp-c-bg); border: 1px solid var(--vp-c-divider); border-radius: .3rem; padding: .2em .4em; }
.receipt-files table { display: table; table-layout: fixed; width: 100%; }
.receipt-files caption { text-align: start; }
.receipt-files :is(th, td) { overflow-wrap: anywhere; padding: .25em; }
.receipt-files th:first-child { width: 20%; }
.receipt-files td:last-child, .receipt-files thead th:last-child { width: 27%; }
.file-result { border-inline-start: .2rem solid var(--vp-c-brand-1); padding-inline-start: .8rem; }
.receipt-files :is(p, li, code) { overflow-wrap: anywhere; }
.receipt-files code { white-space: normal; }
</style>
