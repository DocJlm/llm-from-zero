<script setup>
import { computed, ref } from 'vue'
import { depths, pairedPageHits } from '../utils/paired-page-hits.mjs'

const depth = ref(3)
const shared = ref(pairedPageHits(3).high)
const result = computed(() => pairedPageHits(depth.value, shared.value))
const parts = computed(() => [
  ['both', '两表都命中', result.value.both],
  ['method', '仅方法表命中', result.value.methodOnly],
  ['length', '仅长度表命中', result.value.lengthOnly],
  ['neither', '两表都没命中', result.value.neither]
])
function choose(k) {
  depth.value = k
  shared.value = pairedPageHits(k).high
}
</script>

<template>
  <section class="paired-hits" aria-label="两张检索表的命中分布">
    <div role="group" aria-label="每题查看多少条检索结果" class="choices">
      <button v-for="k in depths" :key="k" type="button" :aria-pressed="k === depth" @click="choose(k)">
        前 {{ k }} 条
      </button>
    </div>
    <div class="recorded">记录中的命中数　方法表 <b>{{ result.method }}</b> 题，长度表 <b>{{ result.length }}</b> 题</div>
    <label>
      假设两表都命中的有 <strong>{{ shared }}</strong> 题
      <input :key="depth" type="range" :min="result.low" :max="result.high" step="1" v-model.number="shared"
             aria-label="两表共同命中的题数" :aria-valuetext="shared + ' 题'">
    </label>
    <div class="choices">
      <button type="button" @click="shared = result.low">最少 {{ result.low }} 题</button>
      <button type="button" @click="shared = result.high">最多 {{ result.high }} 题</button>
    </div>
    <div class="dots" aria-hidden="true">
      <template v-for="[key, label, n] in parts" :key="key">
        <i v-for="i in n" :key="i" :class="key"></i>
      </template>
    </div>
    <small>每格代表一题。为便于数数，按结果分组排放。原表未公布每道题的结果。</small>
    <div class="legend">
      <div v-for="[key, label, n] in parts" :key="key">
        <i :class="key" aria-hidden="true"></i><span>{{ label }}</span><b>{{ n }}</b>
      </div>
    </div>
    <div class="reading" role="status" aria-atomic="true">
      <div>总数相差 <b>{{ result.length }} − {{ result.method }} = {{ result.gap }}</b> 题</div>
      <div>逐题不同 <b>{{ result.methodOnly }} + {{ result.lengthOnly }} = {{ result.different }}</b> 题</div>
    </div>
  </section>
</template>

<style scoped>
.paired-hits {
  margin: 1.5rem 0;
  padding: 1rem;
  border-radius: 12px;
  border: 1px solid var(--vp-c-divider);
  background: var(--vp-c-bg-soft);
  line-height: 1.55;
  font-variant-numeric: tabular-nums;
}
.choices { display: flex; gap: .4rem; flex-wrap: wrap; }
.choices button {
  flex: 1 0 4.3em;
  padding: .35rem .15rem;
  min-height: 44px;
  background: var(--vp-c-bg);
  border: 1px solid var(--vp-c-divider);
  border-radius: .5rem;
  font-size: .9em;
}
.choices button[aria-pressed=true] {
  background: var(--vp-c-brand-soft);
  color: var(--vp-c-brand-1);
  font-weight: 700;
  border-color: currentColor;
}
.choices button:focus-visible, input:focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
.recorded { margin: 1rem 0; padding-bottom: .75rem; border-bottom: 1px solid var(--vp-c-divider); }
label, input { display: block; width: 100%; }
input { min-height: 44px; accent-color: var(--vp-c-brand-1); }
.dots { display: grid; grid-template-columns: repeat(22, minmax(0, 1fr)); gap: 4px; margin: 1rem 0 .5rem; }
.paired-hits i { display: block; aspect-ratio: 1; border-radius: 3px; }
.both { background: #40877c; }
.paired-hits i.method { background: #ba7130; border-radius: 50%; }
.length { background: #7475cc; border: 2px solid var(--vp-c-bg-soft); outline: 1px solid #7475cc; outline-offset: -1px; }
.neither { border: 1px dashed var(--vp-c-text-2); }
small { display: block; color: var(--vp-c-text-2); font-size: .85em; }
.legend { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 12em), 1fr)); gap: .35rem 1rem; margin: 1rem 0; }
.legend > div { display: flex; gap: .55rem; align-items: center; }
.legend i { width: .85em; flex-shrink: 0; }
.legend b { margin-left: auto; }
.reading { padding-top: .75rem; border-top: 1px solid var(--vp-c-divider); }
.reading b { display: inline-block; }
@media (max-width: 560px) {
  .dots { grid-template-columns: repeat(11, minmax(0,1fr)); }
  .choices button { flex-basis: 40%; }
}
</style>
