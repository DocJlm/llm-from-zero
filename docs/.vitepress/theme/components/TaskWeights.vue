<script setup>
import { computed, ref } from 'vue'
import { scorePaper, percentage, totalUnits, weightTicks } from '../utils/task-weights.mjs'

const presets = [[20, '任务等权'], [24, 'T1 占四成'], [30, '逐题等权']]
const tick = ref(30)
const missing = ref(false)
const scores = computed(() => scorePaper(tick.value, missing.value))
const span = units => ({ width: units * 100 / totalUnits + '%' })
const reason = computed(() => {
  if (missing.value) {
    if (!scores.value.weights[2]) return 'T3 权重为零，这时只看直接问答。'
    if (scores.value.verdict === '甲领先') return '即使甲在 T3 一题没过、乙三题全过，甲仍领先。最终分数还要等 T3。'
    return '斜线表示 T3 从零题到三题通过时，分数还能增加的范围。两条范围有重叠。'
  }
  if (tick.value === 24) return '甲在 T1 多得的 20 个百分点，刚好抵消它在另外两类各少得的 10 个百分点。'
  return tick.value > 24
    ? '甲答对了全部六道直接问答。降低这类题的权重，看看乙什么时候追上来。'
    : '乙在错误诊断和根据记录回答上各多答对一题。提高直接问答的权重，再看看名次。'
})
</script>

<template>
  <section class="study paper-weights" aria-label="十二道题的权重和名次">
    <div class="presets" role="group" aria-label="选择权重">
      <button v-for="[value, label] of presets" :key="value" type="button"
              :aria-pressed="tick === value" @click="tick = value">{{ label }}</button>
    </div>
    <div class="control">
      <label for="question-share" class="kv">
        <b>T1 直接问答的权重</b><strong>{{ percentage(scores.weights[0]) }}</strong>
      </label>
      <input id="question-share" v-model.number="tick" type="range" min="0" :max="weightTicks"
             step="1" :aria-valuetext="percentage(scores.weights[0])" aria-describedby="other-shares">
      <div class="ends quiet"><span>0%</span><span>100%</span></div>
    </div>
    <div id="other-shares" class="quiet">
      T2 错误诊断和 T3 根据记录回答各占 <b>{{ percentage(scores.weights[1]) }}</b>。
    </div>
    <label class="toggle">
      <input v-model="missing" type="checkbox">
      <span>假设 T3 的三道题未测</span>
    </label>
    <div class="scores" aria-live="polite" aria-atomic="true">
      <div v-for="row of scores.papers" :key="row.name" class="paper">
        <div class="kv"><b>方案{{ row.name }}</b><strong>{{ row.label }}</strong></div>
        <div class="track" aria-hidden="true">
          <span class="filled" :style="span(row.low)"></span>
          <span class="possible" :style="span(row.high-row.low)"></span>
        </div>
      </div>
      <div class="axis quiet" aria-hidden="true"><span>0%</span><span>50%</span><span>100%</span></div>
      <div class="result"><b>{{ scores.verdict }}</b><span>{{ reason }}</span></div>
    </div>
    <div class="quiet note">百分比最多显示两位小数。名次按未舍入的分数判断。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.paper-weights { --mark:#006657; --other:#a8411f; }
.dark .paper-weights { --mark:#75e1be; --other:#ffb38d; }
.presets { display:flex; flex-wrap:wrap; gap:.5em; }
.presets button { flex:1 0 auto; padding:.4em .48em; min-height:44px; }
.presets button[aria-pressed=true] {
  color:var(--vp-c-bg); background:var(--mark); border-color:var(--mark);
}
.control { margin-top:1.1em; }
.kv strong { font-size:1.18em; letter-spacing:-.018em; }
.control strong { color:var(--mark); }
input { accent-color:var(--mark); cursor:pointer; }
input:focus-visible { outline:2px solid var(--mark); outline-offset:3px; }
input[type=range] { display:block; width:100%; height:2.1em; margin:0; }
.ends, .axis { display:flex; justify-content:space-between; font-size:.82em; }
.ends { margin:-.22em 0 .5em; }
.toggle { display:flex; align-items:center; gap:.55em; cursor:pointer; padding:.55em 0; min-height:44px; }
.toggle input { width:1.08em; height:1.08em; flex:none; margin:0; }
.scores { border-top:1px solid var(--vp-c-divider); }
.paper { color:var(--mark); margin:.65em 0 0; }
.paper + .paper { color:var(--other); }
.track { display:flex; background:var(--vp-c-default-soft); height:.88em; position:relative; margin-top:.18em; }
.track::after { content:""; position:absolute; left:50%; height:100%; border-left:1px solid var(--vp-c-bg); }
.filled { background:currentColor; }
.possible { background:repeating-linear-gradient(-55deg,transparent 0 4px,currentColor 4px 6px); }
.axis { display:grid; grid-template-columns:repeat(3,1fr); margin-top:.3em; }
.axis span:nth-child(2) { text-align:center; }
.axis span:last-child { text-align:right; }
.result { display:grid; grid-template-columns:auto 1fr; align-items:baseline; gap:.2em .8em; }
.result b { font-size:1.05em; }
.note { margin-top:.6em; }
@container (max-width:27em) {
  .result { grid-template-columns:1fr; }
  .kv strong { font-size:1em; }
}
@media (forced-colors:active) {
  .filled { background:CanvasText; forced-color-adjust:none; }
  .possible { background:repeating-linear-gradient(-55deg,Canvas 0 4px,CanvasText 4px 6px); forced-color-adjust:none; }
  .presets button[aria-pressed=true] { outline:2px solid Highlight; }
}
@media (prefers-reduced-motion:no-preference) {
  .filled, .possible { transition:width .13s ease-out; }
}
</style>
