<script setup>
import { computed, ref, useId } from 'vue'
import history from '../data/topic-checkpoints.json'
import storage from '../data/topic-storage.json'

const id = useId()
const step = ref(17)
const current = computed(() => history[step.value - 1])
const chosen = computed(() => history.slice(0, step.value).reduce((best, row) =>
  row.hits > best.hits ? row : best))
const next = computed(() => history[step.value])
const delayed = ref(false)
const saved = computed(() => delayed.value ? current.value : chosen.value)
const changes = computed(() => delayed.value ? storage.trace[step.value - 1].changed : 0)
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
    <section class="compare" aria-label="比较保存方式">
      <p class="prompt">现在写入文件，拿到的是哪一步？</p>
      <div class="choices" role="group" aria-label="保存方式">
        <button type="button" :aria-pressed="!delayed" @click="delayed = false">入选时复制</button>
        <button type="button" :aria-pressed="delayed" @click="delayed = true">只留引用</button>
      </div>
      <div class="readout" aria-live="polite" aria-atomic="true">
        <p>读回<strong>第 {{ saved.step }} 步</strong>的权重，验证答对 {{ saved.hits }} / 3 题，交叉熵为 {{ saved.loss.toFixed(4) }}。</p>
        <p>与第 {{ chosen.step }} 步的副本相比，<strong>{{ changes }} / {{ storage.parameters }}</strong> 个参数值有变化。</p>
        <div class="distance" aria-hidden="true"><span :style="{width: (100 * changes / storage.parameters) + '%'}"></span></div>
      </div>
    </section>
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
.compare { border-top: 1px solid var(--vp-c-divider); margin-top: .65em; padding-top: .85em; }
.compare p { margin: 0; font-size: .94em; line-height: 1.65; }
.prompt { font-weight: 600; }
.choices { display: flex; flex-wrap: wrap; gap: .5em; margin: .75em 0; }
.choices button { flex: 1 0 auto; min-height: 44px; padding: .4em .6em; border: 1px solid var(--vp-c-divider);
  border-radius: 6px; font: inherit; line-height: 1.45; color: var(--vp-c-text-1); background: var(--vp-c-bg); }
.choices button[aria-pressed="true"] { background: var(--ink); color: var(--vp-c-bg); font-weight: 600; border-color: var(--ink); }
.choices button:hover { border-color: var(--ink); }
.choices button:focus-visible { outline: 2px solid var(--ink); outline-offset: 3px; }
.readout { font-variant-numeric: tabular-nums; }
.readout p + p { margin-top: .4em; }
.readout strong { color: var(--selected); white-space: nowrap; }
.distance { margin-top: .6em; height: 6px; border-radius: 3px; background: var(--vp-c-divider); overflow: hidden; }
.distance span { display: block; height: 100%; background: var(--selected); }
input:focus-visible { outline: 2px solid var(--ink); outline-offset: 2px; }
dl { margin: .6em 0 0; } dl > div { padding: .35em 0; border-top: 1px solid var(--vp-c-divider); }
dt, dd { margin: 0; } dd { font-weight: 600; overflow-wrap: anywhere; }
</style>
