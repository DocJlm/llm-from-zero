<script setup>
import { computed, ref } from 'vue'
import { schedule } from '../utils/batch-versions.mjs'

const overlap = ref(true)
const refresh = ref(1)
const update = ref(12)
const result = computed(() => schedule(overlap.value, refresh.value, update.value))
const modes = ['更新后再生成', '边更新边生成']
function interval(start, end) {
  const percent = value => (100 * value / result.value.seconds) + '%'
  return { left: percent(start), width: percent(end - start) }
}
function reset() {
  overlap.value = true
  refresh.value = 1
  update.value = 12
}
</script>

<template>
  <section class="batch-clock" aria-label="五批回答的时间与版本">
    <div class="switches">
      <div role="group" aria-label="阶段安排">
        <span>阶段安排</span>
        <div>
          <button v-for="(label,i) in modes" :key="label" type="button"
            :aria-pressed="overlap === Boolean(i)" @click="overlap = Boolean(i)">{{ label }}</button>
        </div>
      </div>
      <div role="group" aria-label="取新权重的间隔">
        <span>取新权重</span>
        <div>
          <button v-for="n in [1,2,3]" :key="n" type="button"
            :aria-pressed="refresh === n" @click="refresh = n">{{ n === 1 ? '每批' : '每 ' + n + ' 批' }}</button>
        </div>
      </div>
      <div role="group" aria-label="每批更新用时">
        <span>每次更新</span>
        <div>
          <button v-for="n in [12,20,28]" :key="n" type="button"
            :aria-pressed="update === n" @click="update = n">{{ n }} 秒</button>
        </div>
      </div>
    </div>
    <div class="metrics" role="status" aria-atomic="true">
      <div><span>五批共用</span><strong>{{ result.seconds }} <small>秒</small></strong></div>
      <div><span>保留 {{ result.devices }} 卡</span><strong>{{ result.reserved }} <small>GPU 秒</small></strong></div>
      <div><span>最大版本差</span><strong>{{ result.maxGap }} <small>版</small></strong></div>
    </div>
    <div class="chronology">
      <div class="legend">
        <span><i class="produce" />生成和评分</span>
        <span><i class="queued" />排队</span>
        <span><i class="train" />更新</span>
      </div>
      <div class="ticks" aria-hidden="true"><span>0 秒</span><span>{{ result.seconds / 2 }}</span><span>{{ result.seconds }} 秒</span></div>
      <div v-for="row in result.rows" :key="row.number" class="batch" role="group" :aria-label="'第 ' + row.number + ' 批'">
        <div class="rail" aria-hidden="true">
          <i class="produce" :style="interval(row.start, row.ready)" />
          <i v-if="row.wait" class="queued" :style="interval(row.ready, row.train)" />
          <i class="train" :style="interval(row.train, row.end)" />
        </div>
        <div class="readout">
          <b>第 {{ row.number }} 批</b>
          <span>{{ row.renewed ? '取' : '沿用' }}第 {{ row.sampled }} 版</span>
          <span>更新前第 {{ row.current }} 版</span>
          <strong :class="{ stale: row.gap }">差 {{ row.gap }} 版</strong>
        </div>
        <div class="timing">
          <span>生成和评分 {{ row.start }}–{{ row.ready }} 秒</span>
          <span v-if="row.wait">排队 {{ row.wait }} 秒</span>
          <span>更新 {{ row.train }}–{{ row.end }} 秒</span>
        </div>
      </div>
    </div>
    <div class="foot">
      <span>按假设排程，每批开始时确定采样版本。</span>
      <button type="button" @click="reset">重置</button>
    </div>
  </section>
</template>

<style scoped>
.batch-clock {
  --line: var(--vp-c-divider);
  --ink: var(--vp-c-text-1);
  --muted: var(--vp-c-text-2);
  --gen: #08736b;
  --learn: #5951b3;
  --age: #944600;
  container-type: inline-size;
  margin: 1.5em 0;
  color: var(--ink);
  line-height: 1.5;
  background: var(--vp-c-bg);
  font-variant-numeric: tabular-nums;
  border: 1px solid var(--line);
  border-radius: 1em;
}
:global(.dark .batch-clock) { --gen: #61d4be; --learn: #b5a5ff; --age: #ffbc73; }
.switches, .chronology, .foot, .metrics { padding: 1em clamp(10px, 3.7cqi, 26px); }
.switches { display: grid; gap: .55em; }
.switches [role=group], .metrics, .legend, .ticks, .readout, .timing, .foot {
  display: flex; align-items: center; flex-wrap: wrap; gap: .2em 1.1em;
}
.switches [role=group], .metrics, .ticks, .foot { justify-content: space-between; }
.switches [role=group] > div { display: flex; gap: .36em; }
.switches span { font-weight: 600; font-size: .93em; }
.batch-clock button {
  padding: .45em .78em;
  min-height: 42px;
  border: 1px solid var(--line);
  border-radius: .5em;
  font: inherit;
  font-size: .88em;
  line-height: 1.25;
  font-weight: 600;
  color: var(--ink);
}
.batch-clock button:hover { border-color: var(--gen); }
.batch-clock button[aria-pressed=true] {
  color: var(--vp-c-bg);
  background: var(--gen);
  border-color: var(--gen);
}
.batch-clock button:focus-visible { outline: 3px solid var(--learn); outline-offset: 3px; }
.metrics { background: var(--vp-c-bg-soft); gap: .6em; }
.metrics span, .foot span, .timing, .ticks { font-size: .86em; color: var(--muted); }
.metrics strong { display: block; font-size: 1.55em; line-height: 1.3; }
.metrics small { font-size: .57em; font-weight: 500; }
.metrics > div:first-child strong { color: var(--gen); }
.metrics > div:last-child strong, .stale { color: var(--age); }
.legend, .readout { font-size: .91em; }
.legend span { display: inline-flex; align-items: center; gap: .38em; }
.legend i { width: 1em; height: .7em; border-radius: .15em; }
.ticks { margin-top: .8em; position: relative; }
.ticks span:nth-child(2) { position: absolute; left: 50%; transform: translateX(-50%); }
.batch { padding-top: .42em; }
.batch + .batch { margin-top: .48em; }
.rail { position: relative; height: .75em; background: var(--vp-c-bg-alt); border-radius: .21em; }
.rail::before { content: ''; position: absolute; left: 50%; height: 100%; border-left: 1px solid var(--line); }
.rail i { position: absolute; height: 100%; }
.produce { background: var(--gen); border-radius: .21em 0 0 .21em; }
.train { background: var(--learn); border-radius: 0 .21em .21em 0; }
.queued { background: repeating-linear-gradient(125deg, transparent 0 3px, var(--age) 3px 5px); }
.readout { margin: .33em 0 .14em; gap: .12em .9em; }
.readout strong { margin-left: auto; }
.foot { border-top: 1px solid var(--line); gap: .4em; }
.foot span { flex: 1 1 7em; }
@container (max-width: 28rem) {
  .switches [role=group] > div { flex: 1 1 100%; }
  .switches button { flex: 1; padding-inline: .1em; }
  .readout { display: grid; grid-template-columns: 1fr auto; gap: .15em .3em; }
  .readout > span:nth-child(2) { grid-row: 2; grid-column: 1; }
  .readout > span:nth-child(3) { grid-row: 2; grid-column: 2; }
  .timing, .legend { column-gap: .6em; }
  .metrics { font-size: clamp(14px, 4cqi, 18px); gap: .25em; }
  .metrics > div { white-space: nowrap; }
  .metrics strong { font-size: 1.28em; }
}
@container (max-width: 23rem) {
  .readout, .legend, .switches [role=group] > div { font-size: clamp(14px, 4.6cqi, 17px); }
  .switches button { font-size: 1em; }
}
</style>
