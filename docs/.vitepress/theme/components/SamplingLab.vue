<script setup>
import { computed, ref, useId } from 'vue'
import { filterProbabilities, selectInterval } from '../utils/sampling.mjs'
const id = useId()
const temperature = ref(1), topK = ref(0), topP = ref(1), draw = ref(.62)
const names = ['A', 'B', 'C', 'D']
const stages = computed(() => filterProbabilities([.5, .25, .15, .1], temperature.value, topK.value, topP.value))
const selected = computed(() => selectInterval(stages.value.final, draw.value))
const percent = p => `${(100 * p).toFixed(2)}%`
const intervals = computed(() => { let start = 0; return stages.value.final.map(p => { const lower = start; start += p; return { lower, upper: start, p } }) })
function reset() { temperature.value = 1; topK.value = 0; topP.value = 1; draw.value = .62 }
</script>

<template>
  <section class="sampling-lab" :aria-labelledby="`${id}-title`">
    <h3 :id="`${id}-title`">动手改变这四个候选的概率</h3>
    <p>原分布固定为 50%、25%、15%、10%。下面依次处理温度、top-k、top-p；四个字母只是候选编号。</p>
    <div class="sampling-controls">
      <label>温度<select v-model.number="temperature"><option :value=".5">0.5</option><option :value="1">1</option><option :value="2">2</option></select></label>
      <label>Top-k<select v-model.number="topK"><option :value="0">不过滤</option><option v-for="n in 4" :key="n" :value="n">{{ n }}</option></select></label>
      <label>Top-p<select v-model.number="topP"><option :value="1">1 · 不过滤</option><option v-for="p in [.9, .75, .6, .5]" :key="p" :value="p">{{ p }}</option></select></label>
    </div>
    <div class="sampling-rows" aria-label="候选概率比较">
      <div class="sampling-row heading"><span>候选</span><span>原概率</span><span>处理后</span></div>
      <div v-for="(name, i) in names" :key="name" class="sampling-row" :class="{ chosen: selected === i }">
        <strong>{{ name }}</strong><span>{{ percent(stages.raw[i]) }}</span>
        <div class="probability"><span class="bar" :style="{ width: `${100 * stages.final[i]}%` }" aria-hidden="true"></span><span>{{ percent(stages.final[i]) }}</span></div>
      </div>
    </div>
    <label class="draw-control" :for="`${id}-draw`">指定一个抽签值：<output>{{ draw.toFixed(2) }}</output></label>
    <input :id="`${id}-draw`" v-model.number="draw" type="range" min="0" max=".99" step=".01" aria-label="指定抽签值" />
    <p class="sampling-result" role="status" aria-live="polite" aria-atomic="true">这次选中 <strong>{{ names[selected] }}</strong>。它的区间是 [{{ intervals[selected].lower.toFixed(4) }}, {{ intervals[selected].upper.toFixed(4) }})，左端包含，右端不包含。</p>
    <button type="button" @click="reset">恢复四项原分布</button>
    <p class="sampling-note">试试 top-k = 2、top-p = 0.6：重新归一化后，A 一项就够了。这里的抽签值由你指定；真实抽样会从 [0,1) 均匀取值。数值由公式计算，没有加载模型或更新参数。</p>
  </section>
</template>

<style scoped>
.sampling-lab { border: 1px solid var(--vp-c-divider); border-radius: 12px; padding: 20px; margin: 28px 0; background: var(--vp-c-bg-soft); }
.sampling-lab h3 { margin: 0 0 12px; font-size: 19px; }
.sampling-lab p { font-size: 14px; line-height: 1.8; }
.sampling-controls { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; margin: 20px 0; }
.sampling-controls label { font-size: 13px; font-weight: 600; }
.sampling-controls select { display: block; width: 100%; border: 1px solid var(--vp-c-divider); border-radius: 6px; padding: 7px; margin-top: 5px; background: var(--vp-c-bg); color: var(--vp-c-text-1); }
.sampling-row { display: grid; grid-template-columns: 45px 80px minmax(0, 1fr); align-items: center; gap: 8px; padding: 9px 8px; border-bottom: 1px solid var(--vp-c-divider); font-size: 14px; font-variant-numeric: tabular-nums; }
.sampling-row.heading { color: var(--vp-c-text-2); font-size: 12px; }
.sampling-row.chosen { outline: 2px solid var(--vp-c-brand-1); outline-offset: -2px; }
.probability { position: relative; padding: 3px 6px; overflow: hidden; }
.probability .bar { position: absolute; inset: 0 auto 0 0; background: var(--vp-c-brand-soft); }
.probability span:last-child { position: relative; }
.draw-control { display: block; margin-top: 20px; font-size: 14px; }
.sampling-lab input[type=range] { width: 100%; margin: 14px 0; accent-color: var(--vp-c-brand-1); }
.sampling-result { min-height: 50px; }
.sampling-lab button { border: 1px solid var(--vp-c-divider); background: var(--vp-c-bg); padding: 8px 14px; border-radius: 6px; font-size: 13px; cursor: pointer; }
.sampling-note { color: var(--vp-c-text-2); margin-bottom: 0; }
@media (max-width: 480px) { .sampling-lab { padding: 14px; } .sampling-controls { gap: 7px; } .sampling-row { grid-template-columns: 34px 67px minmax(0, 1fr); gap: 5px; padding-inline: 5px; } }
</style>
