<script setup>
import { computed, ref } from 'vue'
import { xorWeights } from '../utils/xor-weights.mjs'

const doubled = ref(false)
const transposed = ref(false)
const active = ref(3)
const result = computed(()=>xorWeights(doubled.value, transposed.value))
const row = computed(()=>result.value.rows[active.value])
const show = xs => '[' + xs.join(', ') + ']'
</script>

<template>
  <section class="xor-weights" aria-label="转置会改变提醒吗">
    <div class="switches" role="group" aria-label="选择两层权重">
      <button type="button" :aria-pressed="!doubled" @click="doubled=false">原始权重</button>
      <button type="button" :aria-pressed="doubled" @click="doubled=true">第二列翻倍</button>
    </div>
    <div class="switches" role="group" aria-label="第一层相乘方向">
      <button type="button" :aria-pressed="!transposed" @click="transposed=false">按原方向乘</button>
      <button type="button" :aria-pressed="transposed" @click="transposed=true">转置后再乘</button>
    </div>
    <div class="weights">
      <div>第一层实际用的矩阵
        <div class="matrix"><b v-for="(x,i) in result.W.flat()" :key="i">{{ x }}</b></div>
      </div>
      <div>输出权重<b>{{ show(result.out) }}</b>偏置 −1</div>
    </div>
    <div>点选一组输入，查看分数怎么算出来。</div>
    <div class="cases" role="group" aria-label="选择输入">
      <button v-for="(r,i) of result.rows" :key="i" type="button" :aria-pressed="active===i"
        :class="{wrong:!r.correct}" @click="active=i">
        <span>{{ r.input.join(', ') }}</span><strong>{{ r.z }}</strong>
        <span>{{ r.correct ? '判对' : '判错' }}</span>
      </button>
    </div>
    <div class="trace" role="status" aria-atomic="true">
      <div>输入 <span>{{ show(row.input) }}</span> 乘出 <span>{{ show(row.raw) }}</span>，经过 ReLU 留下 <span>{{ show(row.hidden) }}</span>。</div>
      <strong>{{ row.hidden[0] }} × {{ result.out[0] }} + {{ row.hidden[1] }} × {{ result.out[1] }} − 1 = {{ row.z }}</strong>
      <div>按分数大于等于 0 的规则，模型{{ row.z>=0 ? '会' : '不会' }}提醒。
        {{ row.correct ? '这条判对了。' : '两个标记相同，多报了一次。' }}</div>
    </div>
  </section>
</template>

<style scoped>
.xor-weights { margin:24px 0; padding:clamp(10px,3%,20px); border:1px solid var(--vp-c-divider); border-radius:12px; line-height:1.55; font-variant-numeric:tabular-nums; container-type:inline-size; }
.switches, .cases, .weights { display:grid; gap:6px; grid-template-columns:repeat(2, minmax(0,1fr)); margin:6px 0; }
button { min-height:44px; border:1px solid var(--vp-c-divider); border-radius:8px; padding:6px 3px; line-height:1.4; font-size:.92em; }
button:is(:hover,[aria-pressed="true"]) { border-color:var(--vp-c-brand-1); }
button[aria-pressed="true"] { background:var(--vp-c-brand-soft); box-shadow:inset 0 0 0 1px var(--vp-c-brand-1); }
button:focus-visible { outline:2px solid var(--vp-c-brand-1); outline-offset:2px; }
.weights { grid-template-columns:1.35fr 1fr; margin:16px 0; font-size:.9em; text-align:center; }
.weights>div { display:grid; align-content:center; justify-items:center; gap:5px; }
.matrix { display:grid; grid-template-columns:repeat(2,2em); border-inline:2px solid var(--vp-c-text-2); border-radius:5px; }
.cases { grid-template-columns:repeat(4,minmax(0,1fr)); margin:10px 0 16px; }
.cases button { display:grid; justify-items:center; gap:4px; }
.cases strong { font-size:1.25em; }
.wrong { background:var(--vp-c-warning-soft); color:var(--vp-c-warning-1); }
button.wrong[aria-pressed="true"] { background:var(--vp-c-warning-soft); }
.trace { display:grid; gap:6px; padding:12px; background:var(--vp-c-bg-soft); border-radius:8px; overflow-wrap:anywhere; }
.trace span { white-space:nowrap; }
@container (max-width: 15em) {
  .cases { grid-template-columns:repeat(2,minmax(0,1fr)); }
  .switches button { font-size:.86em; }
}
</style>
