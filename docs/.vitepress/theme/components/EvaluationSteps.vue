<script setup>
import { computed, ref } from 'vue'
import points from '../data/first-evaluations.json'

const gap = ref(20)
const step = ref(60)
const rows = computed(() => points.filter(p => p.step % gap.value === 0))
const best = computed(() => rows.value.reduce((a, b) => a.validation <= b.validation ? a : b))
const current = computed(() => rows.value.find(p => p.step === step.value) ?? best.value)
function sample(n) {
  gap.value = n
  step.value = best.value.step
}
</script>

<template>
  <section aria-label="按评估间隔查找验证损失最低点" class="eval-steps">
    <strong>从 11 行记录选模型</strong>
    <p>每隔几步看一次？</p>
    <div class="interval" role="group" aria-label="查看间隔">
      <button v-for="n in [20, 40, 100]" :key="n" type="button" :aria-pressed="n === gap"
              @click="sample(n)">{{ n }} 步</button>
    </div>
    <p>选一个更新步数，查它的两项损失。</p>
    <div class="steps" role="group" aria-label="已测步数">
      <button v-for="p in rows" :key="p.step" type="button" :aria-pressed="step === p.step"
              @click="step = p.step">{{ p.step }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <p>共看 {{ rows.length }} 行，验证损失最低的是第 <b>{{ best.step }}</b> 步。</p>
      <strong>正在看第 {{ current.step }} 步</strong>
      <dl>
        <div><dt>训练 NLL</dt><dd>{{ current.training.toFixed(6) }}</dd></div>
        <div><dt>验证 NLL</dt><dd>{{ current.validation.toFixed(6) }}</dd></div>
      </dl>
      <p>{{ current.step === best.step ? '这行胜出。'
        : '这行的验证 NLL 比最低值高 ' + (current.validation - best.validation).toFixed(6) + '。' }}</p>
    </div>
  </section>
</template>

<style scoped>
.eval-steps { background: var(--vp-c-bg-soft); border: 1px solid var(--vp-c-divider); border-radius: 14px; padding: clamp(12px,3vw,22px); margin: 1.6em 0; }
p { margin: .7em 0; }
button { min-width: 46px; min-height: 44px; padding: .35em .55em; border-radius: 8px; background: var(--vp-c-bg); color: var(--vp-c-text-1); border: 1px solid var(--vp-c-divider); font: inherit; font-weight: 600; }
.interval, .steps { display: grid; gap: .38em; }
.interval { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.steps { grid-template-columns: repeat(auto-fill, minmax(3.2em, 1fr)); }
.interval button { font-size: .85em; padding-inline: .1em; }
button[aria-pressed="true"] { background: var(--vp-c-brand-3); border-color: var(--vp-c-brand-3); color: var(--vp-c-white); }
button:focus-visible { outline: 3px solid var(--vp-c-brand-1); outline-offset: 2px; }
[role="status"] { padding: .85em; background: var(--vp-c-bg); margin-top: 1em; border-radius: 8px; }
[role="status"] p:first-child { margin-top: 0; }
[role="status"] p:last-child { margin-bottom: 0; }
dl { display: flex; gap: .5em; flex-wrap: wrap; margin: .5em 0; }
dl div { flex: 1 0 8em; }
dt { color: var(--vp-c-text-2); }
dd { margin: 0; font-size: 1.18em; line-height: 1.5; font-weight: 600; font-variant-numeric: tabular-nums; }
</style>
