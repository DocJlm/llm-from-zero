<script setup>
import { computed, ref } from 'vue'
import data from '../data/denoising-steps.json'
import { replayStep } from '../utils/denoising-steps.mjs'

const options = [[0,'同位 · 置信度'], [1,'同位 · 随机顺序'], [2,'同位 · 向下取整'], [5,'前一位 · 置信度']]
const run = ref(0)
const row = ref(0)
const step = ref(1)
const view = computed(() => replayStep(data, run.value, step.value, row.value))
</script>

<template>
  <section class="denoising-steps" aria-label="Lab52 四轮填空回放">
    <label>打分位置与更新规则
      <select v-model.number="run">
        <option v-for="[index,name] in options" :key="index" :value="index">{{ name }}</option>
      </select>
    </label>
    <div role="group" aria-label="画布行">
      <button v-for="n in [0,1]" :key="n" type="button" :aria-pressed="row===n" @click="row=n">第 {{ n }} 行</button>
    </div>
    <div role="group" class="steps" aria-label="选择轮次">
      <button v-for="n in [1,2,3,4]" :key="n" type="button" :aria-pressed="step===n" @click="step=n">第 {{ n }} 轮</button>
    </div>
    <div role="status" aria-atomic="true">
      <p class="summary">本行有 {{ view.count }} 个空位，本轮写入 {{ view.accepted }} 个。</p>
      <div class="board">
        <div v-for="(cell,i) in view.cells" :key="i" :class="{accepted: cell.state==='写入', waiting: cell.state==='待定'}">
          <small>{{ i }}</small>
          <strong>{{ cell.before }}</strong>
          <span>{{ cell.state }}</span>
          <b>{{ cell.choice }}</b>
        </div>
      </div>
      <p v-if="view.display!==null" class="display">最终展示 · {{ view.display }}</p>
      <p v-else-if="!view.count">本行已经填完。保留提示、固定后缀和 PAD。</p>
      <p v-else-if="!view.accepted">还有空位，但这一轮的取整结果是 0，候选都先放下。</p>
      <p v-else>M 是还没填的格子。只有标着“写入”的候选才会留下。</p>
      <div class="total">两行合计，四轮共提出 <b>{{ view.budget }}</b> 个候选，处理 <b>64</b> 个物理位置。</div>
    </div>
  </section>
</template>

<style scoped>
.denoising-steps { container-type: inline-size; background: var(--vp-c-bg-soft); border: 1px solid var(--vp-c-divider); padding: clamp(12px, 3vw, 22px); margin: 1.4em 0; border-radius: 14px; line-height: 1.5; font-variant-numeric: tabular-nums; }
label { font-weight: 600; display: block; }
select, button { font: inherit; color: var(--vp-c-text-1); cursor: pointer; background: var(--vp-c-bg); min-height: 44px; border: 1px solid var(--vp-c-divider); border-radius: .4em; }
select { display: block; appearance: auto; width: 100%; padding: .3em; margin-top: .25em; }
[role=group] { margin-top: .6em; display: flex; flex-wrap: wrap; gap: .4em; }
button { flex: 1 1 4.2em; font-size: .94em; }
button[aria-pressed=true] { color: white; background: #145997; border-color: #145997; }
:is(button,select):focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
p { margin: .7em 0; line-height: inherit; text-wrap: balance; }
.summary { font-weight: 600; }
.board { display: grid; grid-template-columns: repeat(8,minmax(0,1fr)); gap: .3em; }
.steps { display: grid; grid-template-columns: repeat(4,minmax(0,1fr)); }
@container (max-width: 30em) { .board { grid-template-columns: repeat(4,minmax(0,1fr)); } }
@container (max-width: 20em) { .steps { grid-template-columns: repeat(2,minmax(0,1fr)); } }
.board div { display: grid; text-align: center; background: var(--vp-c-bg); border: 1px solid var(--vp-c-divider); border-radius: .45em; padding: .3em 0; color: var(--vp-c-text-2); font-size: .88em; }
.board small { font-size: .85em; }
.board b { min-height: 1.45em; }
.board span { font-size: .86em; }
.board .accepted { background: #145997; color: white; border-color: #145997; }
.board .waiting { border: 1px dashed var(--vp-c-text-2); color: var(--vp-c-text-1); }
.display { font-weight: 700; color: var(--vp-c-brand-1); }
.total { font-size: .93em; border-top: 1px solid var(--vp-c-divider); padding-top: .7em; text-wrap: balance; }
</style>
