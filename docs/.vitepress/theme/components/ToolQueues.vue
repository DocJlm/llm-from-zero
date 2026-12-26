<script setup>
import { ref, computed } from 'vue'
import { capacity, policies, queues } from '../utils/tool-queues.mjs'

const slots = ref(2)
const policy = ref('BCED')
const recheck = ref(5)
const result = computed(() => queues(slots.value, policy.value, recheck.value))
const queued = computed(() => result.value.rows.filter(row => row.queue))
const pct = minutes => (minutes / 26 * 100) + '%'
function reset() {
  slots.value = 2
  policy.value = 'BCED'
  recheck.value = 5
}
</script>

<template>
  <section class="queue-lab" aria-label="安排六步校对任务">
    <div class="q-top">
      <div><span>全部完成需要</span><strong>{{ result.finish }} <small>分钟</small></strong></div>
      <div><span>比单工位少等</span><strong>{{ result.work - result.finish }} <small>分钟</small></strong></div>
      <button class="reset" type="button" @click="reset">重置</button>
    </div>
    <div class="q-chart">
      <div class="q-line axis" aria-hidden="true">
        <span>步骤</span>
        <div class="rail"><span v-for="n in [0,5,10,15,20,25]" :key="n" :style="{left:pct(n)}">{{ n }}</span></div>
        <span>起止</span>
      </div>
      <div v-for="row in result.rows" :key="row.key" class="q-line job"
        :aria-label="row.key+' '+row.name+'，工位 '+row.slot+'，第 '+row.start+' 至 '+row.end+' 分钟，排队 '+row.queue+' 分钟'"
        role="group">
        <div><b>{{ row.key }}</b> {{ row.name }}</div>
        <div class="rail" aria-hidden="true">
          <i v-if="row.queue" class="delay" :style="{left:pct(row.ready),width:pct(row.queue)}" />
          <i class="running" :style="{left:pct(row.start),width:pct(row.end-row.start)}" />
        </div>
        <span>{{ row.start }}–{{ row.end }}</span>
      </div>
      <div class="key"><span><i class="running" />执行</span><span><i class="delay" />等工位</span><span>单位为分钟</span></div>
    </div>
    <div class="q-controls">
      <div class="choice" role="group" aria-label="可用工位数">
        <span>工位数</span>
        <div><button v-for="n in capacity" :key="n" type="button"
          :aria-pressed="slots === n" @click="slots = n">{{ n }}</button></div>
      </div>
      <div class="choice" role="group" aria-label="开工优先级">
        <span>优先级</span>
        <div><button v-for="p in policies" :key="p" type="button"
          :aria-pressed="policy === p" @click="policy = p">{{ p }}</button></div>
      </div>
      <label class="q-slider">
        <span>E 复算 <b>{{ recheck }} 分钟</b></span>
        <input v-model.number="recheck" type="range" min="1" max="9" step="1"
          aria-label="复算用时" :aria-valuetext="recheck + ' 分钟'" />
      </label>
    </div>
    <div class="analysis" role="status" aria-atomic="true">
      <div>{{ slots }} 个工位 · {{ policy }} · 用时 {{ result.finish }} 分钟</div>
      <span v-if="queued.length">{{ queued.map(r => r.key + ' 等了 ' + r.queue + ' 分钟').join('，') }}。</span>
      <span v-else>输入一到就能开工，没有任务在等工位。</span>
      <span> C 在第 {{ result.rows[2].end }} 分钟交表，E 在第 {{ result.rows[4].start }} 分钟开工。</span>
      <div class="bounds">总工作量 {{ result.work }} 工位分钟 · 最长依赖链 {{ result.span }} 分钟 · 三种排法最快 {{ result.fastest }} 分钟</div>
    </div>
  </section>
</template>

<style scoped>
.queue-lab {
  --shade: var(--vp-c-divider);
  --ink: var(--vp-c-brand-1);
  --wait: #9d540c;
  margin: 1.4em 0;
  line-height: 1.5;
  font-variant-numeric: tabular-nums;
  border: 1px solid var(--shade);
  background: var(--vp-c-bg);
  border-radius: .9rem;
  overflow-wrap: anywhere;
  container-type: inline-size;
}
:global(.dark .queue-lab) { --wait: #f8b45f; }
.q-top, .choice, .key, .choice > div, .q-slider, .key span {
  display: flex; align-items: center; flex-wrap: wrap;
}
.q-top, .choice, .q-slider { justify-content: space-between; gap: 8px; }
.q-top, .q-chart, .q-controls, .analysis { padding: 1em clamp(10px, 3.3cqi, 24px); }
.q-top, .q-chart { border-bottom: 1px solid var(--shade); }
.q-top span, .key { font-size: .83em; color: var(--vp-c-text-2); }
.q-top strong { display: block; font-size: 1.62em; line-height: 1.2; }
.q-top > div:first-child strong { color: var(--ink); }
.q-top small { font-size: .55em; font-weight: 500; }
.q-line {
  display: grid;
  grid-template-columns: 5.1em minmax(0, 1fr) 3.3em;
  align-items: center;
  gap: .42em;
  font-size: clamp(14px, .9em, 19px);
}
.q-line > span:last-child { text-align: right; }
.q-line b { display: inline-block; width: 1em; color: var(--ink); }
.rail { height: 100%; position: relative; }
.axis { color: var(--vp-c-text-2); font-size: clamp(14px, .9em, 19px); }
.axis .rail span { position: absolute; font-size: .85em; width: max-content; white-space: nowrap; transform: translateX(-50%); }
.job { height: 2.35em; }
.job .rail { background: linear-gradient(to right,var(--shade) 1px,transparent 1px) 0 0 / 19.230769% 100%; }
.job .rail i { position: absolute; top: 25%; height: 50%; }
.running { background: var(--ink); border-radius: 2px; }
.delay {
  background: repeating-linear-gradient(-55deg, var(--wait) 0 2px, transparent 2px 5px);
  border-block: 1px solid var(--wait);
}
.key { justify-content: flex-end; gap: .4em 1em; margin-top: .65em; }
.key span { gap: .36em; }
.key i { width: 1.15em; height: .75em; }
.choice { margin-bottom: .54em; }
.choice > div { gap: .3em; }
.queue-lab button {
  font: inherit;
  font-size: .89em;
  font-weight: 600;
  line-height: 1.3;
  color: var(--vp-c-text-1);
  background: var(--vp-c-bg);
  border: 1px solid var(--shade);
  border-radius: .5em;
  min-width: 42px;
  min-height: 42px;
  padding: .36em .65em;
  white-space: nowrap;
}
.queue-lab button[aria-pressed="true"] {
  color: var(--ink); background: var(--vp-c-brand-soft); border-color: currentColor;
  box-shadow: inset 0 -3px currentColor;
}
.queue-lab button:hover { border-color: var(--ink); }
.queue-lab :focus-visible { outline: 3px solid var(--ink); outline-offset: 3px; }
.q-slider span { white-space: nowrap; }
.q-slider b { color: var(--ink); }
.q-slider input { flex: 1 1 11em; min-width: 0; height: 36px; accent-color: var(--ink); }
.analysis { background: var(--vp-c-bg-soft); border-radius: 0 0 .9rem .9rem; font-size: .91em; }
.analysis > div:first-child { font-weight: 650; margin-bottom: .23em; }
.bounds { color: var(--vp-c-text-2); margin-top: .6em; font-size: .94em; }
@container (max-width: 25rem) {
  .choice > div { flex: 1 1 100%; }
  .choice button { flex: 1; padding-inline: .25em; }
  .key { justify-content: flex-start; }
  .q-line { font-size: clamp(14px, 4.9cqi, 17px); grid-template-columns: 4.55em minmax(0, 1fr) 3.05em; }
  .q-top strong { font-size: 1.33em; }
}
</style>
