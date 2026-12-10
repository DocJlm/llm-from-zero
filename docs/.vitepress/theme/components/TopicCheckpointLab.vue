<script setup>
import { computed, ref, useId } from 'vue'
import history from '../data/topic-checkpoints.json'

const id = useId()
const step = ref(17)
const current = computed(() => history[step.value - 1])
const chosen = computed(() => history.slice(0, step.value).reduce((best, row) =>
  row.hits > best.hits ? row : best))
const next = computed(() => history[step.value])
</script>

<template>
  <section class="topic-run" aria-label="分类器的验证与续训记录">
    <label :for="id">查看训练记录 <strong>第 {{ step }} / {{ history.length }} 步</strong></label>
    <figure>
      <div class="series" aria-hidden="true">
        <span v-for="row in history" :key="row.step"
              :class="{ visible: row.step <= step, chosen: row.step === chosen.step }"
              :style="{ height: row.step <= step ? (2 + 10 * row.hits) + 'px' : '2px' }"></span>
      </div>
      <figcaption>每格是一次更新，柱高表示三道验证题中答对几道。带下划线的柱对应选中的权重。</figcaption>
    </figure>
    <input :id="id" v-model.number="step" type="range" min="1" :max="history.length"
           :aria-valuetext="'第 ' + step + ' 步，验证答对 ' + current.hits + ' 题'" />
    <dl aria-live="polite">
      <div><dt>这一步的训练样本</dt><dd>{{ current.ids.join('、') }}</dd></div>
      <div><dt>验证命中 / 交叉熵</dt><dd>{{ current.hits }} / 3　{{ current.loss.toFixed(4) }}</dd></div>
      <div><dt>留作评测的权重</dt><dd>第 {{ chosen.step }} 步</dd></div>
      <div><dt>从当前步续训</dt><dd>{{ next ? '第 ' + next.step + ' 步 · ' + next.ids.join('、') : '48 步已走完' }}</dd></div>
    </dl>
  </section>
</template>

<style scoped>
.topic-run { --ink: #226156; --selected: #91431f; padding: 1em; margin: 1.2em 0;
  border: 1px solid var(--vp-c-divider); border-radius: 8px; background: var(--vp-c-bg-soft); }
:global(.dark .topic-run) { --ink: #96d9c9; --selected: #ffb690; }
label, dl > div { display: flex; flex-wrap: wrap; justify-content: space-between; gap: .25em .75em; align-items: baseline; }
strong, dd { color: var(--ink); font-variant-numeric: tabular-nums; }
figure { margin: 1em 0 .4em; }
.series { display: grid; grid-template-columns: repeat(48, minmax(0, 1fr)); align-items: end; gap: 1px;
  min-height: 40px; padding-bottom: 7px; border-bottom: 1px solid var(--vp-c-divider); }
.series span { background: var(--vp-c-divider); }
.series .visible { background: var(--ink); }
.series .chosen { background: var(--selected); position: relative; }
.series .chosen::after { content: ''; position: absolute; bottom: -5px; left: 0; right: 0; height: 3px; background: var(--selected); }
figcaption { margin-top: .35em; font-size: .85em; line-height: 1.5; color: var(--vp-c-text-2); }
input { width: 100%; min-height: 32px; accent-color: var(--ink); }
input:focus-visible { outline: 2px solid var(--ink); outline-offset: 2px; }
dl { margin: .6em 0 0; } dl > div { padding: .35em 0; border-top: 1px solid var(--vp-c-divider); }
dt, dd { margin: 0; } dd { font-weight: 600; overflow-wrap: anywhere; }
</style>
