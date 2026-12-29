<script setup>
import { computed, ref } from 'vue'
import { formats, overlap } from '../utils/expert-overlap.mjs'

const model = ref('Nano')
const same = ref(6)
const result = computed(() => overlap(model.value, same.value))
const format = n => n.toLocaleString('en-US')
const rows = computed(() => [result.value.first, result.value.second])
const shared = computed(() => result.value.first.filter(id => result.value.second.includes(id)))
</script>

<template>
  <section class="overlap" aria-label="两个词元会用到几份专家权重">
    <div class="toolbar">
      <strong>只看一个专家层</strong>
      <div class="models" role="group" aria-label="专家尺寸">
        <button v-for="(_, name) in formats" :key="name" type="button"
          :aria-pressed="model === name" @click="model = name">{{ name }}</button>
      </div>
    </div>
    <div class="choices">
      <div v-for="(ids, index) in rows" :key="index" class="sequence">
        <div class="caption">词元{{ index === 0 ? '甲' : '乙' }}</div>
        <ol :aria-label="index === 0 ? '甲选的编号' : '乙选的编号'">
          <li v-for="id in ids" :key="id" :class="{ shared: shared.includes(id) }">{{ id }}</li>
        </ol>
      </div>
      <div class="legend">
        <span aria-hidden="true" class="marker"></span>两边都选中
        <span class="range">{{ shared.length ? shared.join('、') : '无' }}</span>
      </div>
      <label for="overlap-count">重复选中的专家数 <b>{{ same }}</b></label>
      <input id="overlap-count" v-model.number="same" type="range" min="0" max="10" step="1"
        :aria-valuetext="same + ' 个重合'">
      <div class="ends" aria-hidden="true"><span>0 · 完全不同</span><span>10 · 完全相同</span></div>
    </div>
    <div class="answer" role="status" aria-atomic="true">
      <div>{{ result.assignments }} 次选择，用到 <strong>{{ result.unique }}</strong> 份不同的专家权重</div>
      <div class="math">{{ result.unique }} × {{ format(result.packed + result.scales) }}
        = <strong>{{ format(result.bytes) }}</strong> 字节</div>
      <div class="note">每份含 {{ format(result.packed) }} 字节打包权重和 {{ format(result.scales) }} 字节缩放值。</div>
    </div>
  </section>
</template>

<style scoped>
.overlap {
  --chosen: #0c6559;
  --surface: #e5f4ee;
  --tile: var(--vp-c-bg-soft);
  margin: 1.25em 0;
  font-size: .94em;
  font-variant-numeric: tabular-nums;
  line-height: 1.65;
  color: var(--vp-c-text-1);
  border: 1px solid var(--vp-c-divider);
  border-radius: .65em;
  overflow-wrap: anywhere;
  container-type: inline-size;
}
.dark .overlap { --chosen: #82e3c6; --surface: #173a33; }
.toolbar, .ends, label { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: .4em; }
.toolbar, .answer { padding: .85em 1em; }
.toolbar { border-bottom: 1px solid var(--vp-c-divider); }
.models { display: flex; gap: .3em; }
button { background: var(--tile); border: 1px solid var(--vp-c-divider); border-radius: .4em; min-height: 2.5em; padding: .2em .85em; font: inherit; cursor: pointer; }
button:hover { border-color: var(--chosen); }
button[aria-pressed=true] { background: var(--chosen); color: var(--vp-c-bg); font-weight: 650; }
.choices { padding: 1em; }
.sequence { display: grid; grid-template-columns: 4em minmax(0,1fr); align-items: center; gap: .4em; }
.sequence + .sequence { margin-top: .5em; }
.overlap ol { padding: 0; margin: 0; list-style: none; display: grid; grid-template-columns: repeat(10,minmax(0,1fr)); gap: .22em; }
.overlap li { margin: 0; text-align: center; padding: .25em 0; background: var(--tile); border-radius: .22em; }
.overlap .shared, .marker { font-weight: 700; background: var(--surface); color: var(--chosen); box-shadow: inset 0 -3px var(--chosen); }
.legend, .ends, .note { color: var(--vp-c-text-2); font-size: .9em; }
.legend { margin: .75em 0 1em; }
.range { color: var(--chosen); margin-left: .4em; }
.marker { display: inline-block; height: .95em; width: 1.2em; margin-right: .35em; }
input { display: block; margin: 0; padding: 0; box-sizing: border-box; height: 2.35em; width: 100%; accent-color: var(--chosen); cursor: pointer; }
:is(button, input):focus-visible { outline: 2px solid var(--chosen); outline-offset: 3px; }
.answer { background: var(--surface); border-radius: 0 0 .65em .65em; }
.answer strong, label b { color: var(--chosen); font-size: 1.18em; }
.math { margin: .15em 0 .35em; }
@container (max-width: 30em) {
  .sequence { grid-template-columns: minmax(0,1fr); gap: .25em; }
  .overlap ol { grid-template-columns: repeat(5,minmax(0,1fr)); }
  .toolbar, .answer, .choices { padding: .75em; }
}
</style>
