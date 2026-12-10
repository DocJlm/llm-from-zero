<script setup>
import { computed, ref, useId } from 'vue'

// Lab21's three encoded documents, including its own BOS and EOS.
const documents = [[260,257,256], [260,258,65,256], [260,230,136,145,229,173,166,257,256]]
const stream = documents.flatMap((ids, doc) => ids.map(id => ({ id, doc })))
const width = ref(4)
const lookback = ref(0)
const keepTail = ref(true)
const input = ref(12)
const uid = useId()
const pairs = computed(() => {
  const last = stream.length - 1
  const end = keepTail.value ? last : last - last % width.value
  return stream.slice(0, last).map((token, pos) => {
    const start = Math.floor(pos / width.value) * width.value
    const contextStart = Math.max(0, start - lookback.value)
    const sameDoc = stream.slice(0, pos + 1).map((item, j) => item.doc === token.doc ? j : -1).filter(j => j >= 0)
    const kept = pos < end
    const crossing = token.doc !== stream[pos + 1].doc
    const visible = kept ? sameDoc.filter(j => j >= contextStart) : []
    return { kept, crossing, scored: kept && !crossing, visible, lost: sameDoc.length - visible.length }
  })
})
const row = computed(() => pairs.value[input.value])
const count = computed(() => pairs.value.filter(r => r.scored).length)
const shortContext = computed(() => pairs.value.filter(r => r.scored && r.lost > 0).length)
</script>

<template>
  <section class="block-reader" aria-label="逐位置查看右移目标">
    <div class="settings">
      <label>每块新位置数
        <select v-model.number="width"><option v-for="n in [1,4,5,15,16]" :key="n" :value="n">{{ n }}</option></select>
      </label>
      <label>向前多带的位置数
        <select v-model.number="lookback"><option v-for="n in [0,1,2,7,16]" :key="n" :value="n">{{ n }}</option></select>
      </label>
      <label class="check"><input v-model="keepTail" type="checkbox" />保留尾块</label>
    </div>
    <label :for="uid">观察输入位置 <strong>{{ input }}</strong></label>
    <input :id="uid" v-model.number="input" class="slider" type="range" min="0" :max="stream.length - 2" />
    <figure>
      <div class="flow" aria-hidden="true">
        <div v-for="(t, j) in stream" :key="j"
             :class="{ visible: row.visible.includes(j), target: j === input+1, here: j === input }">
          <small>{{ j }}</small><b>{{ t.id }}</b>
        </div>
      </div>
      <figcaption>每格上方是位置，下方是编号。填色格是当前计算能读到的输入，底线标出正在看的位置，方框标出右邻的候选目标。</figcaption>
    </figure>
    <dl aria-live="polite">
      <div><dt>从位置 {{ input }} 预测位置 {{ input + 1 }}</dt><dd>{{ !row.kept ? '尾块已丢弃' : row.crossing ? '跨文档，忽略' : '计分，目标编号 ' + stream[input+1].id }}</dd></div>
      <div><dt>可见的同篇输入位置</dt><dd>{{ row.visible.length ? row.visible.join('、') : '无' }}</dd></div>
      <div><dt>全流计分目标</dt><dd>{{ count }} 个</dd></div>
      <div><dt>其中缺少同篇前文</dt><dd>{{ shortContext }} 个</dd></div>
    </dl>
  </section>
</template>

<style scoped>
.block-reader { --ink: #215d50; --tint: #d8ebe2; --mark: #923d1b; margin: 1em 0; padding: 1em;
  border: 1px solid var(--vp-c-divider); border-radius: 8px; background: var(--vp-c-bg-soft); }
:global(.dark .block-reader) { --ink: #a6dcc5; --tint: #24483a; --mark: #ffbf9c; }
.settings { display: flex; flex-wrap: wrap; align-items: end; gap: .8em 1.1em; margin-bottom: 1em; }
.settings label { display: grid; gap: .2em; font-size: .9em; }
.settings .check { display: flex; align-items: center; gap: .4em; min-height: 32px; }
select { padding: .2em .65em; color: var(--vp-c-text-1); background: var(--vp-c-bg);
  border: 1px solid var(--vp-c-text-2); border-radius: 4px; font: inherit; }
.slider { width: 100%; min-height: 32px; }
input { accent-color: var(--ink); } input:focus-visible, select:focus-visible { outline: 2px solid var(--ink); outline-offset: 2px; }
figure { margin: .4em 0 1em; }
.flow { display: grid; grid-template-columns: repeat(8,minmax(0,1fr)); gap: 3px; }
.flow div { text-align: center; border: 2px solid transparent; background: var(--vp-c-bg); padding: .15em 0;
  line-height: 1.25; font-variant-numeric: tabular-nums; }
.flow small, .flow b { display: block; }
.flow small { color: var(--vp-c-text-2); font-size: .72em; }
.flow .visible { background: var(--tint); color: var(--ink); }
.flow .here { border-bottom-color: var(--ink); }
.flow .target { border-color: var(--mark); }
figcaption { margin-top: .45em; font-size: .83em; color: var(--vp-c-text-2); line-height: 1.5; }
dl { margin: 0; } dl div { display: flex; gap: .2em .8em; justify-content: space-between; flex-wrap: wrap;
  padding: .3em 0; border-top: 1px solid var(--vp-c-divider); }
dd { margin: 0; color: var(--ink); font-weight: 600; overflow-wrap: anywhere; }
@media (max-width: 540px) { .flow { grid-template-columns: repeat(4,minmax(0,1fr)); } }
</style>
