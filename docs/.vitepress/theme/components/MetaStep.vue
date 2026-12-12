<script setup>
import { computed, ref } from 'vue'

const alpha = ref(0.4)
const steps = ref(1)
const price = (start) => {
  let u = start
  for (let i = 0; i < steps.value; i++) u -= 2 * alpha.value * (2 * u - 1)
  return u
}
const base = computed(() => price(0))
const slope = computed(() => (1 - 4 * alpha.value) ** steps.value)
const loss = value => (value - 1) ** 2 / 2
const number = value => String(Number(value.toFixed(8)))
const rows = computed(() => [slope.value, 1].map((factor, index) => {
  const grad = (base.value - 1) * factor
  const start = -grad / 2
  const prediction = price(start)
  return { name: index ? '一阶近似' : '完整梯度', grad, start, prediction, loss: loss(prediction) }
}))
const message = computed(() => {
  if (!steps.value || !alpha.value) return '临时参数等于起点，两种算法给出相同的调整。'
  if (!slope.value) return '换起点也没用。只要走完第一步，报价就被固定在 0.5 元。'
  if (slope.value < 0) return '把起点往小处改，重新适应后的报价反而更大。两种算法把起点推向了相反的方向。'
  return '两种算法都调高了起点，调高的幅度不同。'
})
function reset() {
  alpha.value = 0.4
  steps.value = 1
}
</script>

<template>
  <section class="meta-step" aria-label="试算打印店的一张纸报价">
    <div class="controls">
      <label>内层步长
        <select v-model.number="alpha">
          <option v-for="a in [0, 0.1, 0.25, 0.4]" :key="a" :value="a">{{ a }}</option>
        </select>
      </label>
      <label>内层步数
        <select v-model.number="steps">
          <option v-for="n in [0, 1, 2, 3, 10]" :key="n" :value="n">{{ n }}</option>
        </select>
      </label>
      <button type="button" @click="reset">恢复初值</button>
    </div>
    <div class="receipt" aria-live="polite" aria-atomic="true">
      <div class="ticket"><strong>同一家店</strong><span>两张共 1 元 · 一张也收 1 元</span></div>
      <p>从 0 出发，适应后报 <b data-base>{{ number(base) }}</b> 元。损失为 <b data-loss>{{ number(loss(base)) }}</b>。</p>
      <div class="axis" aria-hidden="true"><span>0 元</span><span>原报价 ○</span><span>应收 1 元</span></div>
      <div v-for="(row, i) in rows" :key="row.name" class="quote" :class="{ first: i }">
        <div class="line">
          <strong>{{ row.name }}</strong>
          <span>梯度 <b>{{ number(row.grad) }}</b></span>
          <span>新起点 <b>{{ number(row.start) }}</b></span>
        </div>
        <div class="scale" aria-hidden="true">
          <div class="track" :style="{width: row.prediction * 100 + '%'}" />
          <i :style="{left: base * 100 + '%'}" />
        </div>
        <div class="line">
          <span>再适应后报 <b>{{ number(row.prediction) }}</b> 元</span>
          <span>损失 <b>{{ number(row.loss) }}</b></span>
        </div>
      </div>
      <div class="reason">起点每增加 1，报价改变 <b data-slope>{{ number(slope) }}</b>。{{ message }}</div>
    </div>
  </section>
</template>

<style scoped>
.meta-step {
  --sea: #08614e;
  --rust: #994015;
  --paper: #fffefa;
  --line: #d4ddd6;
  --soft: #e5f3ec;
  margin: 1.6em 0;
  border: 1px solid var(--line);
  border-radius: 10px;
  overflow: hidden;
  background: var(--paper);
  color: var(--vp-c-text-1);
  line-height: 1.7;
  text-align: left;
  font-variant-numeric: tabular-nums;
  container-type: inline-size;
}
.dark .meta-step { --sea: #91e5cc; --rust: #ffb088; --paper: #1e2224; --line: #485453; --soft: #173934; }
.controls, label, .ticket, .line, .axis { display: flex; flex-wrap: wrap; gap: .32em .8em; align-items: center; }
.controls { background: var(--vp-c-bg-soft); padding: .6em 1em; font-size: .94em; }
label { gap: .5em; }
select, button { min-height: 44px; font-size: inherit; cursor: pointer; }
select { appearance: auto; min-width: 5.2em; border: 1px solid var(--vp-c-divider); background: var(--paper); color: inherit; border-radius: 6px; padding: .25em; }
button { margin-left: auto; color: var(--sea); font-weight: 600; text-decoration: underline; text-underline-offset: 4px; }
:is(button, select):focus-visible { outline: 3px solid var(--sea); outline-offset: 2px; }
.receipt { padding: 1em 1.25em; }
.ticket, .line, .axis { justify-content: space-between; }
.ticket { padding-bottom: .65em; border-bottom: 1px dashed var(--line); }
.receipt p { line-height: 1.7; margin: .8em 0; }
.axis { font-size: .84em; gap: .2em; }
.quote { --tone: var(--sea); padding: .55em 0 .9em; }
.first { --tone: var(--rust); border-top: 1px dashed var(--line); }
.line { font-size: .93em; }
.line strong, .line b { color: var(--tone); }
.scale { height: 10px; margin: .7em 5px; position: relative; border-radius: 2px; background: var(--line); }
.track { background: var(--tone); height: 100%; border-radius: 2px; }
.scale i { position: absolute; top: 50%; transform: translate(-50%, -50%); width: 14px; height: 14px; border: 2px solid var(--tone); border-radius: 50%; background: var(--paper); }
.reason { padding: .75em .9em; background: var(--soft); border-left: 3px solid var(--sea); }
@container (max-width: 420px) {
  .receipt, .controls { padding: .8em; }
  .controls { gap: .4em; }
  label { justify-content: space-between; flex: 1 1 100%; }
  button { margin-left: 0; }
  .line strong { flex-basis: 100%; }
  .axis { font-size: .78em; }
}
</style>
