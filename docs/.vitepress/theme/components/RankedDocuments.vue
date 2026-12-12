<script setup>
import { computed, ref } from 'vue'
import rankings from '../data/ranked-documents.json'

const collection = ref('MED')
const query = ref(1)
const dimensions = ref(100)
const depth = ref(10)
const cases = computed(() => rankings[collection.value])
const current = computed(() => cases.value[query.value - 1])

function changeCollection(event) {
  query.value = 1
  collection.value = event.target.value
}

function hits(order, relevant) {
  return order.slice(0, depth.value).filter(id => relevant.includes(id))
}

const left = computed(() => current.value.order.term.slice(0, depth.value))
const right = computed(() => current.value.order[dimensions.value].slice(0, depth.value))
const before = computed(() => hits(left.value, current.value.matched))
const after = computed(() => hits(right.value, current.value.matched))
const changes = computed(() => [
  ['两边都有', after.value.filter(id => before.value.includes(id))],
  ['投影后新增', after.value.filter(id => !before.value.includes(id))],
  ['投影后少了', before.value.filter(id => !after.value.includes(id))]
])
const summary = computed(() => {
  let improved = 0
  let declined = 0
  let changed = 0
  for (const row of cases.value) {
    const baseline = hits(row.order.term, row.matched)
    const projected = hits(row.order[dimensions.value], row.matched)
    if (projected.length > baseline.length) improved++
    else if (projected.length < baseline.length) declined++
    else if (projected.some(id => !baseline.includes(id))) changed++
  }
  return { improved, declined, changed, tied: cases.value.length - improved - declined }
})
</script>

<template>
  <section class="ranked-documents" aria-label="逐题对比两份检索榜单">
    <div class="options">
      <label>集合
        <select :value="collection" @change="changeCollection">
          <option>MED</option>
          <option>CISI</option>
        </select>
      </label>
      <label>题号
        <select v-model.number="query">
          <option v-for="id in cases.length" :key="id" :value="id">{{ id }}</option>
        </select>
      </label>
      <label>维数
        <select v-model.number="dimensions">
          <option v-for="k in [10, 20, 50, 100]" :key="k" :value="k">{{ k }}</option>
        </select>
      </label>
    </div>
    <label class="depth">
      查看前几名
      <input v-model.number="depth" type="range" min="1" max="10" step="1" aria-label="查看前几名">
      <output>{{ depth }}</output>
    </label>
    <p class="legend">表内数字是文档编号。✓ 表示该题的已标相关文档。</p>
    <table aria-label="两种方法每个名次的文档编号">
      <thead>
        <tr><th scope="col">名次</th><th scope="col">词频</th><th scope="col">{{ dimensions }} 维</th></tr>
      </thead>
      <tbody>
        <tr v-for="(id, index) in left" :key="index">
          <th scope="row">{{ index + 1 }}</th>
          <td v-for="(doc, column) in [id, right[index]]" :key="column" :class="{hit:current.matched.includes(doc)}">
            {{ doc }}<span v-if="current.matched.includes(doc)" aria-label="已标相关"> ✓</span>
          </td>
        </tr>
      </tbody>
    </table>
    <div aria-live="polite" aria-atomic="true" class="answer">
      <p>全库已标相关 {{ current.positives }} 篇。前 {{ depth }} 名中，词频命中 {{ before.length }} 篇，投影命中 {{ after.length }} 篇。</p>
      <dl>
        <div v-for="[name, ids] in changes" :key="name">
          <dt>{{ name }}</dt>
          <dd>{{ ids.length ? ids.join('、') : '无' }}</dd>
        </div>
      </dl>
      <p class="all-queries">在 {{ collection }} 的 {{ cases.length }} 道题里，投影后命中数增加的有 {{ summary.improved }} 题，减少的有 {{ summary.declined }} 题。持平的 {{ summary.tied }} 题中，有 {{ summary.changed }} 题换了命中编号。</p>
    </div>
  </section>
</template>

<style scoped>
.ranked-documents {
  margin: 1.4rem 0;
  padding: 1rem 0;
  border-block: 1px solid var(--vp-c-divider);
  font-variant-numeric: tabular-nums;
}
.options { display: grid; grid-template-columns: 1.2fr 1fr 1fr; gap: .45rem; }
.options label { min-width: 0; font-size: .9em; }
select {
  display: block;
  width: 100%;
  font-size: 1rem;
  padding: .35rem;
  height: 2.65rem;
  border: 1px solid var(--vp-c-divider);
  border-radius: 6px;
  color: var(--vp-c-text-1);
  background-color: var(--vp-c-bg);
  appearance: auto;
}
.depth { display: flex; align-items: center; gap: .8em; margin: .65rem 0; }
.depth input { flex: 1; min-width: 0; height: 2.5rem; accent-color: var(--vp-c-brand-1); }
.depth output { text-align: right; min-width: 1.5em; font-weight: 600; }
input:focus-visible, select:focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 1px; }
.ranked-documents p { margin: .55rem 0; }
.legend, .all-queries { font-size: .92em; color: var(--vp-c-text-2); }
.ranked-documents table { display: table; width: 100%; table-layout: fixed; margin: .6rem 0; }
.ranked-documents :is(th,td) { padding: .2em; text-align: center; font-size: .94em; }
.ranked-documents th:first-child { width: 22%; }
.ranked-documents tbody th { background: none; font-weight: 400; }
.hit { color: var(--vp-c-brand-1); font-weight: 600; }
dl { padding: .65em; background: var(--vp-c-bg-soft); border-radius: 6px; }
dl > div { display: grid; grid-template-columns: 5.5em 1fr; gap: .5em; padding: .2em 0; }
dt { font-weight: 600; }
dd { margin: 0; overflow-wrap: anywhere; }
</style>
