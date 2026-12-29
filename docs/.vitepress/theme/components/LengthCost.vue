<script setup>
import { computed, ref } from 'vue'
import { budgets, compareLengths } from '../utils/compare-lengths.mjs'

const model = ref('base')
const fixed = ref('tokens')
const budget = computed(() => compareLengths(model.value, fixed.value))
const difference = computed(() => budget.value.runs[1].total - budget.value.runs[0].total)
const amount = n => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ',')
const share = value => 100 * value / budget.value.runs[1].total + '%'
</script>

<template>
  <section class="length-cost" aria-label="Lab41 两种序列长度的预算对照">
    <label>模型配置
      <select v-model="model">
        <option v-for="[key, label] in budgets" :key="key" :value="key">{{ label }}</option>
      </select>
    </label>
    <div role="group" aria-label="两次训练固定什么">
      <button v-for="[key, label] in [['tokens', '固定总位置数'], ['steps', '固定步数']]"
              :key="key" type="button" :aria-pressed="fixed === key" @click="fixed = key">{{ label }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <p>每步 2 条序列，{{ fixed === 'tokens' ? '总共处理 1,600 个位置' : '都训练 100 步' }}。</p>
      <div class="legend"><span>投影</span><span>注意力核心</span></div>
      <div v-for="run in budget.runs" :key="run.length" class="run">
        <strong>长度 {{ run.length }} · {{ run.steps }} 步</strong>
        <div class="track" aria-hidden="true">
          <i :style="{ width: share(run.projection) }"></i><i :style="{ width: share(run.core) }"></i>
        </div>
        <div class="sum">{{ amount(run.projection) }} + {{ amount(run.core) }}</div>
        <b>{{ amount(run.total) }} FLOPs</b>
        <small>共 {{ amount(run.tokens) }} 个位置，按 6ND 粗估为 {{ amount(run.rough) }} FLOPs。</small>
      </div>
      <p class="delta">加长后多算 <b>{{ amount(difference) }} FLOPs</b>。{{ fixed === 'tokens'
        ? '总位置数相同，只有注意力核心多算了一倍。'
        : '位置数和投影翻倍，注意力核心变为四倍。' }}</p>
      <dl>
        <div><dt>独立参数</dt><dd>{{ budget.parameters }}</dd></div>
        <div><dt>每位置投影权重数</dt><dd>{{ budget.matrix }}</dd></div>
        <div><dt>推理权重</dt><dd>{{ amount(budget.weights) }} 字节</dd></div>
        <div><dt>推理 KV 缓存</dt><dd>{{ budget.runs[0].cache }} → {{ budget.runs[1].cache }} 字节</dd></div>
        <div><dt>训练的四组张量</dt><dd>{{ amount(budget.adam) }} 字节</dd></div>
      </dl>
    </div>
    <small>色带只计整次训练的主要矩阵运算。内存按推理用 BF16、训练用 FP32 估算，两项分开看。</small>
  </section>
</template>

<style scoped>
.length-cost {
  --projection: #1465b4;
  --core: #a7520c;
  margin: 1.4em 0;
  padding: clamp(12px, 3vw, 22px);
  border: 1px solid var(--vp-c-divider);
  border-radius: 14px;
  background: var(--vp-c-bg-soft);
  font-variant-numeric: tabular-nums;
  line-height: 1.5;
}
.dark .length-cost { --projection: #75baff; --core: #ffbe70; }
label, strong { display: block; font-weight: 600; }
select, button {
  min-height: 44px;
  padding: .35em .5em;
  border: 1px solid var(--vp-c-divider);
  border-radius: .45em;
  color: var(--vp-c-text-1);
  background: var(--vp-c-bg);
  font: inherit;
  cursor: pointer;
}
select { display: block; appearance: auto; width: 100%; margin-top: .3em; }
[role=group] { display: flex; gap: .5em; flex-wrap: wrap; margin-top: .7em; }
button { flex: 1 1 8em; }
button[aria-pressed=true] { color: white; background: #125b9d; border-color: #125b9d; }
:is(button, select):focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
p { margin: .9em 0; line-height: 1.5; }
.legend { display: flex; flex-wrap: wrap; gap: .25em 1em; font-size: .9em; }
.legend span::before { content: ''; display: inline-block; margin-right: .35em; width: .7em; height: .7em; }
.legend span:first-child::before, i:first-child { background: var(--projection); }
.legend span:last-child::before, i:last-child { background: var(--core); }
.run { margin: .65em 0; border-radius: .6em; padding: .7em; background: var(--vp-c-bg); }
.track { height: 14px; display: flex; margin: .4em 0; overflow: hidden; border-radius: 4px; background: var(--vp-c-divider); }
.sum, small { font-size: .9em; color: var(--vp-c-text-2); }
small { display: block; margin-top: .35em; }
.delta b { white-space: nowrap; color: var(--vp-c-brand-1); }
dl { margin: 0 0 .7em; font-size: .95em; }
dl div { display: flex; flex-wrap: wrap; justify-content: space-between; gap: .05em .5em; padding: .45em 0; border-top: 1px solid var(--vp-c-divider); }
dd { margin: 0; font-weight: 600; }
</style>
