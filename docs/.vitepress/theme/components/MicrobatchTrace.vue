<script setup>
import { computed, ref } from 'vue'
import report from '../../../../labs/193-microbatch-reduction/results.json'

const schedule = ref('1f1b')
const mask = ref('partial')
const objective = ref('token_mean')
const step = ref(4)
const run = computed(() => report.runs.find(row =>
  row.mask === mask.value && row.schedule === schedule.value && row.objective === objective.value))
const states = computed(() => run.value.stages.map(stage => {
  const pending = new Set()
  for (const event of stage.events.slice(0,step.value)) {
    const id = event.slice(1)
    if (event[0] === 'F') pending.add(id)
    else pending.delete(id)
  }
  return { ...stage, pending: Array.from(pending) }
}))
</script>

<template>
  <section class="trace" aria-label="微批动作与损失读数">
    <div class="choices">
      <label>排程
        <select v-model="schedule"><option value="afab">先全部前向</option><option value="1f1b">交替前向与反向</option></select>
      </label>
      <label>各微批有效目标数
        <select v-model="mask"><option value="all">2、2、2、2</option><option value="partial">2、1、0、2</option></select>
      </label>
      <label>反传目标
        <select v-model="objective"><option value="token_mean">所有有效位置平均</option><option value="micro_mean">非空微批均值再平均</option><option value="sum_micro_means">非空微批均值相加</option></select>
      </label>
    </div>
    <label class="step">查看各阶段完成第 {{ step }} 个本地动作后
      <input v-model.number="step" type="range" min="0" max="8" step="1" aria-label="本地动作数">
    </label>
    <div v-for="stage in states" :key="stage.rank" class="stage">
      <strong>阶段 {{ stage.rank }}</strong>
      <ol :aria-label="'阶段 ' + stage.rank + ' 的动作'">
        <li v-for="(event,i) in stage.events" :key="event" :class="{ done:i<step, current:i===step-1 }">{{ event }}</li>
      </ol>
      <span>待回传微批：{{ stage.pending.join('、') || '无' }}。全程峰值 {{ stage.peak }} 份。</span>
    </div>
    <dl aria-live="polite">
      <div><dt>全批日志损失</dt><dd>{{ run.logged_mean.toFixed(6) }}</dd></div>
      <div><dt>全批反传目标</dt><dd>{{ run.backprop_objective.toFixed(6) }}</dd></div>
      <div><dt>首段首个权重的梯度</dt><dd>{{ run.stages[0].gradient[0][0].toFixed(6) }}</dd></div>
    </dl>
  </section>
</template>

<style scoped>
.trace { padding: 1rem; margin: 1.25rem 0; border: 1px solid var(--vp-c-divider); border-radius: .5rem; }
.choices { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,12rem),1fr)); gap: .65rem 1rem; }
.trace label { display: grid; gap: .25rem; font-weight: 600; }
.choices select { width: 100%; appearance: auto; padding: .4rem; background: var(--vp-c-bg); color: var(--vp-c-text-1); border: 1px solid var(--vp-c-divider); border-radius: .3rem; font: inherit; }
.step { margin: 1.25rem 0 .8rem; }
.step input { width: 100%; }
.stage { padding: .65rem 0; border-bottom: 1px solid var(--vp-c-divider); }
.stage ol { display: flex; flex-wrap: wrap; gap: .3rem; padding: 0; list-style: none; margin: .4rem 0; }
.stage li { margin: 0; border: 1px solid var(--vp-c-divider); border-radius: .2rem; font-family: var(--vp-font-family-mono); padding: 0 .35rem; }
.stage li.done { background: var(--vp-c-brand-soft); }
.stage li.current { border-color: var(--vp-c-brand-1); font-weight: 700; }
.trace dl { display: flex; flex-wrap: wrap; gap: .55rem 1.2rem; margin: 1rem 0 0; }
.trace dt { color: var(--vp-c-text-2); }
.trace dd { margin: 0; font-weight: 650; font-variant-numeric: tabular-nums; }
</style>
