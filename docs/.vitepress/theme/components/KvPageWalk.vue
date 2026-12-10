<script setup>
import { computed, ref } from 'vue'
import trace from '../../../../labs/196-lookahead-kv/trace.json'

const capacity = ref(2)
const step = ref(0)
const windowTicks = ref(4)
const run = computed(() => trace.runs.find(item => item.capacity === capacity.value))
const row = computed(() => run.value.steps[step.value])
const clock = computed(() => row.value.clocks[windowTicks.value])
const groups = computed(() => [
  ['开始时驻留', row.value.before],
  ['本步请求', row.value.requested],
  ['命中', row.value.hits],
  ['从文件读取', row.value.misses],
  ['结束时驻留', row.value.after],
])
const schedules = computed(() => [
  ['等待计算结束再读', clock.value.late_wait],
  ['提前发起读', clock.value.early_wait],
])
const width = ticks => ({ width: (100 * ticks / 15) + '%' })
</script>

<template>
  <section class="walk" aria-label="历史块读取实验">
    <div class="controls">
      <label>缓存容量
        <select v-model.number="capacity"><option v-for="r in trace.runs" :key="r.capacity" :value="r.capacity">{{ r.capacity }} 格</option></select>
      </label>
      <label>可重叠计算窗口
        <select v-model.number="windowTicks"><option v-for="n in [0,4,8]" :key="n" :value="n">{{ n }} 格时间</option></select>
      </label>
    </div>
    <div class="stepper">
      <button type="button" aria-label="上一步" :disabled="step===0" @click="step--">←</button>
      <label>请求步
        <select v-model.number="step"><option v-for="(_,i) in run.steps" :value="i" :key="i">{{ i+1 }} / {{ run.steps.length }}</option></select>
      </label>
      <button type="button" aria-label="下一步" :disabled="step===run.steps.length-1" @click="step++">→</button>
    </div>
    <div aria-live="polite">
      <dl class="blocks">
        <div v-for="[label, ids] in groups" :key="label">
          <dt>{{ label }}</dt>
          <dd><span v-if="ids.length===0">无</span><span class="block" v-for="id in ids" :key="id">块 {{ id }}</span></dd>
        </div>
      </dl>
      <p class="bytes">本步读 {{ row.misses.length * trace.block_bytes }} 字节，累计 {{ row.cumulative_bytes }} 字节。</p>
      <div class="schedule" v-for="[label, wait] in schedules" :key="label">
        <div>{{ label }} · 等待 {{ wait }} 格</div>
        <div class="track" aria-hidden="true"><span class="compute" :style="width(windowTicks)" /><span class="wait" :style="width(wait)" /></div>
      </div>
      <p class="key"><i class="compute"></i>计算窗口 <i class="wait"></i>窗口后等待 · 两行同一时间尺度</p>
    </div>
  </section>
</template>

<style scoped>
.walk { margin: 1rem 0; padding: 1rem; border: 1px solid var(--vp-c-divider); border-radius: .5rem; }
.controls, .stepper, .key { display:flex; flex-wrap:wrap; gap:.55rem 1rem; align-items:center; }
.controls label, .stepper label { display:flex; align-items:center; gap:.4rem; flex-wrap:wrap; }
.stepper { margin:.9rem 0; gap:.55rem; }
.walk select, .walk button { border:1px solid var(--vp-c-divider); border-radius:.3rem; padding:.25rem .55rem; background:var(--vp-c-bg); color:var(--vp-c-text-1); font:inherit; min-height:2.3rem; }
.walk button { min-width:2.4rem; }
.walk button:disabled { opacity:.45; }
.blocks { margin:0; }
.blocks > div { display:grid; grid-template-columns:minmax(6.5em,auto) 1fr; border-top:1px solid var(--vp-c-divider); align-items:baseline; gap:.5rem; padding:.35rem 0; }
.blocks dt { color:var(--vp-c-text-2); }
.blocks dd { display:flex; flex-wrap:wrap; gap:.35rem; margin:0; }
.block { border:1px solid var(--vp-c-divider); border-radius:.25rem; padding:0 .4rem; font-variant-numeric:tabular-nums; }
.schedule { margin:.45rem 0; }
.track { display:flex; height:.65rem; background:var(--vp-c-default-soft); overflow:hidden; }
.compute { background:var(--vp-c-brand-1); }
.wait { background:var(--vp-c-warning-1); }
.walk .key { gap:.4rem; margin:.65rem 0 0; color:var(--vp-c-text-2); font-size:.85em; }
.key i { display:inline-block; width:.7rem; height:.7rem; }
.walk .bytes { margin:.55rem 0; }
</style>
